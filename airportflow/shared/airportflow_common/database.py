"""Fabryka polaczen SQLAlchemy 2.0 z obsluga izolacji per mikroserwis (Oracle SQL / SQLite)."""

from __future__ import annotations

from typing import Generator

from sqlalchemy import BigInteger, Integer, create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

Base = declarative_base()

# Oracle/ANSI BIGINT (NUMBER(19)) przy zachowaniu AUTOINCREMENT INTEGER w SQLite.
BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


def create_service_engine(db_url: str, echo: bool = False) -> Engine:
    """Tworzy silnik bazy danych dopasowany do trybu Oracle lub SQLite."""
    is_sqlite = db_url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}
    engine = create_engine(
        db_url,
        echo=echo,
        future=True,
        pool_pre_ping=not is_sqlite,
        connect_args=connect_args,
    )

    if is_sqlite:

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.close()

    return engine


def create_session_factory(engine: Engine) -> sessionmaker:
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def db_session_dependency(session_factory: sessionmaker):
    """Zwraca generator zaleznosci FastAPI zarzadzajacy transakcja i zamknieciem sesji."""

    def _get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    return _get_db
