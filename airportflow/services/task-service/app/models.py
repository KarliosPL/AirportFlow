from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from airportflow_common.database import Base


class ZadanieOperacyjne(Base):
    __tablename__ = "Zadania_Operacyjne"

    id_zadania = Column(Integer, primary_key=True, autoincrement=True)
    id_lotu = Column(Integer, nullable=True, index=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    tytul = Column(String(150), nullable=False)
    opis = Column(String(500), nullable=True)
    typ = Column(String(40), nullable=False)
    priorytet = Column(String(20), nullable=False, default="SREDNI", index=True)
    planowane_rozpoczecie = Column(DateTime, nullable=False)
    planowane_zakonczenie = Column(DateTime, nullable=False)
    rzeczywiste_rozpoczecie = Column(DateTime, nullable=True)
    rzeczywiste_zakonczenie = Column(DateTime, nullable=True)
    status = Column(String(30), nullable=False, default="NOWE", index=True)
    utworzyl_id = Column(Integer, nullable=True)
    utworzono_at = Column(DateTime, nullable=False, default=datetime.utcnow)
