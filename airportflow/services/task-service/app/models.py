from __future__ import annotations

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String

from airportflow_common.database import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class ZadanieOperacyjne(Base):
    __tablename__ = "zadania_operacyjne"

    id_zadania = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_lotu = Column(BIGINT_PK, nullable=True, index=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    typ_zadania = Column(String(40), nullable=False)
    priorytet = Column(SmallInteger, nullable=False, default=2, index=True)
    planowany_start = Column(DateTime, nullable=False)
    planowany_koniec = Column(DateTime, nullable=False)
    rzeczywisty_start = Column(DateTime, nullable=True)
    rzeczywisty_koniec = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False, default="NOWE", index=True)
