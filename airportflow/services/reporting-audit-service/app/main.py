from __future__ import annotations

import csv
import io
import json
import os
import time
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from airportflow_common.config import get_settings
from airportflow_common.http_client import ResilientServiceClient
from airportflow_common.logging_utils import configure_logging
from airportflow_common.schemas import AuditEventPayload, HealthResponse
from airportflow_common.security import (
    get_internal_service_token,
    make_auth_dependency,
    require_roles,
)

from .analytics import compute_airline_operations
from .schemas import AuditEventOut, DashboardSummary
from .seed import seed_audit
from .store import AuditLogStore

settings = get_settings("reporting-audit-service")
logger = configure_logging(settings.service_name, settings.log_level)

_audit_log_path = getattr(settings, "audit_log_path", "") or os.path.join(
    settings.data_dir, "audit_events.jsonl"
)
audit_store = AuditLogStore(_audit_log_path)

get_current_user = make_auth_dependency(settings)
http_client = ResilientServiceClient(timeout=settings.http_timeout_seconds, retries=1)

PRIORITY_LABELS: Dict[int, str] = {1: "NISKI", 2: "SREDNI", 3: "WYSOKI", 4: "KRYTYCZNY"}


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
    seed_audit(audit_store)
    logger.info("Usluga reporting-audit-service uruchomiona (JSONL audit store)")
    yield


