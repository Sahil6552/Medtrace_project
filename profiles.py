"""Local demo profiles. No mail, network identity service or reset flow."""
from hashlib import sha256, scrypt
from pathlib import Path
import os
import hmac
import secrets
import sqlite3
import time
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

def workspace(home, env):
    """Respect explicit overrides, then reuse the first existing native workspace."""
    choices = [
        ("MEDTRACE_DB", home / ".medtrace" / "workspace.db", "medtrace"),
        ("RXLENS_DB", home / ".rxlens" / "workspace.db", "rxlens"),
        ("SCANPLUS_DB", home / ".scanplus-pro" / "workspace.db", "scanplus_pro"),
    ]
    # An existing database keeps its cookie names, even if selected with a new override.
    aliases = {path: prefix for _, path, prefix in choices}
    for variable, _, prefix in choices:
        if env.get(variable):
            selected = Path(env[variable]).expanduser()
            return selected, aliases.get(selected, prefix)
    for _, path, prefix in choices:
        if path.is_file():
            return path, prefix
    return choices[0][1], choices[0][2]


DATABASE, COOKIE_PREFIX = workspace(Path.home(), os.environ)
SESSION = COOKIE_PREFIX + "_profile"
GUEST = COOKIE_PREFIX + "_guest"
SESSION_TTL = 12*60*60
GUEST_TTL = 30*86400


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=r"^[A-Za-z0-9_-]{3,32}$")
    password: str = Field(min_length=10, max_length=128)


def init_tables(db):
    db.execute("""CREATE TABLE IF NOT EXISTS accounts(
        name TEXT PRIMARY KEY, id TEXT NOT NULL UNIQUE, salt BLOB NOT NULL, digest BLOB NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS sessions(
        id TEXT PRIMARY KEY, name TEXT NOT NULL REFERENCES accounts(name), expires INTEGER NOT NULL)""")


def fingerprint(key):
    return sha256(key.encode()).hexdigest()


def password_key(password, salt):
    return scrypt(password.encode(), salt=salt, n=2**15, r=8, p=2, maxmem=64*1024*1024)


def identity(db, request):
    token = request.cookies.get(SESSION)
    if token:
        result = db.execute("""SELECT a.id,a.name FROM accounts a JOIN sessions s ON a.name=s.name
                               WHERE s.id=? AND s.expires>?""", (fingerprint(token), time.time())).fetchone()
        if result:
            return result
    return ("guest-" + fingerprint(request.state.guest), None)


def sign_in(db, request, response, credentials, register):
    name = credentials.username.lower()
    if register:
        salt = secrets.token_bytes(16)
        try:
            db.execute("INSERT INTO accounts VALUES (?,?,?,?)",
                       (name, secrets.token_hex(20), salt, password_key(credentials.password, salt)))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "That local username is taken.") from None
    else:
        record = db.execute("SELECT salt,digest FROM accounts WHERE name=?", (name,)).fetchone()
        actual = password_key(credentials.password, record[0] if record else secrets.token_bytes(16))
        if not record or not hmac.compare_digest(record[1], actual):
            raise HTTPException(401, "Check your local username and passphrase.")
    token = secrets.token_hex(32)
    db.execute("DELETE FROM sessions WHERE expires<=? OR id=?",
               (time.time(), fingerprint(request.cookies.get(SESSION, ""))))
    db.execute("INSERT INTO sessions VALUES(?,?,?)", (fingerprint(token), name, int(time.time())+SESSION_TTL))
    response.set_cookie(SESSION, token, httponly=True, samesite="strict", max_age=SESSION_TTL)
    return {"profile":name}


def sign_out(db, request, response):
    db.execute("DELETE FROM sessions WHERE id=?", (fingerprint(request.cookies.get(SESSION,"")),))
    response.delete_cookie(SESSION, httponly=True, samesite="strict")
    return {"profile":None}
