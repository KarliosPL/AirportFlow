from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Deque, Dict, Tuple

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from airportflow_common.config import get_settings
from airportflow_common.http_client import CircuitBreakerOpenError, ResilientServiceClient
from airportflow_common.logging_utils import configure_logging
from airportflow_common.security import decode_access_token

settings = get_settings("api-gateway")
logger = configure_logging(settings.service_name, settings.log_level)
http_client = ResilientServiceClient(
    timeout=settings.http_timeout_seconds,
    retries=settings.http_retries,
)

# Mapa routingu: prefiks sciezki -> klucz mikroserwisu
ROUTE_MAP: Tuple[Tuple[str, str], ...] = (
    ("/api/v1/auth", "identity"),
    ("/api/v1/users", "identity"),
    ("/api/v1/roles", "identity"),
    ("/api/v1/flights", "flight"),
    ("/api/v1/airlines", "flight"),
    ("/api/v1/aircraft", "flight"),
    ("/api/v1/airports", "infrastructure"),
    ("/api/v1/runways", "infrastructure"),
    ("/api/v1/stands", "infrastructure"),
    ("/api/v1/gates", "infrastructure"),
    ("/api/v1/allocations", "allocation"),
    ("/api/v1/tasks", "task"),
    ("/api/v1/shifts", "personnel"),
    ("/api/v1/assignments", "personnel"),
    ("/api/v1/resources", "resource"),
    ("/api/v1/reservations", "resource"),
    ("/api/v1/audit", "reporting"),
    ("/api/v1/reports", "reporting"),
)

PUBLIC_PATHS = {
    "/api/v1/auth/login",
    "/health",
    "/api/v1/health/cluster",
}

# Prosty sliding-window Rate Limiter w pamieci per adres IP klienta (ograniczony rozmiar mapy)
MAX_RATE_BUCKET_IPS = 10_000
_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)


def _evict_stale_buckets(now: float, window: float) -> None:
    stale_keys = [ip for ip, b in _rate_buckets.items() if not b or (now - b[-1]) > window]
    for ip in stale_keys:
        _rate_buckets.pop(ip, None)
    if len(_rate_buckets) >= MAX_RATE_BUCKET_IPS:
        overflow = len(_rate_buckets) - MAX_RATE_BUCKET_IPS + 1
        oldest = sorted(_rate_buckets.items(), key=lambda item: item[1][-1] if item[1] else 0.0)[:overflow]
        for ip, _ in oldest:
            _rate_buckets.pop(ip, None)


def _check_rate_limit(client_ip: str) -> bool:
    now = time.monotonic()
    window = 60.0
    if client_ip not in _rate_buckets and len(_rate_buckets) >= MAX_RATE_BUCKET_IPS:
        _evict_stale_buckets(now, window)
    bucket = _rate_buckets[client_ip]
    while bucket and (now - bucket[0]) > window:
        bucket.popleft()
    if len(bucket) >= settings.rate_limit_per_minute:
        return False
    bucket.append(now)
    return True


def _resolve_target_service(path: str) -> str:
    for prefix, service_key in ROUTE_MAP:
        if path == prefix or path.startswith(prefix + "/"):
            return service_key
    raise HTTPException(status_code=404, detail=f"Nie znaleziono trasy dla sciezki: {path}")


_cors_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip() and o.strip() != "*"]

app = FastAPI(
    title="AirportFlow API Gateway",
    description="Centralna brama API: routing, weryfikacja JWT, rate limiting, Circuit Breaker i agregacja healthcheck.",
    version=settings.service_version,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins or ["http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Internal-Token"],
)


@app.get("/health", tags=["Health"])
def health() -> Dict[str, object]:
    return {
        "service": settings.service_name,
        "status": "healthy",
        "version": settings.service_version,
        "circuit_breakers": http_client.breaker_status(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/health/cluster", tags=["Health"])
async def cluster_health() -> Dict[str, object]:
    results: Dict[str, object] = {}
    all_ok = True
    for key, base_url in settings.service_urls.items():
        try:
            resp = await http_client.request("GET", base_url, "/health")
            if resp.status_code == 200:
                results[key] = resp.json()
            else:
                all_ok = False
                results[key] = {"status": "degraded", "http_status": resp.status_code}
        except Exception as exc:
            all_ok = False
            results[key] = {"status": "offline", "error": str(exc)}
    return {
        "gateway": "healthy",
        "cluster_status": "healthy" if all_ok else "degraded",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "services": results,
    }


@app.api_route(
    "/api/v1/{full_path:path}",
    methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    include_in_schema=False,
)
async def proxy_request(request: Request, full_path: str) -> Response:
    path = f"/api/v1/{full_path}"
    client_ip = request.client.host if request.client else "unknown"
    if not _check_rate_limit(client_ip):
        return JSONResponse(
            status_code=429,
            content={"detail": "Przekroczono limit zadan (Rate Limit). Sprobuj ponownie za chwile."},
        )

    # Wstepna weryfikacja JWT na bramie API (NFR-03)
    forward_headers: Dict[str, str] = {}
    if path not in PUBLIC_PATHS:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Wymagane uwierzytelnienie JWT (Authorization: Bearer <token>)."},
            )
        token = auth_header[7:].strip()
        try:
            claims = decode_access_token(token, settings.jwt_secret)
        except ValueError as exc:
            return JSONResponse(status_code=401, content={"detail": str(exc)})
        forward_headers["Authorization"] = auth_header
        forward_headers["X-User-Id"] = str(claims.get("sub", ""))
        forward_headers["X-User-Role"] = str(claims.get("role", ""))

    content_type = request.headers.get("Content-Type")
    if content_type:
        forward_headers["Content-Type"] = content_type

    service_key = _resolve_target_service(path)
    base_url = settings.service_urls[service_key]
    body_bytes = await request.body()
    json_payload = None
    if body_bytes and "application/json" in (content_type or ""):
        import json

        try:
            json_payload = json.loads(body_bytes.decode("utf-8"))
        except Exception:
            return JSONResponse(status_code=400, content={"detail": "Nieprawidlowy format JSON."})

    try:
        upstream = await http_client.request(
            method=request.method,
            base_url=base_url,
            path=path,
            headers=forward_headers,
            params=dict(request.query_params),
            json_body=json_payload,
        )
    except CircuitBreakerOpenError as exc:
        logger.error("Circuit breaker otwarty", extra={"extra_data": {"service": service_key}})
        return JSONResponse(status_code=503, content={"detail": str(exc), "service": service_key})
    except Exception as exc:
        logger.error(
            "Blad komunikacji z mikroserwisem",
            extra={"extra_data": {"service": service_key, "path": path, "error": str(exc)}},
        )
        return JSONResponse(
            status_code=502,
            content={"detail": f"Usluga '{service_key}' jest chwilowo niedostepna.", "service": service_key},
        )

    excluded = {"content-encoding", "transfer-encoding", "content-length", "connection"}
    resp_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in excluded}
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers=resp_headers,
        media_type=upstream.headers.get("content-type"),
    )
