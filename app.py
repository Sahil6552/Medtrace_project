"""MedTrace local training workspace. Run with python app.py."""
from datetime import date as CalendarDate,datetime,timezone
from contextlib import contextmanager
from pathlib import Path
import profiles
from lab import NUMBER
from decimal import Decimal
import json, secrets, sqlite3, os, re, time
from fastapi import FastAPI, Request, Response, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictBool
from fastapi.exceptions import RequestValidationError
from extraction import parse_pages
from documents import LIMIT, read_file, tesseract_path

ROOT=Path(__file__).resolve().parent
DB=profiles.DATABASE
app=FastAPI(title='MedTrace local demo', docs_url=None, redoc_url=None, openapi_url=None)

@contextmanager
def database():
    DB.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    con=sqlite3.connect(DB, timeout=5)
    try:
        with con:
            con.execute("""CREATE TABLE IF NOT EXISTS scans(
                         id TEXT PRIMARY KEY, owner TEXT NOT NULL, payload TEXT NOT NULL,
                         created TEXT NOT NULL)""")
            con.execute('CREATE INDEX IF NOT EXISTS by_owner ON scans(owner,created)')
            profiles.init_tables(con)
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("""CREATE TABLE IF NOT EXISTS reminders(
                id TEXT PRIMARY KEY, scan TEXT NOT NULL REFERENCES scans(id) ON DELETE CASCADE,
                due TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, UNIQUE(scan,due))""")
            yield con
    finally: con.close()

@app.middleware('http')
async def browser_only(req:Request, call_next):
    # Only same-origin browser scripts can send our extra header. No CORS is enabled.
    if req.url.path.startswith('/api/'):
        if req.headers.get('x-medtrace')!='local' or req.headers.get('sec-fetch-site','same-origin') not in ('same-origin','none'):
            return JSONResponse({'detail':'Open MedTrace on this device.'},403)
        if req.method not in ('GET','HEAD'):
            if req.headers.get('origin',str(req.base_url).rstrip('/'))!=str(req.base_url).rstrip('/'):
                return JSONResponse({'detail':'Use the local app.'},403)
            size=req.headers.get('content-length','0' if req.method=='DELETE' else '')
            if not size.isdigit() or len(size)>10 or int(size)>LIMIT+65536:
                return JSONResponse({'detail':'Upload a file no larger than 8 MB.'},413)
    key=req.cookies.get(profiles.GUEST,'')
    fresh=not re.fullmatch('[a-f0-9]{64}',key)
    req.state.guest=secrets.token_hex(32) if fresh else key
    res=await call_next(req)
    if fresh and (req.url.path=='/' or req.url.path.startswith('/api/')):
        res.set_cookie(profiles.GUEST,req.state.guest,httponly=True,samesite='strict',max_age=profiles.GUEST_TTL)
    res.headers['Cache-Control']='no-store'
    res.headers['Referrer-Policy']='same-origin'
    res.headers['X-Content-Type-Options']='nosniff'
    res.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    return res

app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])

@app.exception_handler(RequestValidationError)
async def validation(req,err):
    return JSONResponse({'detail':'Check the field lengths, dates and review boxes.'},422)

@app.get('/')
def home():
    return FileResponse(ROOT/'web'/'index.html')

@app.get('/sample.pdf')
def sample():
    return FileResponse(ROOT/'examples'/'sample.pdf',filename='MedTrace-example.pdf')

def analyze(name,data=None,plain=None):
    start=time.monotonic()
    try:
        quality={}
        if data is not None:
            pages,previews,method=read_file(data,quality)
        else:
            if not plain or not plain.strip(): raise ValueError('Paste some printed text first.')
            if len(plain)>24000: raise ValueError('Shorten the input to 24,000 characters.')
            pages,previews,method=[plain],[],'Pasted text'
        if any(len(line)>500 for page in pages for line in page.splitlines()):
            raise ValueError('Split long paragraphs into shorter lines of up to 500 characters.')
        parsed=parse_pages(pages,quality)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from None
    return {**parsed,'filename':name[:100],'images':previews,'method':method,
            'elapsed':round((time.monotonic()-start)*1000)}

@app.get('/api/example/{name}')
def example(name:str):
    if name=='sample':return analyze('Sample prescription.pdf',data=(ROOT/'examples/sample.pdf').read_bytes())
    if name in ("lab","followup","review"):
        return analyze(name.title()+".txt",plain=(ROOT/"examples"/(name+".txt")).read_text(encoding="utf-8"))
    raise HTTPException(404,'Unknown example.')

class TextBody(BaseModel):
    text:str=Field(min_length=1,max_length=24000)

@app.post('/api/text')
def text_scan(body:TextBody):
    return analyze('Pasted document',plain=body.text)

@app.post('/api/scan')
async def file_scan(file:UploadFile=File(...)):
    try: data=await file.read(LIMIT+1)
    finally: await file.close()
    return await run_in_threadpool(analyze,Path(file.filename or 'Document').name,data)

class Clean(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)

class Entry(Clean):
    name:str=Field(min_length=1,max_length=100)
    strength:str=Field(max_length=100)
    frequency:str=Field(max_length=100)
    duration:str=Field(max_length=100)
    reviewed:StrictBool


