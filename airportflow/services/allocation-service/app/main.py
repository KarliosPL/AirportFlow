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
from airportflow_common.http_client import CircuitBreakerOpenError, ResilientServiceClient
from airportflow_common.logging_utils import configure_logging
from airportflow_common.schemas import HealthResponse
from airportflow_common.security import (
    get_internal_service_token,
    make_auth_dependency,
    require_roles,
)

from .clients import FlightClient, InfraClient
from .models import PrzydzialInfrastruktury
from .schemas import AllocationCreate, AllocationOut, AllocationUpdate
from .seed import seed_allocations
from .validator import (
    AllocationConflictError,
    validate_no_conflicts,
    validate_stand_icao_compatibility,
)

settings = get_settings("allocation-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("allocation"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
audit = AuditPublisher(settings, logger)
http_client = ResilientServiceClient(
    timeout=settings.http_timeout_seconds, retries=settings.http_retries
)
flight_client = FlightClient(settings, http_client)
infra_client = InfraClient(settings, http_client)


def _auth_or_internal(request: Request) -> None:
    if request.headers.get("X-Internal-Token") == get_internal_service_token():
        return
    get_current_user(request)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_allocations(db)
    logger.info("Usluga allocation-service uruchomiona")
    yield
    if hasattr(http_client, "aclose"):
        await http_client.aclose()


app = FastAPI(
    title="AirportFlow Allocation Service",
    description="Mikroserwis przydzialow infrastruktury z kontrola konfliktow i walidacja krzyzowa REST (M05).",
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


@app.get("/api/v1/allocations", response_model=List[AllocationOut], tags=["Allocations"])
def list_allocations(
    request: Request,
    id_lotu: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> List[AllocationOut]:
    _auth_or_internal(request)
    q = db.query(PrzydzialInfrastruktury)
    if id_lotu is not None:
        q = q.filter(PrzydzialInfrastruktury.id_lotu == id_lotu)
    if status_filter:
        q = q.filter(PrzydzialInfrastruktury.status == status_filter.upper())
    return q.order_by(PrzydzialInfrastruktury.czas_od.asc()).all()


@app.post("/api/v1/allocations", response_model=AllocationOut, status_code=201, tags=["Allocations"])
async def create_allocation(
    payload: AllocationCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AllocationOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})

    # 1. Walidacja krzyzowa istnienia lotu (sekcja 17.3 Raportu 1)
    flight: Optional[Dict[str, Any]] = None
    try:
        flight = await flight_client.get_flight(payload.id_lotu)
    except (CircuitBreakerOpenError, Exception) as exc:
        if settings.strict_cross_service_validation:
            logger.error("Blad komunikacji z flight-service", extra={"extra_data": {"error": str(exc)}})
            raise HTTPException(status_code=503, detail=f"Usluga flight-service niedostepna: {exc}") from exc
        logger.warning(
            "Pominieto walidacje lotu (flight-service niedostepna)",
            extra={"extra_data": {"error": str(exc), "id_lotu": payload.id_lotu}},
        )
    else:
        if not flight:
            raise HTTPException(status_code=404, detail=f"Lot ID={payload.id_lotu} nie istnieje w flight-service.")

    # 2. Walidacja zasobow i statusu konserwacji w infrastructure-service
    try:
        if payload.id_pasa is not None:
            runways = await infra_client.list_resource("runways")
            runway = next((r for r in runways if r["id_pasa"] == payload.id_pasa), None)
            if not runway:
                raise HTTPException(status_code=404, detail=f"Pas ID={payload.id_pasa} nie istnieje.")
            if runway["status"] in ("KONSERWACJA", "ZAMKNIETY", "WYLACZONY"):
                raise HTTPException(status_code=409, detail=f"Pas {runway['oznaczenie']} ma status {runway['status']}.")

        if payload.id_stanowiska is not None:
            stands = await infra_client.list_resource("stands")
            stand = next((s for s in stands if s["id_stanowiska"] == payload.id_stanowiska), None)
            if not stand:
                raise HTTPException(status_code=404, detail=f"Stanowisko ID={payload.id_stanowiska} nie istnieje.")
            if stand["status"] in ("KONSERWACJA", "WYLACZONE"):
                raise HTTPException(
                    status_code=409,
                    detail=f"Stanowisko {stand['numer_stanowiska']} ma status {stand['status']}.",
                )
            if flight is not None:
                validate_stand_icao_compatibility(flight, stand)

        if payload.id_bramki is not None:
            gates = await infra_client.list_resource("gates")
            gate = next((g for g in gates if g["id_bramki"] == payload.id_bramki), None)
            if not gate:
                raise HTTPException(status_code=404, detail=f"Bramka ID={payload.id_bramki} nie istnieje.")
            if gate["status"] in ("KONSERWACJA", "ZAMKNIETA", "WYLACZONA"):
                raise HTTPException(
                    status_code=409,
                    detail=f"Bramka {gate['numer_bramki']} ma status {gate['status']}.",
                )
    except AllocationConflictError as exc:
        await audit.publish(
            event_type="AllocationConflictDetected",
            entity_type="PrzydzialInfrastruktury",
            entity_id=None,
            actor=actor,
            severity="WARNING",
            summary=str(exc),
        )
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        if settings.strict_cross_service_validation:
            logger.error("Blad komunikacji z infrastructure-service", extra={"extra_data": {"error": str(exc)}})
            raise HTTPException(status_code=503, detail=f"Usluga infrastructure-service niedostepna: {exc}") from exc
        logger.warning(
            "Pominieto walidacje zasobow infrastruktury (infrastructure-service niedostepna)",
            extra={"extra_data": {"error": str(exc)}},
        )

    # 3. Walidacja konfliktow czasowych (FR-10, R-03)
    try:
        validate_no_conflicts(
            db,
            czas_od=payload.czas_od,
            czas_do=payload.czas_do,
            id_pasa=payload.id_pasa,
            id_stanowiska=payload.id_stanowiska,
            id_bramki=payload.id_bramki,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except AllocationConflictError as exc:
        await audit.publish(
            event_type="AllocationConflictDetected",
            entity_type="PrzydzialInfrastruktury",
            entity_id=None,
            actor=actor,
            severity="WARNING",
            summary=str(exc),
            details={"id_lotu": payload.id_lotu, "id_pasa": payload.id_pasa, "id_stanowiska": payload.id_stanowiska, "id_bramki": payload.id_bramki},
        )
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    alloc = PrzydzialInfrastruktury(**payload.model_dump())
    db.add(alloc)
    db.commit()
    db.refresh(alloc)

    flight_label = flight.get("numer_lotu", payload.id_lotu) if flight else payload.id_lotu
    await audit.publish(
        event_type="AllocationCreated",
        entity_type="PrzydzialInfrastruktury",
        entity_id=alloc.id_przydzialu,
        actor=actor,
        summary=f"Przydzielono infrastrukture do lotu {flight_label}",
        details={"id_przydzialu": alloc.id_przydzialu, "id_lotu": alloc.id_lotu},
    )
    return alloc


@app.patch("/api/v1/allocations/{allocation_id}", response_model=AllocationOut, tags=["Allocations"])
async def update_allocation(
    allocation_id: int,
    payload: AllocationUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AllocationOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    alloc = db.query(PrzydzialInfrastruktury).filter(PrzydzialInfrastruktury.id_przydzialu == allocation_id).first()
    if not alloc:
        raise HTTPException(status_code=404, detail="Przydzial nie istnieje.")

    new_status = payload.status or alloc.status
    new_start = payload.czas_od or alloc.czas_od
    new_end = payload.czas_do or alloc.czas_do
    new_runway = payload.id_pasa if payload.id_pasa is not None else alloc.id_pasa
    new_stand = payload.id_stanowiska if payload.id_stanowiska is not None else alloc.id_stanowiska
    new_gate = payload.id_bramki if payload.id_bramki is not None else alloc.id_bramki

    if new_status in ("AKTYWNY", "PLANOWANY", "ZAPLANOWANY"):
        try:
            validate_no_conflicts(
                db,
                czas_od=new_start,
                czas_do=new_end,
                id_pasa=new_runway,
                id_stanowiska=new_stand,
                id_bramki=new_gate,
                exclude_allocation_id=alloc.id_przydzialu,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except AllocationConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    if payload.typ_operacji is not None:
        alloc.typ_operacji = payload.typ_operacji
    alloc.czas_od = new_start
    alloc.czas_do = new_end
    alloc.id_pasa = new_runway
    alloc.id_stanowiska = new_stand
    alloc.id_bramki = new_gate
    alloc.status = new_status
    db.commit()
    db.refresh(alloc)
    await audit.publish(
        event_type="AllocationUpdated",
        entity_type="PrzydzialInfrastruktury",
        entity_id=alloc.id_przydzialu,
        actor=actor,
        summary=f"Zaktualizowano przydzial #{alloc.id_przydzialu} ({alloc.status})",
    )
    return alloc


@app.delete("/api/v1/allocations/{allocation_id}", tags=["Allocations"])
async def delete_allocation(
    allocation_id: int,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    alloc = db.query(PrzydzialInfrastruktury).filter(PrzydzialInfrastruktury.id_przydzialu == allocation_id).first()
    if not alloc:
        raise HTTPException(status_code=404, detail="Przydzial nie istnieje.")
    db.delete(alloc)
    db.commit()
    await audit.publish(
        event_type="AllocationDeleted",
        entity_type="PrzydzialInfrastruktury",
        entity_id=allocation_id,
        actor=actor,
        severity="WARNING",
        summary=f"Usunieto przydzial #{allocation_id}",
    )
    return {"message": f"Usunieto przydzial #{allocation_id}."}
