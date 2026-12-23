from __future__ import annotations

from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, String

from airportflow_common.database import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class Zmiana(Base):
    __tablename__ = "zmiany"

    id_zmiany = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    id_uzytkownika = Column(Integer, nullable=False, index=True)
    czas_rozpoczecia = Column(DateTime, nullable=False)
    czas_zakonczenia = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False, default="ZAPLANOWANA")


class PrzydzialZadanPersonel(Base):
    __tablename__ = "przydzial_zadan_personel"

    id_zadania = Column(BIGINT_PK, primary_key=True)
    id_uzytkownika = Column(Integer, primary_key=True)
    rola_w_zadaniu = Column(String(40), nullable=False)
    czas_przydzialu = Column(DateTime, nullable=False, default=datetime.utcnow)
