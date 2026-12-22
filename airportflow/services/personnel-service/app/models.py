from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from airportflow_common.database import Base


class Zmiana(Base):
    __tablename__ = "Zmiany"

    id_zmiany = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    id_uzytkownika = Column(Integer, nullable=False, index=True)
    nazwa_zmiany = Column(String(50), nullable=False)
    rozpoczecie = Column(DateTime, nullable=False)
    zakonczenie = Column(DateTime, nullable=False)
    status = Column(String(30), nullable=False, default="ZAPLANOWANA")


class PrzydzialZadanPersonel(Base):
    __tablename__ = "Przydzial_Zadan_Personel"

    id_zadania = Column(Integer, primary_key=True)
    id_uzytkownika = Column(Integer, primary_key=True)
    rola_w_zadaniu = Column(String(80), nullable=False)
    czas_przydzialu = Column(DateTime, nullable=False, default=datetime.utcnow)
    przypisal_id = Column(Integer, nullable=True)
