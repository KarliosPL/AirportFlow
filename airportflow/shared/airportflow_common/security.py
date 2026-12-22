"""Bezpieczenstwo: hashowanie hasel (PBKDF2-SHA256), JWT (HS256) oraz RBAC."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any, Callable, Dict, List, Optional, Set

from fastapi import Depends, HTTPException, Request, status

from .config import Settings

PBKDF2_ITERATIONS = 120_000

# Macierz uprawnien RBAC dla rol MVP z Raportu 1 (rozdzial 7.1 i 10)
ROLE_PERMISSIONS: Dict[str, List[str]] = {
    "ADMIN": [
        "users:read",
        "users:write",
        "roles:manage",
        "audit:read",
        "logs:read",
        "flights:read",
        "flights:write",
        "infra:read",
        "infra:write",
        "allocations:read",
        "allocations:write",
        "tasks:read",
        "tasks:write",
        "tasks:status",
        "personnel:read",
        "personnel:write",
        "resources:read",
        "resources:write",
        "reports:read",
    ],
    "MANAGER": [
        "flights:read",
        "flights:write",
        "infra:read",
        "infra:write",
        "allocations:read",
        "allocations:write",
        "tasks:read",
        "tasks:write",
        "tasks:status",
        "personnel:read",
        "personnel:write",
        "resources:read",
        "resources:write",
        "reports:read",
        "audit:read",
    ],
    "OPERATOR": [
        "flights:read",
        "flights:write",
        "infra:read",
        "allocations:read",
        "allocations:write",
        "tasks:read",
        "tasks:status",
        "personnel:read",
        "resources:read",
        "reports:read",
    ],
    "PLANNER": [
        "flights:read",
        "infra:read",
        "allocations:read",
        "tasks:read",
        "tasks:write",
        "personnel:read",
        "personnel:write",
        "resources:read",
        "resources:write",
        "reports:read",
    ],
    "WORKER": [
        "flights:read",
        "infra:read",
        "tasks:read_own",
        "tasks:status",
        "personnel:read_own",
        "resources:read",
    ],
}


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def hash_password(password: str, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Generuje bezpieczny hash hasla PBKDF2-SHA256 z losowa sola (NFR-05)."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("ascii"),
        iterations,
    )
    return f"pbkdf2_sha256${iterations}${salt}${dk.hex()}"


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Weryfikuje haslo w czasie stalym przeciwko hash PBKDF2-SHA256."""
    try:
        scheme, iter_str, salt, expected_hex = password_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
    except (ValueError, AttributeError):
        return False

    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("ascii"),
        iterations,
    )
    return hmac.compare_digest(dk.hex(), expected_hex)


def create_access_token(
    subject: str,
    email: str,
    role: str,
    full_name: str,
    secret: str,
    airport_id: Optional[int] = None,
    expires_minutes: int = 480,
    extra_permissions: Optional[List[str]] = None,
) -> str:
    """Tworzy standardowy token JWT HS256 (RFC 7519)."""
    now = int(time.time())
    permissions = sorted(set(ROLE_PERMISSIONS.get(role.upper(), [])) | set(extra_permissions or []))
    header = {"alg": "HS256", "typ": "JWT"}
    payload: Dict[str, Any] = {
        "sub": str(subject),
        "email": email,
        "role": role.upper(),
        "name": full_name,
        "airport_id": airport_id,
        "permissions": permissions,
        "iat": now,
        "exp": now + (expires_minutes * 60),
    }
    header_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"


def decode_access_token(token: str, secret: str) -> Dict[str, Any]:
    """Dekoduje i weryfikuje podpis oraz czas waznosci tokena JWT HS256."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Nieprawidlowy format tokena JWT.")
    header_b64, payload_b64, signature_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_sig = _b64url_decode(signature_b64)
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Nieprawidlowy podpis tokena JWT.")

    header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
    if header.get("alg") != "HS256":
        raise ValueError("Nieobslugiwany algorytm JWT.")

    payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    exp = payload.get("exp")
    if exp is None or int(time.time()) >= int(exp):
        raise ValueError("Token JWT wygasl.")
    return payload


def extract_bearer_token(request: Request) -> str:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Brak poprawnego naglowka Authorization: Bearer <token>.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth_header[7:].strip()


def make_auth_dependency(settings: Settings) -> Callable[..., Dict[str, Any]]:
    """Tworzy zaleznosc FastAPI wymuszajaca uwierzytelnienie JWT (NFR-03)."""

    def _current_user(request: Request) -> Dict[str, Any]:
        token = extract_bearer_token(request)
        try:
            payload = decode_access_token(token, settings.jwt_secret)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(exc),
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        payload["_raw_token"] = token
        return payload

    return _current_user


def require_roles(user: Dict[str, Any], allowed_roles: Set[str]) -> None:
    """Weryfikuje role RBAC po stronie mikroserwisu (NFR-04)."""
    role = str(user.get("role", "")).upper()
    if role not in {r.upper() for r in allowed_roles}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Rola '{role}' nie ma uprawnien do tej operacji.",
        )


def require_permission(user: Dict[str, Any], permission: str) -> None:
    perms = set(user.get("permissions") or [])
    if permission not in perms and str(user.get("role", "")).upper() != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Brak wymaganego uprawnienia: {permission}.",
        )


def make_role_dependency(
    auth_dep: Callable[..., Dict[str, Any]],
    *allowed_roles: str,
) -> Callable[..., Dict[str, Any]]:
    allowed = {r.upper() for r in allowed_roles}

    def _checker(user: Dict[str, Any] = Depends(auth_dep)) -> Dict[str, Any]:
        require_roles(user, allowed)
        return user

    return _checker


def get_internal_service_token() -> str:
    return os.getenv("INTERNAL_SERVICE_TOKEN", "airportflow-internal-mesh-2026")
