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
from airportflow_common.logging_utils import configure_logging
from airportflow_common.schemas import HealthResponse
from airportflow_common.security import (
    get_internal_service_token,
    make_auth_dependency,
    require_roles,
)

from .models import HistoriaZdarzenLotu, LiniaLotnicza, Lot, Samolot
from .schemas import (
    AircraftCreate,
    AircraftOut,
    AirlineCreate,
    AirlineOut,
    FlightCreate,
    FlightEventOut,
    FlightOut,
    FlightStatusUpdate,
    FlightUpdate,
)
from .seed import seed_flights

settings = get_settings("flight-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("flight"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
audit = AuditPublisher(settings, logger)


def _to_flight_out(f: Lot) -> FlightOut:
    return FlightOut(
        id_lotu=f.id_lotu,
        numer_lotu=f.numer_lotu,
        id_linii=f.id_linii,
        linia_nazwa=f.linia.nazwa if f.linia else "",
        linia_kod=f.linia.kod_iata if f.linia else "",
        id_samolotu=f.id_samolotu,
        samolot_reg=f.samolot.nr_rejestracyjny if f.samolot else "",
        samolot_model=f.samolot.model if f.samolot else "",
        samolot_kategoria_icao=f.samolot.kategoria_icao if f.samolot else "C",
        liczba_miejsc=f.samolot.liczba_miejsc if f.samolot else 0,
        id_lotniska_wylotu=f.id_lotniska_wylotu,
        id_lotniska_przylotu=f.id_lotniska_przylotu,
        typ_operacji=f.typ_operacji,
        planowany_wylot=f.planowany_wylot,
        planowany_przylot=f.planowany_przylot,
        rzeczywisty_wylot=f.rzeczywisty_wylot,
        rzeczywisty_przylot=f.rzeczywisty_przylot,
        status=f.status,
        kod_opoznienia=f.kod_opoznienia,
        minuty_opoznienia=f.minuty_opoznienia,
        liczba_pasazerow=f.liczba_pasazerow,
    )


def _authorize_read_or_internal(request: Request) -> Optional[Dict[str, Any]]:
    if request.headers.get("X-Internal-Token") == get_internal_service_token():
        return None
    return get_current_user(request)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_flights(db)
    logger.info("Usluga flight-service uruchomiona")
    yield


app = FastAPI(
    title="AirportFlow Flight Operations Service",
    description="Mikroserwis operacji lotniczych, linii lotniczych, floty i historii zdarzen (M02/M03).",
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


@app.get("/api/v1/airlines", response_model=List[AirlineOut], tags=["Airlines"])
def list_airlines(request: Request, db: Session = Depends(get_db)) -> List[AirlineOut]:
    _authorize_read_or_internal(request)
    return db.query(LiniaLotnicza).order_by(LiniaLotnicza.kod_iata.asc()).all()


@app.post("/api/v1/airlines", response_model=AirlineOut, status_code=201, tags=["Airlines"])
async def create_airline(
    payload: AirlineCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AirlineOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    kod = payload.kod_iata.strip().upper()
    if db.query(LiniaLotnicza).filter(LiniaLotnicza.kod_iata == kod).first():
        raise HTTPException(status_code=409, detail=f"Linia lotnicza {kod} juz istnieje.")
    obj = LiniaLotnicza(kod_iata=kod, nazwa=payload.nazwa.strip(), kraj=payload.kraj.strip())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/v1/aircraft", response_model=List[AircraftOut], tags=["Aircraft"])
def list_aircraft(
    id_linii: Optional[int] = Query(default=None),
    request: Request = None,
    db: Session = Depends(get_db),
) -> List[AircraftOut]:
    _authorize_read_or_internal(request)
    q = db.query(Samolot)
    if id_linii is not None:
        q = q.filter(Samolot.id_linii == id_linii)
    return q.order_by(Samolot.nr_rejestracyjny.asc()).all()


@app.post("/api/v1/aircraft", response_model=AircraftOut, status_code=201, tags=["Aircraft"])
async def create_aircraft(
    payload: AircraftCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AircraftOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    if not db.query(LiniaLotnicza).filter(LiniaLotnicza.id_linii == payload.id_linii).first():
        raise HTTPException(status_code=404, detail="Linia lotnicza nie istnieje.")
    reg = payload.nr_rejestracyjny.strip().upper()
    if db.query(Samolot).filter(Samolot.nr_rejestracyjny == reg).first():
        raise HTTPException(status_code=409, detail=f"Samolot {reg} juz istnieje.")
    obj = Samolot(
        id_linii=payload.id_linii,
        nr_rejestracyjny=reg,
        model=payload.model.strip(),
        kategoria_icao=payload.kategoria_icao,
        liczba_miejsc=payload.liczba_miejsc,
        status=payload.status,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/v1/flights", response_model=List[FlightOut], tags=["Flights"])
def list_flights(
    request: Request,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    airline_code: Optional[str] = Query(default=None),
    typ_operacji: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> List[FlightOut]:
    _authorize_read_or_internal(request)
    q = db.query(Lot).join(LiniaLotnicza).join(Samolot)
    if status_filter:
        q = q.filter(Lot.status == status_filter.upper())
    if airline_code:
        q = q.filter(LiniaLotnicza.kod_iata == airline_code.upper())
    if typ_operacji:
        q = q.filter(Lot.typ_operacji == typ_operacji.upper())
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (Lot.numer_lotu.ilike(term))
            | (LiniaLotnicza.nazwa.ilike(term))
            | (Samolot.nr_rejestracyjny.ilike(term))
        )
    flights = q.order_by(Lot.planowany_wylot.asc()).all()
    return [_to_flight_out(f) for f in flights]


@app.get("/api/v1/flights/{flight_id}", response_model=FlightOut, tags=["Flights"])
def get_flight(flight_id: int, request: Request, db: Session = Depends(get_db)) -> FlightOut:
    _authorize_read_or_internal(request)
    f = db.query(Lot).filter(Lot.id_lotu == flight_id).first()
    if not f:
        raise HTTPException(status_code=404, detail=f"Lot ID={flight_id} nie istnieje.")
    return _to_flight_out(f)


@app.post("/api/v1/flights", response_model=FlightOut, status_code=201, tags=["Flights"])
async def create_flight(
    payload: FlightCreate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlightOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    try:
        validate_time_range(payload.planowany_wylot, payload.planowany_przylot, "Czas lotu")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if payload.id_lotniska_wylotu == payload.id_lotniska_przylotu:
        raise HTTPException(status_code=422, detail="Lotnisko wylotu i przylotu musza byc rozne.")
    if not db.query(LiniaLotnicza).filter(LiniaLotnicza.id_linii == payload.id_linii).first():
        raise HTTPException(status_code=404, detail="Wskazana linia lotnicza nie istnieje.")
    samolot = db.query(Samolot).filter(Samolot.id_samolotu == payload.id_samolotu).first()
    if not samolot:
        raise HTTPException(status_code=404, detail="Wskazany samolot nie istnieje.")
    if payload.liczba_pasazerow > samolot.liczba_miejsc:
        raise HTTPException(
            status_code=422,
            detail=f"Liczba pasazerow ({payload.liczba_pasazerow}) przekracza pojemnosc samolotu ({samolot.liczba_miejsc}).",
        )

    flight = Lot(
        numer_lotu=payload.numer_lotu.strip().upper(),
        id_linii=payload.id_linii,
        id_samolotu=payload.id_samolotu,
        id_lotniska_wylotu=payload.id_lotniska_wylotu,
        id_lotniska_przylotu=payload.id_lotniska_przylotu,
        typ_operacji=payload.typ_operacji,
        planowany_wylot=payload.planowany_wylot,
        planowany_przylot=payload.planowany_przylot,
        status=payload.status,
        kod_opoznienia=payload.kod_opoznienia,
        minuty_opoznienia=payload.minuty_opoznienia,
        liczba_pasazerow=payload.liczba_pasazerow,
    )
    db.add(flight)
    db.flush()
    db.add(
        HistoriaZdarzenLotu(
            id_lotu=flight.id_lotu,
            id_uzytkownika=int(actor["sub"]),
            typ_zdarzenia="UTWORZENIE_LOTU",
            wartosc_stara=None,
            wartosc_nowa=flight.status,
            powod="Rejestracja nowego lotu",
        )
    )
    db.commit()
    db.refresh(flight)

    await audit.publish(
        event_type="FlightCreated",
        entity_type="Lot",
        entity_id=flight.id_lotu,
        actor=actor,
        summary=f"Dodano lot {flight.numer_lotu} ({flight.status})",
        details={"numer_lotu": flight.numer_lotu, "status": flight.status},
    )
    return _to_flight_out(flight)


@app.patch("/api/v1/flights/{flight_id}", response_model=FlightOut, tags=["Flights"])
async def update_flight(
    flight_id: int,
    payload: FlightUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlightOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    flight = db.query(Lot).filter(Lot.id_lotu == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Lot nie istnieje.")

    old_status = flight.status
    new_wylot = payload.planowany_wylot or flight.planowany_wylot
    new_przylot = payload.planowany_przylot or flight.planowany_przylot
    try:
        validate_time_range(new_wylot, new_przylot, "Czas lotu")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    for field_name in (
        "planowany_wylot",
        "planowany_przylot",
        "rzeczywisty_wylot",
        "rzeczywisty_przylot",
        "status",
        "kod_opoznienia",
        "minuty_opoznienia",
        "liczba_pasazerow",
    ):
        val = getattr(payload, field_name)
        if val is not None:
            setattr(flight, field_name, val)

    db.add(
        HistoriaZdarzenLotu(
            id_lotu=flight.id_lotu,
            id_uzytkownika=int(actor["sub"]),
            typ_zdarzenia="ZMIANA_STATUSU" if flight.status != old_status else "AKTUALIZACJA_DANYCH",
            wartosc_stara=old_status,
            wartosc_nowa=flight.status,
            powod=payload.powod or "Edycja rekordu lotu",
        )
    )
    db.commit()
    db.refresh(flight)

    await audit.publish(
        event_type="FlightStatusChanged" if flight.status != old_status else "FlightUpdated",
        entity_type="Lot",
        entity_id=flight.id_lotu,
        actor=actor,
        summary=f"Lot {flight.numer_lotu}: {old_status} -> {flight.status}",
        details={"old_status": old_status, "new_status": flight.status, "delay_min": flight.minuty_opoznienia},
    )
    return _to_flight_out(flight)


@app.post("/api/v1/flights/{flight_id}/status", response_model=FlightOut, tags=["Flights"])
async def change_flight_status(
    flight_id: int,
    payload: FlightStatusUpdate,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FlightOut:
    require_roles(actor, {"ADMIN", "MANAGER", "OPERATOR"})
    flight = db.query(Lot).filter(Lot.id_lotu == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Lot nie istnieje.")

    old_status = flight.status
    flight.status = payload.status
    if payload.kod_opoznienia is not None:
        flight.kod_opoznienia = payload.kod_opoznienia
    if payload.minuty_opoznienia is not None:
        flight.minuty_opoznienia = payload.minuty_opoznienia
    if payload.rzeczywisty_wylot is not None:
        flight.rzeczywisty_wylot = payload.rzeczywisty_wylot
    if payload.rzeczywisty_przylot is not None:
        flight.rzeczywisty_przylot = payload.rzeczywisty_przylot

    db.add(
        HistoriaZdarzenLotu(
            id_lotu=flight.id_lotu,
            id_uzytkownika=int(actor["sub"]),
            typ_zdarzenia="ZMIANA_STATUSU",
            wartosc_stara=old_status,
            wartosc_nowa=payload.status,
            powod=payload.powod,
        )
    )
    db.commit()
    db.refresh(flight)

    await audit.publish(
        event_type="FlightStatusChanged",
        entity_type="Lot",
        entity_id=flight.id_lotu,
        actor=actor,
        summary=f"Zmiana statusu lotu {flight.numer_lotu}: {old_status} -> {payload.status}",
        details={"old_status": old_status, "new_status": payload.status, "powod": payload.powod},
    )
    return _to_flight_out(flight)


@app.get("/api/v1/flights/{flight_id}/history", response_model=List[FlightEventOut], tags=["Flights"])
def get_flight_history(
    flight_id: int,
    _actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FlightEventOut]:
    if not db.query(Lot).filter(Lot.id_lotu == flight_id).first():
        raise HTTPException(status_code=404, detail="Lot nie istnieje.")
    return (
        db.query(HistoriaZdarzenLotu)
        .filter(HistoriaZdarzenLotu.id_lotu == flight_id)
        .order_by(HistoriaZdarzenLotu.utworzono_at.desc())
        .all()
    )


@app.delete("/api/v1/flights/{flight_id}", tags=["Flights"])
async def delete_flight(
    flight_id: int,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Dict[str, str]:
    require_roles(actor, {"ADMIN", "MANAGER"})
    flight = db.query(Lot).filter(Lot.id_lotu == flight_id).first()
    if not flight:
        raise HTTPException(status_code=404, detail="Lot nie istnieje.")
    num = flight.numer_lotu
    db.delete(flight)
    db.commit()
    await audit.publish(
        event_type="FlightDeleted",
        entity_type="Lot",
        entity_id=flight_id,
        actor=actor,
        severity="WARNING",
        summary=f"Usunieto lot {num} (ID={flight_id})",
    )
    return {"message": f"Usunieto lot {num}."}
