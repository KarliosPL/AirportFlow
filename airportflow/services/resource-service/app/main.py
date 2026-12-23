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
from airportflow_common.http_client import ResilientServiceClient
from airportflow_common.logging_utils import configure_logging
from airportflow_common.schemas import HealthResponse
from airportflow_common.security import (
    get_internal_service_token,
    make_auth_dependency,
    require_roles,
)

from .models import RezerwacjaZasobu, ZasobNaziemny
from .schemas import (
    ReservationCreate,
    ReservationOut,
    ResourceCreate,
    ResourceOut,
    ResourceStatusUpdate,
)
from .seed import seed_resources
from .validator import ResourceConflictError, validate_reservation

settings = get_settings("resource-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("resource"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
audit = AuditPublisher(settings, logger)
http_client = ResilientServiceClient(timeout=settings.http_timeout_seconds, retries=settings.http_retries)


def _auth_or_internal(request: Request) -> None:
    if request.headers.get("X-Internal-Token") == get_internal_service_token():
        return
    get_current_user(request)


def _strict_validation() -> bool:
    return bool(getattr(settings, "strict_cross_service_validation", True))


async def _validate_airport_exists(airport_id: int) -> None:
    headers = {"X-Internal-Token": get_internal_service_token()}
    try:
        resp = await http_client.request(
            "GET",
            settings.service_urls["infrastructure"],
            "/api/v1/airports",
            headers=headers,
        )
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Lotnisko ID={airport_id} nie istnieje.")
        if resp.status_code != 200:
            raise RuntimeError(f"infrastructure-service HTTP {resp.status_code}")
        airports = resp.json()
        if not any(int(a.get("id_lotniska")) == airport_id for a in airports):
            raise HTTPException(status_code=404, detail=f"Lotnisko ID={airport_id} nie istnieje.")
    except HTTPException:
        raise
    except Exception as exc:
        if _strict_validation():
            raise HTTPException(
                status_code=503,
                detail=f"Nie mozna zweryfikowac lotniska ID={airport_id} — usluga infrastructure-service jest niedostepna.",
            ) from exc
        logger.warning(
            "Nie zweryfikowano lotniska (infrastructure-service unavailable)",
            extra={"extra_data": {"airport_id": airport_id, "error": str(exc)}},
        )


async def _validate_task_exists(task_id: int) -> None:
    headers = {"X-Internal-Token": get_internal_service_token()}
    try:
        resp = await http_client.request(
            "GET",
            settings.service_urls["task"],
            f"/api/v1/tasks/{task_id}",
            headers=headers,
            allow_404=True,
        )
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Zadanie ID={task_id} nie istnieje.")
        if resp.status_code >= 500:
            raise RuntimeError(f"task-service HTTP {resp.status_code}")
    except HTTPException:
        raise
    except Exception as exc:
        if _strict_validation():
            raise HTTPException(
                status_code=503,
                detail=f"Nie mozna zweryfikowac zadania ID={task_id} — usluga task-service jest niedostepna.",
            ) from exc
        logger.warning(
            "Nie zweryfikowano zadania (task-service unavailable)",
            extra={"extra_data": {"task_id": task_id, "error": str(exc)}},
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_resources(db)
    logger.info("Usluga resource-service uruchomiona")
    yield


app = FastAPI(
    title="AirportFlow Ground Resources Service",
    description="Mikroserwis sprzetu naziemnego (GSE) i rezerwacji z kontrola konfliktow (M08).",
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


@app.get("/api/v1/resources", response_model=List[ResourceOut], tags=["Resources"])
def list_resources(
    request: Request,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    typ_zasobu: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[ResourceOut]:
    _auth_or_internal(request)
    q = db.query(ZasobNaziemny)
    if status_filter:
        q = q.filter(ZasobNaziemny.status == status_filter.upper())
    if typ_zasobu:
        q = q.filter(ZasobNaziemny.typ_zasobu == typ_zasobu.upper())
    return q.order_by(ZasobNaziemny.nr_inwentarzowy.asc()).all()


@app.post("/api/v1/resources", response_model=ResourceOut, status_code=201, tags=["Resources"])
async def create_resource(
    payload: ResourceCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})
    await _validate_airport_exists(payload.id_lotniska)

    inv = payload.nr_inwentarzowy.strip().upper()
    if db.query(ZasobNaziemny).filter(ZasobNaziemny.nr_inwentarzowy == inv).first():
        raise HTTPException(status_code=409, detail=f"Zasob {inv} juz istnieje.")
    obj = ZasobNaziemny(**{**payload.model_dump(), "nr_inwentarzowy": inv})
    db.add(obj)
    db.commit()
    db.refresh(obj)
    await audit.publish(
        event_type="ResourceCreated",
        entity_type="ZasobNaziemny",
        entity_id=obj.id_zasobu,
        actor=actor,
        summary=f"Dodano zasob naziemny {obj.typ_zasobu} ({obj.nr_inwentarzowy})",
    )
    return obj


@app.patch("/api/v1/resources/{resource_id}/status", response_model=ResourceOut, tags=["Resources"])
async def update_resource_status(
    resource_id: int,
    payload: ResourceStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResourceOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})
    obj = db.query(ZasobNaziemny).filter(ZasobNaziemny.id_zasobu == resource_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Zasob nie istnieje.")
    old_status = obj.status
    obj.status = payload.status
    if payload.ostatni_przeglad is not None:
        obj.ostatni_przeglad = payload.ostatni_przeglad
    db.commit()
    db.refresh(obj)
    await audit.publish(
        event_type="ResourceStatusChanged",
        entity_type="ZasobNaziemny",
        entity_id=obj.id_zasobu,
        actor=actor,
        summary=f"Zasob {obj.nr_inwentarzowy}: {old_status} -> {obj.status}",
    )
    return obj


@app.get("/api/v1/reservations", response_model=List[ReservationOut], tags=["Reservations"])
def list_reservations(
    request: Request,
    id_zasobu: Optional[int] = Query(default=None),
    id_zadania: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[ReservationOut]:
    _auth_or_internal(request)
    q = db.query(RezerwacjaZasobu)
    if id_zasobu is not None:
        q = q.filter(RezerwacjaZasobu.id_zasobu == id_zasobu)
    if id_zadania is not None:
        q = q.filter(RezerwacjaZasobu.id_zadania == id_zadania)
    return q.order_by(RezerwacjaZasobu.czas_od.asc()).all()


@app.post("/api/v1/reservations", response_model=ReservationOut, status_code=201, tags=["Reservations"])
async def create_reservation(
    payload: ReservationCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReservationOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})
    zasob = db.query(ZasobNaziemny).filter(ZasobNaziemny.id_zasobu == payload.id_zasobu).first()
    if not zasob:
        raise HTTPException(status_code=404, detail=f"Zasob ID={payload.id_zasobu} nie istnieje.")

    await _validate_task_exists(payload.id_zadania)

    try:
        validate_reservation(
            db,
            zasob=zasob,
            czas_od=payload.czas_od,
            czas_do=payload.czas_do,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ResourceConflictError as exc:
        await audit.publish(
            event_type="ResourceConflictDetected",
            entity_type="RezerwacjaZasobu",
            entity_id=None,
            actor=actor,
            severity="WARNING",
            summary=str(exc),
        )
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    rez = RezerwacjaZasobu(**payload.model_dump())
    db.add(rez)
    db.commit()
    db.refresh(rez)
    await audit.publish(
        event_type="ResourceReserved",
        entity_type="RezerwacjaZasobu",
        entity_id=rez.id_rezerwacji,
        actor=actor,
        summary=f"Zarezerwowano {zasob.nr_inwentarzowy} dla zadania #{rez.id_zadania}",
        details={"id_zasobu": zasob.id_zasobu, "id_zadania": rez.id_zadania},
    )
    return rez


@app.delete("/api/v1/reservations/{reservation_id}", tags=["Reservations"])
async def cancel_reservation(
    reservation_id: int,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})
    rez = db.query(RezerwacjaZasobu).filter(RezerwacjaZasobu.id_rezerwacji == reservation_id).first()
    if not rez:
        raise HTTPException(status_code=404, detail="Rezerwacja nie istnieje.")
    rez.status = "ANULOWANA"
    db.commit()
    return {"message": f"Anulowano rezerwacje #{reservation_id}."}
