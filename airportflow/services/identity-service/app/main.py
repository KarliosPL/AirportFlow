from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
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
    ROLE_PERMISSIONS,
    create_access_token,
    get_internal_service_token,
    hash_password,
    make_auth_dependency,
    require_roles,
    verify_password,
)

from .models import Role, Uzytkownik
from .schemas import (
    AccountSettingsRequest,
    LoginRequest,
    RoleOut,
    TokenResponse,
    UserCreateRequest,
    UserOut,
    UserUpdateRequest,
)
from .seed import seed_identity

settings = get_settings("identity-service")
logger = configure_logging(settings.service_name, settings.log_level)
engine = create_service_engine(settings.resolve_db_url("identity"))
SessionLocal = create_session_factory(engine)
get_db = db_session_dependency(SessionLocal)
get_current_user = make_auth_dependency(settings)
audit = AuditPublisher(settings, logger)
http_client = ResilientServiceClient(
    timeout=settings.http_timeout_seconds, retries=settings.http_retries
)


def _to_user_out(u: Uzytkownik) -> UserOut:
    return UserOut(
        id_uzytkownika=u.id_uzytkownika,
        id_roli=u.id_roli,
        nazwa_roli=u.rola.nazwa_roli if u.rola else "UNKNOWN",
        id_lotniska=u.id_lotniska,
        email=u.email,
        imie=u.imie,
        nazwisko=u.nazwisko,
        stanowisko=u.stanowisko,
        aktywny=bool(u.aktywny),
    )


async def _validate_airport_exists(airport_id: Optional[int]) -> None:
    if airport_id is None:
        return
    headers = {"X-Internal-Token": get_internal_service_token()}
    base_url = settings.service_urls["infrastructure"]
    try:
        resp = await http_client.request(
            "GET", base_url, "/api/v1/airports", headers=headers, allow_404=True
        )
    except (CircuitBreakerOpenError, Exception) as exc:
        if settings.strict_cross_service_validation:
            logger.error(
                "Blad komunikacji z infrastructure-service przy walidacji lotniska",
                extra={"extra_data": {"error": str(exc), "id_lotniska": airport_id}},
            )
            raise HTTPException(
                status_code=503,
                detail=f"Usluga infrastructure-service niedostepna: {exc}",
            ) from exc
        logger.warning(
            "Pominieto walidacje id_lotniska (infrastructure-service niedostepna)",
            extra={"extra_data": {"error": str(exc), "id_lotniska": airport_id}},
        )
        return

    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail=f"Lotnisko ID={airport_id} nie istnieje.")
    if resp.status_code >= 500:
        if settings.strict_cross_service_validation:
            raise HTTPException(
                status_code=503,
                detail="Usluga infrastructure-service zwrocila blad serwera.",
            )
        logger.warning(
            "Pominieto walidacje id_lotniska (blad 5xx z infrastructure-service)",
            extra={"extra_data": {"status_code": resp.status_code, "id_lotniska": airport_id}},
        )
        return

    resp.raise_for_status()
    airports = resp.json()
    if not any(a.get("id_lotniska") == airport_id for a in airports):
        raise HTTPException(status_code=404, detail=f"Lotnisko ID={airport_id} nie istnieje.")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_identity(db)
    logger.info("Usluga identity-service uruchomiona")
    yield
    if hasattr(http_client, "aclose"):
        await http_client.aclose()


