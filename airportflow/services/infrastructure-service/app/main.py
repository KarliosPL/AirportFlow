from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from airportflow_common.audit_publisher import AuditPublisher
from airportflow_common.config import get_settings
from airportflow_common.database import (
    Base,
    create_service_engine,
    create_session_factory,
    db_session_dependency,
)
from airportflow_common.logging_utils import configure_logging
from airportflow_common.schemas import HealthResponse
from airportflow_common.security import (
    get_internal_service_token,
    make_auth_dependency,
    require_roles,
)

from .models import Bramka, Lotnisko, PasStartowy, StanowiskoPostojowe
from .schemas import (
    AirportOut,
    GateCreate,
    GateOut,
    InfraStatusUpdate,
    RunwayCreate,
    RunwayOut,
    StandCreate,
    StandOut,
)
from .seed import seed_infrastructure

settings = get_settings("infrastructure-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("infrastructure"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
audit = AuditPublisher(settings, logger)


def _auth_or_internal(request: Request) -> None:
    if request.headers.get("X-Internal-Token") == get_internal_service_token():
        return
    get_current_user(request)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_infrastructure(db)
    logger.info("Usluga infrastructure-service uruchomiona")
    yield


app = FastAPI(
    title="AirportFlow Airport Infrastructure Service",
    description="Mikroserwis lotnisk, pasow startowych, stanowisk postojowych i bramek (M04).",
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


@app.get("/api/v1/airports", response_model=List[AirportOut], tags=["Airports"])
def list_airports(request: Request, db: Session = Depends(get_db)) -> List[AirportOut]:
    _auth_or_internal(request)
    return db.query(Lotnisko).order_by(Lotnisko.id_lotniska.asc()).all()


@app.get("/api/v1/runways", response_model=List[RunwayOut], tags=["Runways"])
def list_runways(
    request: Request,
    airport_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[RunwayOut]:
    _auth_or_internal(request)
    q = db.query(PasStartowy)
    if airport_id is not None:
        q = q.filter(PasStartowy.id_lotniska == airport_id)
    return q.order_by(PasStartowy.oznaczenie.asc()).all()


@app.post("/api/v1/runways", response_model=RunwayOut, status_code=201, tags=["Runways"])
async def create_runway(
    payload: RunwayCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RunwayOut:
    require_roles(actor, {"ADMIN", "MANAGER"})
    r = PasStartowy(**payload.model_dump())
    db.add(r)
    db.commit()
    db.refresh(r)
    await audit.publish(
        event_type="RunwayCreated",
        entity_type="PasStartowy",
        entity_id=r.id_pasa,
        actor=actor,
        summary=f"Dodano pas startowy {r.oznaczenie}",
    )
    return r


@app.patch("/api/v1/runways/{runway_id}/status", response_model=RunwayOut, tags=["Runways"])
async def update_runway_status(
    runway_id: int,
    payload: InfraStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RunwayOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    r = db.query(PasStartowy).filter(PasStartowy.id_pasa == runway_id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Pas startowy nie istnieje.")
    r.status = payload.status.upper()
    db.commit()
    db.refresh(r)
    await audit.publish(
        event_type="InfraStatusChanged",
        entity_type="PasStartowy",
        entity_id=r.id_pasa,
        actor=actor,
        summary=f"Pas {r.oznaczenie} -> {r.status}",
    )
    return r


@app.get("/api/v1/stands", response_model=List[StandOut], tags=["Stands"])
def list_stands(
    request: Request,
    airport_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[StandOut]:
    _auth_or_internal(request)
    q = db.query(StanowiskoPostojowe)
    if airport_id is not None:
        q = q.filter(StanowiskoPostojowe.id_lotniska == airport_id)
    return q.order_by(StanowiskoPostojowe.numer.asc()).all()


@app.post("/api/v1/stands", response_model=StandOut, status_code=201, tags=["Stands"])
async def create_stand(
    payload: StandCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StandOut:
    require_roles(actor, {"ADMIN", "MANAGER"})
    s = StanowiskoPostojowe(**payload.model_dump())
    db.add(s)
    db.commit()
    db.refresh(s)
    return s


@app.patch("/api/v1/stands/{stand_id}/status", response_model=StandOut, tags=["Stands"])
async def update_stand_status(
    stand_id: int,
    payload: InfraStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StandOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    s = db.query(StanowiskoPostojowe).filter(StanowiskoPostojowe.id_stanowiska == stand_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Stanowisko postojowe nie istnieje.")
    s.status = payload.status.upper()
    db.commit()
    db.refresh(s)
    await audit.publish(
        event_type="InfraStatusChanged",
        entity_type="StanowiskoPostojowe",
        entity_id=s.id_stanowiska,
        actor=actor,
        summary=f"Stanowisko {s.numer} -> {s.status}",
    )
    return s


@app.get("/api/v1/gates", response_model=List[GateOut], tags=["Gates"])
def list_gates(
    request: Request,
    airport_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[GateOut]:
    _auth_or_internal(request)
    q = db.query(Bramka)
    if airport_id is not None:
        q = q.filter(Bramka.id_lotniska == airport_id)
    return q.order_by(Bramka.terminal.asc(), Bramka.numer.asc()).all()


@app.post("/api/v1/gates", response_model=GateOut, status_code=201, tags=["Gates"])
async def create_gate(
    payload: GateCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GateOut:
    require_roles(actor, {"ADMIN", "MANAGER"})
    g = Bramka(**payload.model_dump())
    db.add(g)
    db.commit()
    db.refresh(g)
    return g


@app.patch("/api/v1/gates/{gate_id}/status", response_model=GateOut, tags=["Gates"])
async def update_gate_status(
    gate_id: int,
    payload: InfraStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GateOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    g = db.query(Bramka).filter(Bramka.id_bramki == gate_id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Bramka nie istnieje.")
    g.status = payload.status.upper()
    db.commit()
    db.refresh(g)
    await audit.publish(
        event_type="InfraStatusChanged",
        entity_type="Bramka",
        entity_id=g.id_bramki,
        actor=actor,
        summary=f"Bramka {g.numer} -> {g.status}",
    )
    return g
