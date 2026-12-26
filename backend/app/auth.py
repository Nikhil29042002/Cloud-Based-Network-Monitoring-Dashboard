import time
import uuid
from collections import defaultdict

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field

from .db import engine, env, query, rows

router = APIRouter(prefix="/api/v1/auth")
origin = env["ORIGIN"]
secret = env["JWT_SECRET"]
attempts = defaultdict(list)
hasher = PasswordHasher()


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


def deny():
    raise HTTPException(401, "Sign in required")


def decode(token, kind="access"):
    try:
        data = jwt.decode(token or "", secret, algorithms=["HS256"])
        if data["kind"] == kind:
            return data
    except jwt.InvalidTokenError:
        pass
    deny()


def identify(token):
    d = decode(token)
    matches = rows(
        "select id,email,role from users where id=:id and session_id=:sid", **d
    )
    if not matches:
        deny()
    return matches[0]


@router.get("/me")
def user(request: Request) -> dict:
    return identify(request.cookies.get("access"))


def admin(u=Depends(user)):
    if u["role"] != "Administrator":
        raise HTTPException(403, "Administrator required")
    return u


def audit(c, u, action):
    query(
        c, "insert into audit_logs(user_id,action) values(:u,:a)", u=u["id"], a=action
    )


def issue(c, response, u, sid):
    rid = str(uuid.uuid4())
    query(
        c,
        "update users set session_id=:s,refresh_id=:r where id=:i",
        s=sid,
        r=rid,
        i=u["id"],
    )
    for kind, duration in [("access", 900), ("refresh", 604800)]:
        token = jwt.encode(
            dict(
                id=u["id"],
                sid=sid,
                kind=kind,
                jti=rid if kind == "refresh" else str(uuid.uuid4()),
                exp=int(time.time()) + duration,
            ),
            secret,
            algorithm="HS256",
        )
        response.set_cookie(
            kind,
            token,
            max_age=duration,
            httponly=True,
            samesite="strict",
            secure=env.get("SECURE") == "true",
            path="/" if kind == "access" else "/api/v1/auth",
        )
    return {k: u[k] for k in ("id", "email", "role")}


@router.post("/login")
def login(body: Login, request: Request, response: Response) -> dict:
    key = request.client.host
    now = time.monotonic()
    attempts[key] = [t for t in attempts[key] if now - t < 60]
    if len(attempts[key]) >= 10:
        raise HTTPException(429, "Try again in one minute")
    attempts[key].append(now)
    with engine.begin() as c:
        u = query(c, "select * from users where email=:e", e=body.email.lower()).first()
        if not u:
            deny()
        try:
            hasher.verify(u.password, body.password)
        except VerifyMismatchError:
            deny()
        attempts.pop(key, None)
        audit(c, u, "login")
        return issue(c, response, u, str(uuid.uuid4()))


@router.post("/refresh")
def refresh(request: Request, response: Response) -> dict:
    d = decode(request.cookies.get("refresh"), "refresh")
    with engine.begin() as c:
        u = query(
            c,
            "select * from users where id=:id and session_id=:sid and refresh_id=:jti for update",
            **d,
        ).first()
        if not u:
            deny()
        return issue(c, response, u, d["sid"])


@router.post("/logout")
def logout(response: Response, u=Depends(user)) -> dict:
    with engine.begin() as c:
        query(c, "update users set session_id=null,refresh_id=null where id=:id", **u)
        audit(c, u, "logout")
    response.delete_cookie("access")
    response.delete_cookie("refresh", path="/api/v1/auth")
    return {"ok": True}