app = FastAPI(
    title="AirportFlow Identity & Access Service",
    description="Mikroserwis uwierzytelniania JWT, rol RBAC i zarzadzania kontami (M01).",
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


@app.post("/api/v1/auth/login", response_model=TokenResponse, tags=["Auth"])
async def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email_norm = payload.email.strip().lower()
    user = db.query(Uzytkownik).filter(Uzytkownik.email == email_norm).first()
    if not user or not verify_password(payload.password, user.haslo_hash):
        logger.warning("Nieudana proba logowania", extra={"extra_data": {"email": email_norm}})
        await audit.publish(
            event_type="LoginFailed",
            entity_type="Uzytkownik",
            entity_id=None,
            severity="WARNING",
            summary=f"Nieudana proba logowania dla konta {email_norm}",
            details={"email": email_norm},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Nieprawidlowy email lub haslo.",
        )
    if not user.aktywny:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Konto uzytkownika zostalo dezaktywowane.",
        )

    role_name = user.rola.nazwa_roli
    token = create_access_token(
        subject=str(user.id_uzytkownika),
        email=user.email,
        role=role_name,
        full_name=f"{user.imie} {user.nazwisko}",
        airport_id=user.id_lotniska,
        secret=settings.jwt_secret,
        expires_minutes=settings.jwt_expire_minutes,
    )
    user_out = _to_user_out(user)
    await audit.publish(
        event_type="UserLoggedIn",
        entity_type="Uzytkownik",
        entity_id=user.id_uzytkownika,
        actor={"sub": user.id_uzytkownika, "email": user.email, "role": role_name},
        summary=f"Zalogowano uzytkownika {user.imie} {user.nazwisko} ({role_name})",
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_expire_minutes,
        user=user_out,
        permissions=ROLE_PERMISSIONS.get(role_name, []),
    )


@app.post("/api/v1/auth/logout", tags=["Auth"])
async def logout(actor: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, str]:
    await audit.publish(
        event_type="UserLoggedOut",
        entity_type="Uzytkownik",
        entity_id=actor.get("sub"),
        actor=actor,
        summary=f"Wylogowano uzytkownika o roli {actor.get('role')}",
    )
    return {"message": "Wylogowano pomyslnie."}