class LabEntry(Clean):
    name: str = Field(min_length=1,max_length=100)
    unit: str = Field(min_length=1,max_length=24)
    value: str = Field(pattern="^"+NUMBER+"$")
    low: str = Field(pattern="^"+NUMBER+"$")
    high: str = Field(pattern="^"+NUMBER+"$")
    reviewed: StrictBool


class Saved(Clean):
    date: CalendarDate | None = None
    tests: str = Field(max_length=1000)
    rows: list[Entry] = Field(default_factory=list,max_length=24)
    labs: list[LabEntry] = Field(default_factory=list,max_length=40)
    sample: StrictBool = False


def current_owner(con,req):
    owner,_ = profiles.identity(con,req)
    # A tab loaded before sign-out or expiry must never write into another profile.
    expected = req.headers.get("x-workspace")
    if expected and expected != profiles.fingerprint(owner):
        raise HTTPException(409,"Workspace changed or expired. Reload before continuing.")
    return owner


@app.post("/api/profile/{action}")
def account(action:str,body:profiles.Credentials,req:Request,response:Response):
    if action not in ("register","login"):
        raise HTTPException(404,"Unknown action.")
    with database() as con:
        return profiles.sign_in(con,req,response,body,action=="register")


@app.post("/api/logout")
def logout(req:Request,response:Response):
    with database() as con:
        return profiles.sign_out(con,req,response)


@app.post("/api/history",status_code=201)
def save(req:Request,body:Saved):
    if not (body.rows or body.labs) or not all(m.reviewed for m in [*body.rows,*body.labs]):
        raise HTTPException(422,"Review every entry before saving.")
    if any(Decimal(lab.low)>Decimal(lab.high) for lab in body.labs):
        raise HTTPException(422,"Check the printed limits. Lower cannot exceed upper.")
    record=body.model_dump(mode="json")
    uid=secrets.token_hex(16)
    created=datetime.now(timezone.utc).isoformat()
    with database() as con:
        con.execute("INSERT INTO scans VALUES(?,?,?,?)",(uid,current_owner(con,req),json.dumps(record),created))
    return {**record,"id":uid,"created":created}


@app.get("/api/history")
def history(req:Request):
    with database() as con:
        owner,name=profiles.identity(con,req)
        rows=con.execute("SELECT id,payload,created FROM scans WHERE owner=? ORDER BY created DESC",(owner,)).fetchall()
        tasks=con.execute("""SELECT r.id,r.scan,r.due,r.done FROM reminders r JOIN scans s ON r.scan=s.id
                             WHERE s.owner=? ORDER BY r.due""",(owner,)).fetchall()
    return {"items":[dict(id=i,created=t,**json.loads(r)) for i,r,t in rows],
            "ocr":bool(tesseract_path()),"profile":name,"workspace":profiles.fingerprint(owner),
            "reminders":[dict(id=i,scan=sc,due=due,done=bool(done)) for i,sc,due,done in tasks]}


@app.delete("/api/history/{uid}")
def delete(uid:str,req:Request):
    with database() as con:
        cur=con.execute("DELETE FROM scans WHERE owner=? AND id=?",(current_owner(con,req),uid))
        if not cur.rowcount:
            raise HTTPException(404,"Record not found.")
    return {"removed":True}


class Reminder(Clean):
    scan: str = Field(pattern=r"^[a-f0-9]{32}$")
    due: datetime


class Completed(Clean):
    done: StrictBool


@app.post("/api/reminders",status_code=201)
def schedule(req:Request,body:Reminder):
    if body.due.tzinfo is None or body.due<=datetime.now(timezone.utc):
        raise HTTPException(422,"Choose a future review time.")
    due=body.due.astimezone(timezone.utc).isoformat()
    key=secrets.token_hex(16)
    with database() as con:
        if not con.execute("SELECT 1 FROM scans WHERE id=? AND owner=?",(body.scan,current_owner(con,req))).fetchone():
            raise HTTPException(404,"Record not found.")
        try:
            con.execute("INSERT INTO reminders(id,scan,due) VALUES(?,?,?)",(key,body.scan,due))
        except sqlite3.IntegrityError:
            raise HTTPException(409,"Check if this reminder already exists.") from None
    return {"id":key,"scan":body.scan,"due":due,"done":False}


def change_reminder(req,uid,done=None):
    with database() as con:
        query="DELETE FROM reminders" if done is None else "UPDATE reminders SET done=?"
        params=[] if done is None else [int(done)]
        cur=con.execute(query+" WHERE id=? AND scan IN (SELECT id FROM scans WHERE owner=?)",
                        (*params,uid,current_owner(con,req)))
        if not cur.rowcount:
            raise HTTPException(404,"Reminder not found.")
    return {"ok":True}


@app.patch("/api/reminders/{uid}")
def complete(req:Request,uid:str,body:Completed):
    return change_reminder(req,uid,body.done)


@app.delete("/api/reminders/{uid}")
def cancel(req:Request,uid:str):
    return change_reminder(req,uid)


app.mount("/web",StaticFiles(directory=ROOT/"web"),name="web")

if __name__=="__main__":
    from launcher import start
    start(app)
