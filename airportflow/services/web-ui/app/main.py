from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict

from fastapi import FastAPI
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
API_GATEWAY_URL = os.getenv("PUBLIC_API_GATEWAY_URL", "http://localhost:8000")

app = FastAPI(
    title="AirportFlow Web UI",
    description="Responsywny interfejs webowy systemu AirportFlow (komunikacja wylacznie przez API Gateway).",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/health", tags=["Health"])
def health() -> Dict[str, str]:
    return {
        "service": "web-ui",
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/config.js", response_class=PlainTextResponse, include_in_schema=False)
def runtime_config() -> PlainTextResponse:
    js = f'window.AIRPORTFLOW_CONFIG = {{ apiBaseUrl: "{API_GATEWAY_URL.rstrip("/")}" }};'
    return PlainTextResponse(content=js, media_type="application/javascript")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(str(BASE_DIR / "templates" / "index.html"))
