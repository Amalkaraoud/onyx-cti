"""Request-scoped dependencies: database session, client address, current user."""

from __future__ import annotations

import ipaddress
from collections.abc import Iterator
from dataclasses import dataclass

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings
from .models import AuditEvent, User
from .security import read_token

bearer = HTTPBearer(auto_error=False, description="Access token from POST /api/auth/token")


def settings(request: Request) -> Settings:
    s: Settings = request.app.state.settings
    return s


def db(request: Request) -> Iterator[Session]:
    session: Session = request.app.state.sessions()
    try:
        yield session
    finally:
        session.close()


def client_ip(request: Request) -> str:
    hops: int = request.app.state.settings.proxy_hops
    if hops:
        forwarded = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
        if len(forwarded) >= hops:
            return forwarded[-hops][:64]
    return (request.client.host if request.client else "unknown")[:64]


@dataclass(frozen=True)
class Principal:
    username: str
    role: str


def optional_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: Session = Depends(db),
) -> Principal | None:
    if creds is None:
        return None
    try:
        claims = read_token(request.app.state.settings.jwt_secret, creds.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "invalid or expired token", headers={"WWW-Authenticate": "Bearer"}
        ) from exc
    user = session.scalar(select(User).where(User.username == claims["sub"]))
    if user is None or user.disabled:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "account not available", headers={"WWW-Authenticate": "Bearer"}
        )
    # The role in the database wins over the role in the token, so a demotion
    # takes effect at once.
    return Principal(user.username, user.role)


def analyst(user: Principal | None = Depends(optional_user)) -> Principal:
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "sign in first", headers={"WWW-Authenticate": "Bearer"})
    if user.role not in {"analyst", "admin"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "analyst role required")
    return user


def admin(user: Principal = Depends(analyst)) -> Principal:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "admin role required")
    return user


def writable(request: Request) -> None:
    if request.app.state.settings.read_only:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "this instance is read-only")


def truncated_ip(address: str) -> str:
    """Keep the network, drop the host: enough to spot abuse, less personal data stored."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return "unknown"
    prefix = 24 if ip.version == 4 else 48
    return str(ipaddress.ip_network(f"{ip}/{prefix}", strict=False))


def audit(session: Session, request: Request, actor: str, action: str, target: str = "", **detail: object) -> None:
    session.add(
        AuditEvent(
            actor=actor, action=action, target=target[:256], detail=detail, client=truncated_ip(client_ip(request))
        )
    )
