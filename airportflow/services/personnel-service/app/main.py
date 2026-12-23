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
from airportflow_common.conflicts import find_first_overlap, validate_time_range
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

from .models import PrzydzialZadanPersonel, Zmiana
from .schemas import AssignmentCreate, AssignmentOut, ShiftCreate, ShiftOut
from .seed import seed_personnel

settings = get_settings("personnel-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("personnel"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
audit = AuditPublisher(settings, logger)
http_client = ResilientServiceClient(timeout=settings.http_timeout_seconds, retries=settings.http_retries)


def _auth_or_internal(request: Request) -> Optional[Dict[str, Any]]:
    if request.headers.get("X-Internal-Token") == get_internal_service_token():
        return None
    return get_current_user(request)


def _strict_validation() -> bool:
    return bool(getattr(settings, "strict_cross_service_validation", True))


async def _validate_resource_exists(service_key: str, path: str, not_found_msg: str, label: str) -> None:
    headers = {"X-Internal-Token": get_internal_service_token()}
    try:
        resp = await http_client.request(
            "GET",
            settings.service_urls[service_key],
            path,
            headers=headers,
            allow_404=True,
        )
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail=not_found_msg)
        if resp.status_code >= 500:
            raise RuntimeError(f"{service_key}-service HTTP {resp.status_code}")
    except HTTPException:
        raise
    except Exception as exc:
        if _strict_validation():
            raise HTTPException(
                status_code=503,
                detail=f"Nie mozna zweryfikowac {label} — usluga {service_key}-service jest niedostepna.",
            ) from exc
        logger.warning(
            f"Nie zweryfikowano {label} ({service_key}-service unavailable)",
            extra={"extra_data": {"error": str(exc)}},
        )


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


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_personnel(db)
    logger.info("Usluga personnel-service uruchomiona")
    yield


app = FastAPI(
    title="AirportFlow Personnel Service",
    description="Mikroserwis zmian roboczych i przypisan personelu do zadan N:M (M07).",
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


@app.get("/api/v1/shifts", response_model=List[ShiftOut], tags=["Shifts"])
def list_shifts(
    request: Request,
    user_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[ShiftOut]:
    actor = _auth_or_internal(request)
    q = db.query(Zmiana)
    if actor and str(actor.get("role", "")).upper() == "WORKER":
        q = q.filter(Zmiana.id_uzytkownika == int(actor["sub"]))
    elif user_id is not None:
        q = q.filter(Zmiana.id_uzytkownika == user_id)
    return q.order_by(Zmiana.czas_rozpoczecia.asc()).all()


@app.post("/api/v1/shifts", response_model=ShiftOut, status_code=201, tags=["Shifts"])
async def create_shift(
    payload: ShiftCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ShiftOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})
    try:
        validate_time_range(payload.czas_rozpoczecia, payload.czas_zakonczenia, "Zmiana robocza")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await _validate_resource_exists(
        "identity",
        f"/api/v1/users/{payload.id_uzytkownika}",
        f"Uzytkownik ID={payload.id_uzytkownika} nie istnieje.",
        "uzytkownika",
    )
    await _validate_airport_exists(payload.id_lotniska)

    existing = [
        (s.id_zmiany, s.czas_rozpoczecia, s.czas_zakonczenia, f"Zmiana #{s.id_zmiany}")
        for s in db.query(Zmiana)
        .filter(Zmiana.id_uzytkownika == payload.id_uzytkownika, Zmiana.status.in_(["ZAPLANOWANA", "AKTYWNA"]))
        .all()
    ]
    conflict = find_first_overlap(payload.czas_rozpoczecia, payload.czas_zakonczenia, existing)
    if conflict:
        c_id, c_s, c_e, c_label = conflict
        raise HTTPException(
            status_code=409,
            detail=f"Konflikt zmian: uzytkownik ma juz zmiane #{c_id} ({c_label}) od {c_s} do {c_e}.",
        )

    shift = Zmiana(**payload.model_dump())
    db.add(shift)
    db.commit()
    db.refresh(shift)
    await audit.publish(
        event_type="ShiftCreated",
        entity_type="Zmiana",
        entity_id=shift.id_zmiany,
        actor=actor,
        summary=f"Dodano zmiane #{shift.id_zmiany} dla uzytkownika ID={shift.id_uzytkownika}",
    )
    return shift


@app.get("/api/v1/assignments", response_model=List[AssignmentOut], tags=["Assignments"])
def list_assignments(
    request: Request,
    id_zadania: Optional[int] = Query(default=None),
    id_uzytkownika: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[AssignmentOut]:
    actor = _auth_or_internal(request)
    q = db.query(PrzydzialZadanPersonel)
    if actor and str(actor.get("role", "")).upper() == "WORKER":
        q = q.filter(PrzydzialZadanPersonel.id_uzytkownika == int(actor["sub"]))
    else:
        if id_zadania is not None:
            q = q.filter(PrzydzialZadanPersonel.id_zadania == id_zadania)
        if id_uzytkownika is not None:
            q = q.filter(PrzydzialZadanPersonel.id_uzytkownika == id_uzytkownika)
    return q.order_by(PrzydzialZadanPersonel.czas_przydzialu.desc()).all()


@app.post("/api/v1/assignments", response_model=AssignmentOut, status_code=201, tags=["Assignments"])
async def assign_personnel(
    payload: AssignmentCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssignmentOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})

    await _validate_resource_exists(
        "task",
        f"/api/v1/tasks/{payload.id_zadania}",
        f"Zadanie ID={payload.id_zadania} nie istnieje.",
        "zadania",
    )
    await _validate_resource_exists(
        "identity",
        f"/api/v1/users/{payload.id_uzytkownika}",
        f"Uzytkownik ID={payload.id_uzytkownika} nie istnieje.",
        "uzytkownika",
    )

    existing = (
        db.query(PrzydzialZadanPersonel)
        .filter(
            PrzydzialZadanPersonel.id_zadania == payload.id_zadania,
            PrzydzialZadanPersonel.id_uzytkownika == payload.id_uzytkownika,
        )
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Ten pracownik jest juz przypisany do wskazanego zadania.")

    obj = PrzydzialZadanPersonel(
        id_zadania=payload.id_zadania,
        id_uzytkownika=payload.id_uzytkownika,
        rola_w_zadaniu=payload.rola_w_zadaniu,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)

    await audit.publish(
        event_type="TaskAssigned",
        entity_type="PrzydzialZadanPersonel",
        entity_id=f"{obj.id_zadania}:{obj.id_uzytkownika}",
        actor=actor,
        summary=f"Przypisano uzytkownika ID={obj.id_uzytkownika} do zadania #{obj.id_zadania} ({obj.rola_w_zadaniu})",
    )
    return obj


@app.delete("/api/v1/assignments/{task_id}/{user_id}", tags=["Assignments"])
async def unassign_personnel(
    task_id: int,
    user_id: int,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER"})
    obj = (
        db.query(PrzydzialZadanPersonel)
        .filter(
            PrzydzialZadanPersonel.id_zadania == task_id,
            PrzydzialZadanPersonel.id_uzytkownika == user_id,
        )
        .first()
    )
    if not obj:
        raise HTTPException(status_code=404, detail="Przypisanie nie istnieje.")
    db.delete(obj)
    db.commit()
    return {"message": "Usunieto przypisanie."}
