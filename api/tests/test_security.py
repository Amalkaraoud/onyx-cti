import time

import jwt
import pytest

from onyx_api.ratelimit import RateLimiter
from onyx_api.security import hash_password, issue_token, read_token, verify_password

SECRET = "k" * 40


def test_password_round_trip_and_salt() -> None:
    h1, h2 = hash_password("pw-123456789012"), hash_password("pw-123456789012")
    assert h1 != h2 and h1.startswith("scrypt$")
    assert verify_password("pw-123456789012", h1)
    assert not verify_password("wrong", h1)
    assert not verify_password("x", "not-a-hash")
    assert not verify_password("x", "bcrypt$1$2$3$4$5")


def test_token_round_trip() -> None:
    t, _ = issue_token(SECRET, "ana", "analyst", 5)
    claims = read_token(SECRET, t)
    assert claims["sub"] == "ana" and claims["role"] == "analyst"


def test_token_rejects_tampering_other_secret_and_none_alg() -> None:
    t, _ = issue_token(SECRET, "ana", "analyst", 5)
    with pytest.raises(jwt.PyJWTError):
        read_token("other" * 10, t)
    forged = jwt.encode({"sub": "ana", "role": "admin", "exp": int(time.time()) + 60}, None, algorithm="none")
    with pytest.raises(jwt.PyJWTError):
        read_token(SECRET, forged)


def test_rate_limiter_window() -> None:
    rl = RateLimiter(2, window_seconds=10)
    assert rl.hit("a", now=0)[0] and rl.hit("a", now=1)[0]
    allowed, retry = rl.hit("a", now=2)
    assert not allowed and retry >= 1
    assert rl.hit("b", now=2)[0]
    assert rl.hit("a", now=11)[0]
    rl.reset("a")
    assert rl.hit("a", now=11.5)[0]
