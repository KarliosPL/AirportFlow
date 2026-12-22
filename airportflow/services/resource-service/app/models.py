from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base


class ZasobNaziemny(Base):
    __tablename__ = "Zasoby_Naziemne"

    id_zasobu = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    nazwa = Column(String(120), nullable=False)
    typ = Column(String(50), nullable=False)
    nr_inwentarzowy = Column(String(40), unique=True, nullable=False)
    status = Column(String(30), nullable=False, default="DOSTEPNY", index=True)
    data_przegladu = Column(Date, nullable=True)
    uwagi = Column(String(500), nullable=True)

    rezerwacje = relationship("RezerwacjaZasobu", back_populates="zasob")


class RezerwacjaZasobu(Base):
    __tablename__ = "Rezerwacje_Zasobow"

    id_rezerwacji = Column(Integer, primary_key=True, autoincrement=True)
    id_zasobu = Column(Integer, ForeignKey("Zasoby_Naziemne.id_zasobu"), nullable=False, index=True)
    id_zadania = Column(Integer, nullable=False, index=True)
    czas_od = Column(DateTime, nullable=False)
    czas_do = Column(DateTime, nullable=False)
    status = Column(String(30), nullable=False, default="POTWIERDZONA", index=True)
    utworzyl_id = Column(Integer, nullable=True)
    utworzono_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    zasob = relationship("ZasobNaziemny", back_populates="rezerwacje")
