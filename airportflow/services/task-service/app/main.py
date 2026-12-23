from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from airportflow_common.audit_publisher import AuditPublisher
from airportflow_common.config import get_settings
from airportflow_common.conflicts import validate_time_range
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

from .models import ZadanieOperacyjne
from .schemas import PRIORITY_LABELS, TaskCreate, TaskOut, TaskStatusUpdate, TaskUpdate
from .seed import seed_tasks

settings = get_settings("task-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("task"))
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


def _task_to_out(task: ZadanieOperacyjne) -> TaskOut:
    priorytet = int(task.priorytet)
    return TaskOut(
        id_zadania=task.id_zadania,
        id_lotu=task.id_lotu,
        id_lotniska=task.id_lotniska,
        typ_zadania=task.typ_zadania,
        priorytet=priorytet,
        priorytet_etykieta=PRIORITY_LABELS.get(priorytet, str(priorytet)),
        planowany_start=task.planowany_start,
        planowany_koniec=task.planowany_koniec,
        rzeczywisty_start=task.rzeczywisty_start,
        rzeczywisty_koniec=task.rzeczywisty_koniec,
        status=task.status,
    )


async def _get_worker_assigned_task_ids(user_id: int) -> Set[int]:
    try:
        resp = await http_client.request(
            "GET",
            settings.service_urls["personnel"],
            "/api/v1/assignments",
            params={"id_uzytkownika": user_id},
            headers={"X-Internal-Token": get_internal_service_token()},
        )
        if resp.status_code != 200:
            raise HTTPException(
                status_code=503,
                detail="Nie mozna zweryfikowac przypisanych zadan w usludze personnel-service.",
            )
        return {int(a["id_zadania"]) for a in resp.json()}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(
            "Blad polaczenia z personnel-service podczas weryfikacji FR-13",
            extra={"extra_data": {"user_id": user_id, "error": str(exc)}},
        )
        raise HTTPException(
            status_code=503,
            detail="Usluga personnel-service jest niedostepna — brak mozliwosci weryfikacji uprawnien (FR-13).",
        ) from exc


async def _validate_flight_exists(flight_id: int) -> None:
    try:
        resp = await http_client.request(
            "GET",
            settings.service_urls["flight"],
            f"/api/v1/flights/{flight_id}",
            headers={"X-Internal-Token": get_internal_service_token()},
            allow_404=True,
        )
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Lot ID={flight_id} nie istnieje.")
        if resp.status_code >= 500:
            raise RuntimeError(f"flight-service HTTP {resp.status_code}")
    except HTTPException:
        raise
    except Exception as exc:
        if _strict_validation():
            raise HTTPException(
                status_code=503,
                detail=f"Nie mozna zweryfikowac lotu ID={flight_id} — usluga flight-service jest niedostepna.",
            ) from exc
        logger.warning(
            "Pominieto walidacje lotu (service unavailable)",
            extra={"extra_data": {"flight_id": flight_id, "error": str(exc)}},
        )


async def _validate_airport_exists(airport_id: int) -> None:
    try:
        resp = await http_client.request(
            "GET",
            settings.service_urls["infrastructure"],
            "/api/v1/airports",
            headers={"X-Internal-Token": get_internal_service_token()},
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
            "Pominieto walidacje lotniska (service unavailable)",
            extra={"extra_data": {"airport_id": airport_id, "error": str(exc)}},
        )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_tasks(db)
    logger.info("Usluga task-service uruchomiona")
    yield


app = FastAPI(
    title="AirportFlow Task Management Service",
    description="Mikroserwis zadan operacyjnych, priorytetow oraz sledzenia postepu (M06).",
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


@app.get("/api/v1/tasks", response_model=List[TaskOut], tags=["Tasks"])
async def list_tasks(
    request: Request,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priorytet: Optional[int] = Query(default=None, ge=1, le=4),
    id_lotu: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[TaskOut]:
    actor = _auth_or_internal(request)
    q = db.query(ZadanieOperacyjne)

    if actor and str(actor.get("role", "")).upper() == "WORKER":
        assigned_ids = await _get_worker_assigned_task_ids(int(actor["sub"]))
        if not assigned_ids:
            return []
        q = q.filter(ZadanieOperacyjne.id_zadania.in_(assigned_ids))

    if status_filter:
        q = q.filter(ZadanieOperacyjne.status == status_filter.upper())
    if priorytet is not None:
        q = q.filter(ZadanieOperacyjne.priorytet == priorytet)
    if id_lotu is not None:
        q = q.filter(ZadanieOperacyjne.id_lotu == id_lotu)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(ZadanieOperacyjne.typ_zadania.ilike(term))
    tasks = q.order_by(ZadanieOperacyjne.planowany_start.asc()).all()
    return [_task_to_out(t) for t in tasks]


@app.get("/api/v1/tasks/{task_id}", response_model=TaskOut, tags=["Tasks"])
async def get_task(task_id: int, request: Request, db: Session = Depends(get_db)) -> TaskOut:
    actor = _auth_or_internal(request)
    if actor and str(actor.get("role", "")).upper() == "WORKER":
        assigned_ids = await _get_worker_assigned_task_ids(int(actor["sub"]))
        if task_id not in assigned_ids:
            raise HTTPException(
                status_code=403,
                detail=f"Brak dostepu do nieprzypisanego zadania ID={task_id} (FR-13).",
            )
    task = db.query(ZadanieOperacyjne).filter(ZadanieOperacyjne.id_zadania == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"Zadanie ID={task_id} nie istnieje.")
    return _task_to_out(task)


@app.post("/api/v1/tasks", response_model=TaskOut, status_code=201, tags=["Tasks"])
async def create_task(
    payload: TaskCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR"})
    try:
        validate_time_range(payload.planowany_start, payload.planowany_koniec, "Zadanie operacyjne")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await _validate_airport_exists(payload.id_lotniska)
    if payload.id_lotu is not None:
        await _validate_flight_exists(payload.id_lotu)

    task = ZadanieOperacyjne(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    out = _task_to_out(task)
    await audit.publish(
        event_type="TaskCreated",
        entity_type="ZadanieOperacyjne",
        entity_id=task.id_zadania,
        actor=actor,
        summary=f"Utworzono zadanie '{task.typ_zadania}' ({out.priorytet_etykieta})",
        details={"id_lotu": task.id_lotu, "priorytet": task.priorytet},
    )
    return out


@app.patch("/api/v1/tasks/{task_id}", response_model=TaskOut, tags=["Tasks"])
async def update_task(
    task_id: int,
    payload: TaskUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR"})
    task = db.query(ZadanieOperacyjne).filter(ZadanieOperacyjne.id_zadania == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Zadanie nie istnieje.")

    data = payload.model_dump(exclude_unset=True)
    new_start = data.get("planowany_start", task.planowany_start)
    new_end = data.get("planowany_koniec", task.planowany_koniec)
    try:
        validate_time_range(new_start, new_end, "Zadanie operacyjne")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if "id_lotniska" in data and data["id_lotniska"] is not None:
        await _validate_airport_exists(data["id_lotniska"])
    if "id_lotu" in data and data["id_lotu"] is not None:
        await _validate_flight_exists(data["id_lotu"])

    old_status = task.status
    for k, v in data.items():
        setattr(task, k, v)
    db.commit()
    db.refresh(task)
    await audit.publish(
        event_type="TaskStatusChanged" if task.status != old_status else "TaskUpdated",
        entity_type="ZadanieOperacyjne",
        entity_id=task.id_zadania,
        actor=actor,
        summary=f"Zadanie #{task.id_zadania}: {old_status} -> {task.status}",
    )
    return _task_to_out(task)


@app.post("/api/v1/tasks/{task_id}/status", response_model=TaskOut, tags=["Tasks"])
async def update_task_status(
    task_id: int,
    payload: TaskStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    # Dostepne rowniez dla pracownika (FR-13) — tylko dla przypisanych zadan
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR", "WORKER"})
    if str(actor.get("role", "")).upper() == "WORKER":
        assigned_ids = await _get_worker_assigned_task_ids(int(actor["sub"]))
        if task_id not in assigned_ids:
            raise HTTPException(
                status_code=403,
                detail=f"Brak dostepu do zmiany statusu nieprzypisanego zadania ID={task_id} (FR-13).",
            )

    task = db.query(ZadanieOperacyjne).filter(ZadanieOperacyjne.id_zadania == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Zadanie nie istnieje.")

    old_status = task.status
    task.status = payload.status
    if payload.rzeczywisty_start is not None:
        task.rzeczywisty_start = payload.rzeczywisty_start
    elif payload.status == "W_TRAKCIE" and task.rzeczywisty_start is None:
        task.rzeczywisty_start = datetime.utcnow()
    if payload.rzeczywisty_koniec is not None:
        task.rzeczywisty_koniec = payload.rzeczywisty_koniec
    elif payload.status == "ZAKONCZONE" and task.rzeczywisty_koniec is None:
        task.rzeczywisty_koniec = datetime.utcnow()

    db.commit()
    db.refresh(task)
    await audit.publish(
        event_type="TaskStatusChanged",
        entity_type="ZadanieOperacyjne",
        entity_id=task.id_zadania,
        actor=actor,
        summary=f"Zmiana statusu zadania #{task.id_zadania}: {old_status} -> {payload.status}",
        details={"old_status": old_status, "new_status": payload.status},
    )
    return _task_to_out(task)


@app.delete("/api/v1/tasks/{task_id}", tags=["Tasks"])
async def delete_task(
    task_id: int,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    require_roles(actor, {"ADMIN", "MANAGER"})
    task = db.query(ZadanieOperacyjne).filter(ZadanieOperacyjne.id_zadania == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Zadanie nie istnieje.")
    db.delete(task)
    db.commit()
    await audit.publish(
        event_type="TaskDeleted",
        entity_type="ZadanieOperacyjne",
        entity_id=task_id,
        actor=actor,
        severity="WARNING",
        summary=f"Usunieto zadanie #{task_id}",
    )
    return {"message": f"Usunieto zadanie #{task_id}."}
