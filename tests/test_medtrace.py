"""Integration checks for local profiles, lab results, OCR, review reminders and launch."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import socket
from fastapi.testclient import TestClient
import app
from documents import decode_tsv, tesseract_path
from extraction import parse_pages
from launcher import bind_local
from profiles import SESSION
from tagger import spans

HEAD = {"X-MedTrace":"local"}
LAB = dict(name="Demo Rose", unit="U/L", value="14", low="9.0", high="11", reviewed=True)
DATA = {"labs":[LAB], "tests":"", "date":"2026-02-12", "sample":True}
PERSON = dict(username="Test_Reader", password="Example for local tests only")


class API(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        old=app.DB
        app.DB=Path(tmp.name)/"test.db"
        self.addCleanup(setattr,app,"DB",old)
        self.client=self.new()
        self.due=(datetime.now(timezone.utc)+timedelta(hours=2)).isoformat()

    def new(self):
        client=TestClient(app.app,headers=HEAD)
        self.addCleanup(client.close)
        client.get("/")
        return client

    def save(self):
        res=self.client.post("/api/history",json=DATA)
        self.assertEqual(res.status_code,201,res.text)
        return res.json()["id"]

    def create(self):
        self.assertEqual(self.client.post("/api/profile/register",json=PERSON).status_code,200)

    def test_auth_rotation_guest_and_logout(self):
        guest=self.save()
        self.create()
        self.assertEqual(self.client.get("/api/history").json()["items"],[])
        saved=self.save()
        token=self.client.cookies.get(SESSION)
        self.assertEqual(self.client.post("/api/logout",json={}).status_code,200)
        self.assertEqual(self.client.get("/api/history").json()["items"][0]["id"],guest)
        other=self.new()
        other.cookies.set(SESSION,token,domain="testserver.local",path="/")
        self.assertIsNone(other.get("/api/history").json()["profile"])
        res=other.post("/api/profile/login",json=PERSON)
        self.assertEqual(res.json()["profile"],"test_reader")
        self.assertEqual(other.get("/api/history").json()["items"][0]["id"],saved)
        self.assertNotIn(PERSON["password"].encode(),app.DB.read_bytes())

    def test_wrong_password_and_duplicate_name(self):
        self.create()
        second=self.new()
        self.assertEqual(second.post("/api/profile/register",json=PERSON).status_code,409)
        self.assertEqual(second.post("/api/profile/login",json={**PERSON,"password":"other password"}).status_code,401)
        self.assertEqual(second.post("/api/profile/register",json={**PERSON,"password":"short"}).status_code,422)
        self.assertIsNone(second.get("/api/history").json()["profile"])

    def test_expired_session_stale_tab(self):
        self.create()
        key=self.client.get("/api/history").json()["workspace"]
        with app.database() as db:
            db.execute("UPDATE sessions SET expires=0")
        res=self.client.post("/api/history",headers={"X-Workspace":key},json=DATA)
        self.assertEqual(res.status_code,409)
        self.assertEqual(self.client.get("/api/history").json()["items"],[])

    def test_lab_limits(self):
        for change in ({"reviewed":False},{"name":" "},{"unit":" "},{"low":"12"},{"high":"NaN"},{"value":"1e9"},{"value":"<12"}):
            res=self.client.post("/api/history",json={**DATA,"labs":[{**LAB,**change}]})
            self.assertEqual(res.status_code,422,change)
        self.assertEqual(self.client.post("/api/history",json={"tests":""}).status_code,422)

    def test_lab_files(self):
        for path in ("lab","followup"):
            doc=self.client.get("/api/example/"+path).json()
            self.assertEqual(len(doc["labs"]),4)
            self.assertEqual(doc["rows"],[])
            self.assertEqual(doc["lines"][doc["labs"][0]["ref"]]["label"],"lab")
        self.assertEqual(self.client.get("/api/example/invalid").status_code,404)

    def test_reminder_owner_and_cascade(self):
        scan=self.save()
        body={"scan":scan, "due":self.due}
        other=self.new()
        self.assertEqual(other.post("/api/reminders",json=body).status_code,404)
        res=self.client.post("/api/reminders",json=body)
        self.assertEqual(res.status_code,201,res.text)
        path="/api/reminders/"+res.json()["id"]
        self.assertEqual(self.client.post("/api/reminders",json=body).status_code,409)
        self.assertEqual(other.patch(path,json={"done":True}).status_code,404)
        self.assertEqual(other.delete(path).status_code,404)
        self.assertEqual(self.client.patch(path,json={"done":True}).status_code,200)
        self.assertTrue(self.client.get("/api/history").json()["reminders"][0]["done"])
        self.assertEqual(self.client.delete("/api/history/"+scan).status_code,200)
        self.assertEqual(self.client.get("/api/history").json()["reminders"],[])
        with app.database() as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM reminders").fetchone()[0],0)

    def test_reminder_time_and_delete(self):
        scan=self.save()
        for due in ("2021-01-01T00:00:00Z","2039-03-02T14:00"):
            res=self.client.post("/api/reminders",json={"scan":scan,"due":due})
            self.assertEqual(res.status_code,422)
        item=self.client.post("/api/reminders",json={"scan":scan,"due":self.due}).json()
        self.assertEqual(self.client.delete("/api/reminders/"+item["id"]).status_code,200)

    @unittest.skipUnless(tesseract_path(),"Install Tesseract for the PNG test")
    def test_real_png_scores(self):
        data=(Path(__file__).resolve().parents[1]/"examples"/"MedTrace_Test.png").read_bytes()
        res=self.client.post("/api/scan",files={"file":("sample.png",data)})
        self.assertEqual(res.status_code,200)
        self.assertTrue(all(0<=l["ocr"]<=100 for l in res.json()["lines"]))
        self.assertTrue(any("Maple" in r["name"] for r in res.json()["rows"]))

    def test_static_resources(self):
        for file in ("studio.css","studio.js","app.js","numbers.js","retrieval.js","benchmark.json","styles.css"):
            res=self.client.get("/web/"+file)
            self.assertEqual(res.status_code,200,file)
        self.assertIn("frame-ancestors 'none'",res.headers["Content-Security-Policy"])


class Extraction(unittest.TestCase):
    def test_source_fragments(self):
        line="Example Delta 3 mg Once daily for 4 days"
        items=spans(line)
        self.assertTrue(all(t["text"] in line for t in items))
        self.assertIn("frequency",[t["field"] for t in items])

    def test_mixed_and_negative_intervals(self):
        doc=parse_pages(["Demo A 5 mg twice daily 6 days\nTest Amber -1.2 mg/dL -2.0 – -0.8"])
        self.assertEqual(len(doc["rows"]),1)
        self.assertEqual(doc["labs"][0]["low"],"-2.0")

    def test_unclear_fields(self):
        result=parse_pages(["Demo Beta | unclear | Twice daily | 7 days"])
        self.assertEqual(result["rows"][0]["strength"],"")
        self.assertTrue(result["rows"][0]["flags"])

    def test_tsv_and_low_confidence(self):
        header="level\tpage\tblock\tpar\tline\tword\tleft\ttop\twidth\theight\tconf\ttext"
        tsv=header+"\n5\t1\t1\t1\t1\t1\t0\t0\t4\t3\t95.2\tDemo\n5\t1\t1\t1\t1\t2\t5\t0\t4\t3\t35.1\tAlpha"
        text,scores=decode_tsv(tsv)
        self.assertEqual((text,scores),("Demo Alpha",[35]))
        doc=parse_pages([text+" 12 mg twice daily 2 days"],{(1,1):35})
        self.assertIn("Low OCR",doc["rows"][0]["flags"][0])

    def test_day_first_and_conflict(self):
        self.assertEqual(parse_pages(["Date: 28/12/2026"])["date"],"2026-12-28")
        self.assertEqual(parse_pages(["Date: 02/03/2026"])["date"],"")
        result=parse_pages(["Date: 2026.12.28\nDate: 27/12/2026"])
        self.assertTrue(result["alerts"])
        self.assertEqual(result["date"],"")

    def test_duplicate_name_and_unsupported_lab(self):
        doc=parse_pages(["Demo A 1 mg daily 1 day\nDemo A 1 mg daily 1 day\nMarker U <4 ppm 5 - 10"])
        self.assertTrue(all(any("Repeated" in w for w in row["flags"]) for row in doc["rows"]))
        self.assertEqual(doc["labs"],[])

    def test_busy_port_fallback(self):
        with socket.socket() as occupied:
            occupied.bind(("127.0.0.1",0))
            occupied.listen()
            preferred=occupied.getsockname()[1]
            with bind_local(preferred) as next_socket:
                self.assertNotEqual(next_socket.getsockname()[1],preferred)
                self.assertEqual(next_socket.getsockname()[0],"127.0.0.1")

    def test_limits(self):
        with self.assertRaises(ValueError):
            parse_pages(["X 12 % 9 - 14\n"*41])
        with self.assertRaises(ValueError):
            parse_pages(["line\n"*501])


if __name__=="__main__":
    unittest.main()
