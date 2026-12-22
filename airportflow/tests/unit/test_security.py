from __future__ import annotations

import pytest
from fastapi import HTTPException

from airportflow_common.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    require_roles,
    verify_password,
)


def test_password_hash_is_salted_and_verifiable():
    h1 = hash_password("SecurePass123!")
    h2 = hash_password("SecurePass123!")
    assert h1 != h2
    assert "SecurePass123!" not in h1
    assert verify_password("SecurePass123!", h1) is True
    assert verify_password("WrongPass!", h1) is False


def test_jwt_roundtrip_and_signature_verification():
    secret = "test-secret-key"
    token = create_access_token(
        subject="42",
        email="op@airportflow.pl",
        role="OPERATOR",
        full_name="Jan Testowy",
        secret=secret,
        expires_minutes=10,
    )
    payload = decode_access_token(token, secret)
    assert payload["sub"] == "42"
    assert payload["role"] == "OPERATOR"
    assert "flights:write" in payload["permissions"]

    with pytest.raises(ValueError):
        decode_access_token(token, "wrong-secret")


def test_jwt_expired_is_rejected():
    token = create_access_token(
        subject="1",
        email="a@airportflow.pl",
        role="ADMIN",
        full_name="Admin",
        secret="s",
        expires_minutes=-1,
    )
    with pytest.raises(ValueError, match="wygasl"):
        decode_access_token(token, "s")


def test_rbac_require_roles():
    user = {"role": "WORKER"}
    require_roles(user, {"WORKER", "OPERATOR"})
    with pytest.raises(HTTPException) as exc:
        require_roles(user, {"ADMIN", "MANAGER"})
    assert exc.value.status_code == 403
