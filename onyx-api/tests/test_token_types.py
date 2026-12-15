"""An access token opens the API; a refresh token must not."""

import asyncio

import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from onyx_api.auth import jwt as auth


def _call(token: str):
    creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)
    return asyncio.run(auth.get_current_user(bearer=creds, basic=None, api_key=None))


def test_access_token_is_accepted():
    user = _call(auth.create_access_token("u1", "analyst", auth.Role.ANALYST))
    assert user.username == "analyst" and user.role == auth.Role.ANALYST


def test_refresh_token_is_rejected_as_api_credential():
    with pytest.raises(HTTPException) as exc:
        _call(auth.create_refresh_token("u1"))
    assert exc.value.status_code == 401