app = FastAPI(
    title="AirportFlow Reporting, Analytics & Audit Service",
    description="Centralny rejestr audytowy JSONL, dashboard KPI i statystyki operacyjne linii (M09).",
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
def health() -> HealthResponse:
    if not audit_store.is_writable():
        raise HTTPException(status_code=503, detail="Katalog logow audytowych JSONL nie jest zapisywalny.")
    return HealthResponse(
        service=settings.service_name,
        version=settings.service_version,
        db_mode="jsonl",
        db_status="ok",
        timestamp=datetime.now(timezone.utc),
    )


@app.post("/api/v1/audit/events", response_model=AuditEventOut, status_code=201, tags=["Audit"])
def ingest_audit_event(
    payload: AuditEventPayload,
    request: Request,
) -> AuditEventOut:
    # Wymaga tokenu wewnetrznego lub poprawnego JWT (ochrona przed spoofingiem audytu)
    if request.headers.get("X-Internal-Token") != get_internal_service_token():
        actor = get_current_user(request)
        require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR", "PLANNER", "WORKER"})

    event = audit_store.append(
        typ_zdarzenia=payload.event_type,
        zrodlo_serwisu=payload.source_service,
        typ_encji=payload.entity_type,
        id_encji=payload.entity_id,
        id_aktora=payload.actor_id,
        email_aktora=payload.actor_email,
        rola_aktora=payload.actor_role,
        poziom=payload.severity.upper(),
        podsumowanie=payload.summary,
        szczegoly=payload.details,
    )
    return AuditEventOut(**event)


@app.get("/api/v1/audit/events", response_model=List[AuditEventOut], tags=["Audit"])
async def list_audit_events(
    source_service: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    include_flight_history: bool = Query(default=False),
    actor: Dict[str, Any] = Depends(get_current_user),
) -> List[AuditEventOut]:
    require_roles(actor, {"ADMIN", "MANAGER"})
    events = audit_store.list_events(
        source_service=source_service,
        severity=severity,
        event_type=event_type,
        limit=limit,
    )

    if include_flight_history:
        statuses: Dict[str, str] = {}
        history = await _fetch_list(
            "flight", f"/api/v1/flights/history/all?limit={limit}", statuses
        )
        for h in history:
            ev_type = str(h.get("typ_zdarzenia") or "FlightHistoryEvent")
            if source_service and source_service != "flight-service":
                continue
            if severity and severity.upper() != "INFO":
                continue
            if event_type and ev_type != event_type:
                continue
            events.append(
                {
                    "id_zdarzenia": -int(h.get("id_zdarzenia") or 0),
                    "typ_zdarzenia": ev_type,
                    "zrodlo_serwisu": "flight-service",
                    "typ_encji": "HistoriaZdarzenLotu",
                    "id_encji": str(h.get("id_lotu")) if h.get("id_lotu") is not None else None,
                    "id_aktora": h.get("id_uzytkownika"),
                    "email_aktora": None,
                    "rola_aktora": None,
                    "poziom": "INFO",
                    "podsumowanie": (
                        f"Lot #{h.get('id_lotu')}: {ev_type} "
                        f"({h.get('stara_wartosc') or '-'} -> {h.get('nowa_wartosc') or '-'})"
                    ),
                    "szczegoly_json": json.dumps(
                        {
                            "stara_wartosc": h.get("stara_wartosc"),
                            "nowa_wartosc": h.get("nowa_wartosc"),
                            "powod": h.get("powod"),
                        },
                        ensure_ascii=False,
                    ),
                    "utworzono_at": h.get("czas_zdarzenia") or datetime.now(timezone.utc).isoformat(),
                }
            )
        events.sort(key=lambda e: str(e.get("utworzono_at", "")), reverse=True)
        events = events[:limit]

    return [AuditEventOut(**e) for e in events]


@app.get("/api/v1/reports/dashboard", response_model=DashboardSummary, tags=["Reports"])
async def get_dashboard(
    actor: Dict[str, Any] = Depends(get_current_user),
) -> DashboardSummary:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR", "PLANNER"})
    t0 = time.perf_counter()
    statuses: Dict[str, str] = {}

    flights = await _fetch_list("flight", "/api/v1/flights", statuses)
    tasks = await _fetch_list("task", "/api/v1/tasks", statuses)
    allocations = await _fetch_list("allocation", "/api/v1/allocations", statuses)
    runways = await _fetch_list("infrastructure", "/api/v1/runways", statuses)
    gates = await _fetch_list("infrastructure", "/api/v1/gates", statuses)
    stands = await _fetch_list("infrastructure", "/api/v1/stands", statuses)
    shifts = await _fetch_list("personnel", "/api/v1/shifts", statuses)
    assignments = await _fetch_list("personnel", "/api/v1/assignments", statuses)
    resources = await _fetch_list("resource", "/api/v1/resources", statuses)
    reservations = await _fetch_list("resource", "/api/v1/reservations", statuses)

    flight_status_counts = dict(Counter(str(f.get("status", "UNKNOWN")) for f in flights))
    task_status_counts = dict(Counter(str(t.get("status", "UNKNOWN")) for t in tasks))
    task_priority_counts = dict(
        Counter(
            str(
                t.get("priorytet_etykieta")
                or PRIORITY_LABELS.get(int(t["priorytet"]), str(t["priorytet"]))
                if t.get("priorytet") is not None
                else "UNKNOWN"
            )
            for t in tasks
        )
    )

    active_flights = sum(
        1 for f in flights if f.get("status") in {"ODPRAWA", "BOARDING", "OPOZNIONY", "W_LOCIE"}
    )
    delayed_flights = sum(
        1 for f in flights if int(f.get("minuty_opoznienia") or 0) > 15 or f.get("status") == "OPOZNIONY"
    )
    non_cancelled = [f for f in flights if f.get("status") != "ODWOLANY"]
    on_time = sum(1 for f in non_cancelled if int(f.get("minuty_opoznienia") or 0) <= 15)
    otp = round((on_time / len(non_cancelled)) * 100.0, 1) if non_cancelled else 100.0

    audit_total = audit_store.count()
    warn_err_total = audit_store.count_warnings_and_errors()

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return DashboardSummary(
        wygenerowano_at=datetime.now(timezone.utc),
        czas_agregacji_ms=elapsed_ms,
        loty_lacznie=len(flights),
        loty_aktywne=active_flights,
        loty_opoznione=delayed_flights,
        punktualnosc_otp_proc=otp,
        loty_wg_statusu=flight_status_counts,
        zadania_lacznie=len(tasks),
        zadania_wg_statusu=task_status_counts,
        zadania_wg_priorytetu=task_priority_counts,
        przydzialy_aktywne=sum(1 for a in allocations if a.get("status") in {"AKTYWNY", "PLANOWANY", "ZAPLANOWANY"}),
        pasy_aktywne=sum(1 for r in runways if r.get("status") == "AKTYWNY"),
        pasy_lacznie=len(runways),
        bramki_dostepne=sum(1 for g in gates if g.get("status") == "AKTYWNA"),
        bramki_lacznie=len(gates),
        stanowiska_wolne=sum(1 for s in stands if s.get("status") == "WOLNE"),
        stanowiska_lacznie=len(stands),
        zmiany_aktywne=sum(1 for s in shifts if s.get("status") == "AKTYWNA"),
        przypisania_lacznie=len(assignments),
        zasoby_dostepne=sum(1 for r in resources if r.get("status") == "DOSTEPNY"),
        zasoby_lacznie=len(resources),
        rezerwacje_aktywne=sum(1 for r in reservations if r.get("status") in {"POTWIERDZONA", "OCZEKUJACA"}),
        zdarzenia_audytowe_lacznie=audit_total,
        ostrzezenia_i_bledy=warn_err_total,
        statystyki_linii=compute_airline_operations(flights),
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
        [
            "ID",
            "Numer lotu",
            "Linia",
            "Samolot",
            "Kierunek",
            "Planowany wylot",
            "Rzeczywisty wylot",
            "Planowany przylot",
            "Rzeczywisty przylot",
            "Status",
            "Kod opoznienia",
            "Opoznienie (min)",
        ]
    )
    for f in flights:
        writer.writerow(
            [
                f.get("id_lotu"),
                f.get("numer_lotu"),
                f.get("linia_nazwa"),
                f.get("samolot_reg"),
                f.get("kierunek_operacji"),
                f.get("planowany_wylot"),
                f.get("rzeczywisty_wylot"),
                f.get("planowany_przylot"),
                f.get("rzeczywisty_przylot"),
                f.get("status"),
                f.get("kod_opoznienia"),
                f.get("minuty_opoznienia"),
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="airportflow_raport_lotow.csv"'},
    )
