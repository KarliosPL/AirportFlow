from __future__ import annotations

import csv
import io
import json
import time
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from airportflow_common.config import get_settings
from airportflow_common.database import (
    Base,
    create_service_engine,
    create_session_factory,
    db_session_dependency,
)
from airportflow_common.http_client import ResilientServiceClient
from airportflow_common.logging_utils import configure_logging, mask_email, mask_sensitive
from airportflow_common.schemas import AuditEventPayload, HealthResponse
from airportflow_common.security import (
    get_internal_service_token,
    make_auth_dependency,
    require_roles,
)

from .analytics import compute_airline_activity, forecast_passenger_traffic
from .models import ZdarzenieAudytowe
from .schemas import AuditEventOut, DashboardSummary
from .seed import seed_audit

settings = get_settings("reporting-audit-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("reporting"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
http_client = ResilientServiceClient(timeout=settings.http_timeout_seconds, retries=1)


async def _fetch_list(service_key: str, path: str, statuses: Dict[str, str]) -> List[Dict[str, Any]]:
    headers = {"X-Internal-Token": get_internal_service_token()}
    url = settings.service_urls[service_key]
    try:
        resp = await http_client.request("GET", url, path, headers=headers)
        if resp.status_code == 200:
            statuses[service_key] = "ok"
            return resp.json()
        statuses[service_key] = f"http_{resp.status_code}"
    except Exception as exc:
        logger.warning(
            "Nie udalo sie pobrac danych do dashboardu",
            extra={"extra_data": {"service": service_key, "path": path, "error": str(exc)}},
        )
        statuses[service_key] = "unavailable"
    return []


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_audit(db)
    logger.info("Usluga reporting-audit-service uruchomiona")
    yield


app = FastAPI(
    title="AirportFlow Reporting, Analytics & Audit Service",
    description="Centralny rejestr audytowy, dashboard KPI, wspolczynniki aktywnosci linii i prognoza pasazerow (M09/M15).",
    version=settings.service_version,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(
        service=settings.service_name,
        version=settings.service_version,
        db_mode=settings.db_mode,
        timestamp=datetime.now(timezone.utc),
    )


@app.post("/api/v1/audit/events", response_model=AuditEventOut, status_code=201, tags=["Audit"])
def ingest_audit_event(
    payload: AuditEventPayload,
    request: Request,
    db: Session = Depends(get_db),
) -> AuditEventOut:
    # Wymaga tokenu wewnetrznego lub poprawnego JWT (ochrona przed spoofingiem audytu)
    if request.headers.get("X-Internal-Token") != get_internal_service_token():
        actor = get_current_user(request)
        require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR", "PLANNER", "WORKER"})

    safe_email = mask_email(payload.actor_email) if payload.actor_email else None
    safe_details = mask_sensitive(payload.details)
    event = ZdarzenieAudytowe(
        typ_zdarzenia=payload.event_type,
        zrodlo_serwisu=payload.source_service,
        typ_encji=payload.entity_type,
        id_encji=payload.entity_id,
        id_aktora=payload.actor_id,
        email_aktora=safe_email,
        rola_aktora=payload.actor_role,
        poziom=payload.severity.upper(),
        podsumowanie=payload.summary,
        szczegoly_json=json.dumps(safe_details, ensure_ascii=False),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@app.get("/api/v1/audit/events", response_model=List[AuditEventOut], tags=["Audit"])
def list_audit_events(
    source_service: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[AuditEventOut]:
    require_roles(actor, {"ADMIN", "MANAGER"})
    q = db.query(ZdarzenieAudytowe)
    if source_service:
        q = q.filter(ZdarzenieAudytowe.zrodlo_serwisu == source_service)
    if severity:
        q = q.filter(ZdarzenieAudytowe.poziom == severity.upper())
    if event_type:
        q = q.filter(ZdarzenieAudytowe.typ_zdarzenia == event_type)
    return q.order_by(ZdarzenieAudytowe.utworzono_at.desc()).limit(limit).all()


@app.get("/api/v1/reports/dashboard", response_model=DashboardSummary, tags=["Reports"])
async def get_dashboard(
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR", "PLANNER"})
    t0 = time.perf_counter()
    statuses: Dict[str, str] = {}

    flights = await _fetch_list("flight", "/api/v1/flights", statuses)
    tasks = await _fetch_list("task", "/api/v1/tasks", statuses)
    allocations = await _fetch_list("allocation", "/api/v1/allocations", statuses)
    gates = await _fetch_list("infrastructure", "/api/v1/gates", statuses)
    stands = await _fetch_list("infrastructure", "/api/v1/stands", statuses)
    resources = await _fetch_list("resource", "/api/v1/resources", statuses)
    reservations = await _fetch_list("resource", "/api/v1/reservations", statuses)

    flight_status_counts = dict(Counter(str(f.get("status", "UNKNOWN")) for f in flights))
    task_status_counts = dict(Counter(str(t.get("status", "UNKNOWN")) for t in tasks))

    active_flights = sum(
        1 for f in flights if f.get("status") in {"ODPRAWA", "BOARDING", "OPOZNIONY", "W_LOCIE"}
    )
    delayed_flights = sum(
        1 for f in flights if int(f.get("minuty_opoznienia") or 0) > 15 or f.get("status") == "OPOZNIONY"
    )
    non_cancelled = [f for f in flights if f.get("status") != "ODWOLANY"]
    on_time = sum(1 for f in non_cancelled if int(f.get("minuty_opoznienia") or 0) <= 15)
    otp = round((on_time / len(non_cancelled)) * 100.0, 1) if non_cancelled else 100.0
    total_pax = sum(int(f.get("liczba_pasazerow") or 0) for f in non_cancelled)

    audit_total = db.query(ZdarzenieAudytowe).count()
    warn_err_total = (
        db.query(ZdarzenieAudytowe)
        .filter(ZdarzenieAudytowe.poziom.in_(["WARNING", "ERROR"]))
        .count()
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return DashboardSummary(
        wygenerowano_at=datetime.now(timezone.utc),
        czas_agregacji_ms=elapsed_ms,
        loty_lacznie=len(flights),
        loty_aktywne=active_flights,
        loty_opoznione=delayed_flights,
        punktualnosc_otp_proc=otp,
        pasazerowie_lacznie=total_pax,
        loty_wg_statusu=flight_status_counts,
        zadania_lacznie=len(tasks),
        zadania_wg_statusu=task_status_counts,
        przydzialy_aktywne=sum(1 for a in allocations if a.get("status") in {"AKTYWNY", "PLANOWANY"}),
        bramki_dostepne=sum(1 for g in gates if g.get("status") == "AKTYWNA"),
        bramki_lacznie=len(gates),
        stanowiska_wolne=sum(1 for s in stands if s.get("status") == "WOLNE"),
        stanowiska_lacznie=len(stands),
        zasoby_dostepne=sum(1 for r in resources if r.get("status") == "DOSTEPNY"),
        zasoby_lacznie=len(resources),
        rezerwacje_aktywne=sum(1 for r in reservations if r.get("status") in {"POTWIERDZONA", "OCZEKUJACA"}),
        zdarzenia_audytowe_lacznie=audit_total,
        ostrzezenia_i_bledy=warn_err_total,
        aktywnosc_linii=compute_airline_activity(flights),
        prognoza_pasazerow=forecast_passenger_traffic(flights),
        uslugi_status=statuses,
    )


@app.get("/api/v1/reports/flights/export.csv", tags=["Reports"])
async def export_flights_csv(actor: Dict[str, Any] = Depends(get_current_user)) -> StreamingResponse:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    statuses: Dict[str, str] = {}
    flights = await _fetch_list("flight", "/api/v1/flights", statuses)
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(
        ["ID", "Numer lotu", "Linia", "Samolot", "Typ", "Planowany wylot", "Planowany przylot", "Status", "Opoznienie (min)", "Pasazerowie"]
    )
    for f in flights:
        writer.writerow(
            [
                f.get("id_lotu"),
                f.get("numer_lotu"),
                f.get("linia_nazwa"),
                f.get("samolot_reg"),
                f.get("typ_operacji"),
                f.get("planowany_wylot"),
                f.get("planowany_przylot"),
                f.get("status"),
                f.get("minuty_opoznienia"),
                f.get("liczba_pasazerow"),
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="airportflow_raport_lotow.csv"'},
    )