@app.get("/api/v1/auth/me", response_model=UserOut, tags=["Auth"])
def get_me(
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.query(Uzytkownik).filter(Uzytkownik.id_uzytkownika == int(actor["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="Uzytkownik nie istnieje.")
    return _to_user_out(user)


@app.patch("/api/v1/auth/me", response_model=UserOut, tags=["Auth"])
async def update_my_account(
    payload: AccountSettingsRequest,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    user = db.query(Uzytkownik).filter(Uzytkownik.id_uzytkownika == int(actor["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="Uzytkownik nie istnieje.")
    if payload.imie is not None:
        user.imie = payload.imie.strip()
    if payload.nazwisko is not None:
        user.nazwisko = payload.nazwisko.strip()
    if payload.stanowisko is not None:
        user.stanowisko = payload.stanowisko.strip()
    if payload.nowe_haslo:
        if not payload.obecne_haslo or not verify_password(payload.obecne_haslo, user.haslo_hash):
            raise HTTPException(status_code=400, detail="Nieprawidlowe obecne haslo.")
        user.haslo_hash = hash_password(payload.nowe_haslo)
    db.commit()
    db.refresh(user)
    await audit.publish(
        event_type="AccountSettingsUpdated",
        entity_type="Uzytkownik",
        entity_id=user.id_uzytkownika,
        actor=actor,
        summary=f"Zaktualizowano ustawienia konta ID={user.id_uzytkownika}",
    )
    return _to_user_out(user)


@app.get("/api/v1/roles", response_model=List[RoleOut], tags=["Roles"])
def list_roles(
    _actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[RoleOut]:
    return db.query(Role).order_by(Role.poziom_uprawnien.desc()).all()


@app.get("/api/v1/users", response_model=List[UserOut], tags=["Users"])
def list_users(
    role: Optional[str] = Query(default=None),
    active_only: bool = Query(default=False),
    search: Optional[str] = Query(default=None),
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[UserOut]:
    require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR"})
    query = db.query(Uzytkownik).join(Role)
    if role:
        query = query.filter(Role.nazwa_roli == role.upper())
    if active_only:
        query = query.filter(Uzytkownik.aktywny.is_(True))
    if search:
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            (Uzytkownik.email.ilike(term))
            | (Uzytkownik.imie.ilike(term))
            | (Uzytkownik.nazwisko.ilike(term))
        )
    users = query.order_by(Uzytkownik.id_uzytkownika.asc()).all()
    return [_to_user_out(u) for u in users]


@app.get("/api/v1/users/{user_id}", response_model=UserOut, tags=["Users"])
def get_user(
    user_id: int,
    request: Request,
    db: Session = Depends(get_db),
) -> UserOut:
    # Wewnetrzna weryfikacja miedzy mikroserwisami lub token JWT
    internal_token = request.headers.get("X-Internal-Token")
    if internal_token != get_internal_service_token():
        actor = get_current_user(request)
        if int(actor["sub"]) != user_id:
            require_roles(actor, {"ADMIN", "MANAGER", "PLANNER", "OPERATOR"})
    user = db.query(Uzytkownik).filter(Uzytkownik.id_uzytkownika == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail=f"Uzytkownik ID={user_id} nie istnieje.")
    return _to_user_out(user)


@app.post("/api/v1/users", response_model=UserOut, status_code=201, tags=["Users"])
async def create_user(
    payload: UserCreateRequest,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    require_roles(actor, {"ADMIN"})
    email_norm = payload.email.strip().lower()
    if db.query(Uzytkownik).filter(Uzytkownik.email == email_norm).first():
        raise HTTPException(status_code=409, detail="Uzytkownik z tym adresem email juz istnieje.")
    role = db.query(Role).filter(Role.id_roli == payload.id_roli).first()
    if not role:
        raise HTTPException(status_code=404, detail="Wskazana rola nie istnieje.")
    await _validate_airport_exists(payload.id_lotniska)
    user = Uzytkownik(
        email=email_norm,
        haslo_hash=hash_password(payload.password),
        imie=payload.imie.strip(),
        nazwisko=payload.nazwisko.strip(),
        id_roli=role.id_roli,
        id_lotniska=payload.id_lotniska,
        stanowisko=payload.stanowisko.strip() if payload.stanowisko is not None else None,
        aktywny=payload.aktywny,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    await audit.publish(
        event_type="UserCreated",
        entity_type="Uzytkownik",
        entity_id=user.id_uzytkownika,
        actor=actor,
        summary=f"Utworzono konto {user.imie} {user.nazwisko} z rola {role.nazwa_roli}",
        details={"id_roli": role.id_roli, "rola": role.nazwa_roli},
    )
    return _to_user_out(user)


@app.patch("/api/v1/users/{user_id}", response_model=UserOut, tags=["Users"])
async def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    actor: Dict[str, Any] = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserOut:
    require_roles(actor, {"ADMIN"})
    user = db.query(Uzytkownik).filter(Uzytkownik.id_uzytkownika == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Uzytkownik nie istnieje.")
    if payload.id_roli is not None:
        role = db.query(Role).filter(Role.id_roli == payload.id_roli).first()
        if not role:
            raise HTTPException(status_code=404, detail="Wskazana rola nie istnieje.")
        user.id_roli = role.id_roli
    if payload.id_lotniska is not None:
        await _validate_airport_exists(payload.id_lotniska)
    for field_name in ("imie", "nazwisko", "id_lotniska", "stanowisko", "aktywny"):
        val = getattr(payload, field_name)
        if val is not None:
            setattr(user, field_name, val.strip() if isinstance(val, str) else val)
    if payload.password:
        user.haslo_hash = hash_password(payload.password)
    db.commit()
    db.refresh(user)
    await audit.publish(
        event_type="UserUpdated",
        entity_type="Uzytkownik",
        entity_id=user.id_uzytkownika,
        actor=actor,
        summary=f"Zaktualizowano konto ID={user.id_uzytkownika} (aktywny={user.aktywny})",
    )
    return _to_user_out(user)
