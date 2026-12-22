from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from airportflow_common.audit_publisher import AuditPublisher
from airportflow_common.conflicts import validate_time_range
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

from .models import ZadanieOperacyjne
from .schemas import TaskCreate, TaskOut, TaskStatusUpdate, TaskUpdate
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
def list_tasks(
    request: Request,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priorytet: Optional[str] = Query(default=None),
    id_lotu: Optional[int] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[TaskOut]:
    _auth_or_internal(request)
    q = db.query(ZadanieOperacyjne)
    if status_filter:
        q = q.filter(ZadanieOperacyjne.status == status_filter.upper())
    if priorytet:
        q = q.filter(ZadanieOperacyjne.priorytet == priorytet.upper())
    if id_lotu is not None:
        q = q.filter(ZadanieOperacyjne.id_lotu == id_lotu)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter((ZadanieOperacyjne.tytul.ilike(term)) | (ZadanieOperacyjne.typ.ilike(term)))
    return q.order_by(ZadanieOperacyjne.planowane_rozpoczecie.asc()).all()


@app.get("/api/v1/tasks/{task_id}", response_model=TaskOut, tags=["Tasks"])
def get_task(task_id: int, request: Request, db: Session = Depends(get_db)) -> TaskOut:
    _auth_or_internal(request)
    task = db.query(ZadanieOperacyjne).filter(ZadanieOperacyjne.id_zadania == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail=f"Zadanie ID={task_id} nie istnieje.")
    return task


@app.post("/api/v1/tasks", response_model=TaskOut, status_code=201, tags=["Tasks"])
async def create_task(
    payload: TaskCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR"})
    try:
        validate_time_range(payload.planowane_rozpoczecie, payload.planowane_zakonczenie, "Zadanie operacyjne")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.id_lotu is not None:
        try:
            resp = await http_client.request(
                "GET",
                settings.service_urls["flight"],
                f"/api/v1/flights/{payload.id_lotu}",
                headers={"X-Internal-Token": get_internal_service_token()},
                allow_404=True,
            )
            if resp.status_code == 404:
                raise HTTPException(status_code=404, detail=f"Lot ID={payload.id_lotu} nie istnieje.")
        except HTTPException:
            raise
        except Exception as exc:
            logger.warning("Pominieto walidacje lotu (service unavailable)", extra={"extra_data": {"error": str(exc)}})

    task = ZadanieOperacyjne(**payload.model_dump(), utworzyl_id=int(actor["sub"]))
    db.add(task)
    db.commit()
    db.refresh(task)
    await audit.publish(
        event_type="TaskCreated",
        entity_type="ZadanieOperacyjne",
        entity_id=task.id_zadania,
        actor=actor,
        summary=f"Utworzono zadanie '{task.tytul}' ({task.priorytet})",
        details={"id_lotu": task.id_lotu, "priorytet": task.priorytet},
    )
    return task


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

    new_start = payload.planowane_rozpoczecie or task.planowane_rozpoczecie
    new_end = payload.planowane_zakonczenie or task.planowane_zakonczenie
    try:
        validate_time_range(new_start, new_end, "Zadanie operacyjne")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    old_status = task.status
    for k, v in payload.model_dump(exclude_unset=True).items():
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
    return task


@app.post("/api/v1/tasks/{task_id}/status", response_model=TaskOut, tags=["Tasks"])
async def update_task_status(
    task_id: int,
    payload: TaskStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskOut:
    # Dostepne rowniez dla pracownika (FR-13)
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR", "WORKER"})
    task = db.query(ZadanieOperacyjne).filter(ZadanieOperacyjne.id_zadania == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Zadanie nie istnieje.")

    old_status = task.status
    task.status = payload.status
    if payload.rzeczywiste_rozpoczecie is not None:
        task.rzeczywiste_rozpoczecie = payload.rzeczywiste_rozpoczecie
    elif payload.status == "W_TRAKCIE" and task.rzeczywiste_rozpoczecie is None:
        task.rzeczywiste_rozpoczecie = datetime.utcnow()
    if payload.rzeczywiste_zakonczenie is not None:
        task.rzeczywiste_zakonczenie = payload.rzeczywiste_zakonczenie
    elif payload.status == "ZAKONCZONE" and task.rzeczywiste_zakonczenie is None:
        task.rzeczywiste_zakonczenie = datetime.utcnow()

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
    return task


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
