"""Wspolne schematy Pydantic dla kontraktow OpenAPI i zdarzen audytowych."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    service: str
    status: str = "healthy"
    version: str = "1.0.0"
    db_mode: str = "sqlite"
    db_status: str = "ok"
    timestamp: datetime


class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
    service: Optional[str] = None


class AuditEventPayload(BaseModel):
    event_type: str = Field(..., examples=["FlightStatusChanged"])
    source_service: str = Field(..., examples=["flight-service"])
    entity_type: str = Field(..., examples=["Lot"])
    entity_id: Optional[str] = None
    actor_id: Optional[int] = None
    actor_email: Optional[str] = None
    actor_role: Optional[str] = None
    severity: str = Field(default="INFO", examples=["INFO", "WARNING", "ERROR"])
    summary: str
    details: Dict[str, Any] = Field(default_factory=dict)
