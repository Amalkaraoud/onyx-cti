"""Sign-in and account management."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import Principal, admin, audit, client_ip, db, optional_user, settings
from ..models import User
from ..schemas import LoginIn, UserIn
from ..security import DUMMY_HASH, hash_password, issue_token, verify_password
from ..services import iso

router = APIRouter(prefix="/api", tags=["auth"])


@router.post("/auth/token")
def login(
    body: LoginIn, request: Request, session: Session = Depends(db), cfg: Settings = Depends(settings)
) -> dict[str, Any]:
    """Exchange a username and password for a short-lived bearer token."""
    limiter = request.app.state.login_limiter
    key = f"{client_ip(request)}|{body.username.lower()}"
    allowed, retry = limiter.hit(key)
    if not allowed:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "too many sign-in attempts", headers={"Retry-After": str(retry)}
        )
    user = session.scalar(select(User).where(User.username == body.username))
    ok = verify_password(body.password, user.password_hash if user else DUMMY_HASH)
    if not user or not ok or user.disabled:
        audit(session, request, body.username[:64], "auth.failure")
        session.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong username or password")
    limiter.reset(key)
    token, expires = issue_token(cfg.jwt_secret, user.username, user.role, cfg.token_minutes)
    audit(session, request, user.username, "auth.success")
    session.commit()
    return {
        "access_token": token,
        # The token type is "bearer"; it is not a password.
        "token_type": "bearer",  # nosec B105
        "expires_at": iso(expires),
        "role": user.role,
    }


@router.get("/auth/me")
def me(user: Principal | None = Depends(optional_user)) -> dict[str, Any]:
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "sign in first", headers={"WWW-Authenticate": "Bearer"})
    return {"username": user.username, "role": user.role}


@router.get("/users", tags=["admin"])
def list_users(_: Principal = Depends(admin), session: Session = Depends(db)) -> dict[str, Any]:
    rows = session.scalars(select(User).order_by(User.username))
    return {
        "items": [
            {"username": u.username, "role": u.role, "disabled": u.disabled, "created_at": iso(u.created_at)}
            for u in rows
        ]
    }


@router.post("/users", tags=["admin"], status_code=201)
def create_user(
    body: UserIn, request: Request, actor: Principal = Depends(admin), session: Session = Depends(db)
) -> dict[str, Any]:
    if session.scalar(select(User).where(User.username == body.username)):
        raise HTTPException(409, "username taken")
    session.add(User(username=body.username, password_hash=hash_password(body.password), role=body.role))
    audit(session, request, actor.username, "user.create", body.username, role=body.role)
    session.commit()
    return {"username": body.username, "role": body.role}


@router.post("/users/{username}/disable", tags=["admin"])
def disable_user(
    username: str, request: Request, actor: Principal = Depends(admin), session: Session = Depends(db)
) -> dict[str, Any]:
    user = session.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(404, "no such user")
    if user.username == actor.username:
        raise HTTPException(400, "you cannot disable your own account")
    user.disabled = True
    audit(session, request, actor.username, "user.disable", username)
    session.commit()
    return {"username": username, "disabled": True}
