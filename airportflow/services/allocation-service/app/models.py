from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from airportflow_common.database import Base


class PrzydzialInfrastruktury(Base):
    __tablename__ = "Przydzialy_Infrastruktury"

    id_przydzialu = Column(Integer, primary_key=True, autoincrement=True)
    id_lotu = Column(Integer, nullable=False, index=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    typ_operacji = Column(String(20), nullable=False)
    id_pasa = Column(Integer, nullable=True)
    id_stanowiska = Column(Integer, nullable=True)
    id_bramki = Column(Integer, nullable=True)
    czas_od = Column(DateTime, nullable=False)
    czas_do = Column(DateTime, nullable=False)
    status = Column(String(30), nullable=False, default="AKTYWNY", index=True)
    uwagi = Column(String(500), nullable=True)
    utworzyl_id = Column(Integer, nullable=True)
    utworzono_at = Column(DateTime, nullable=False, default=datetime.utcnow)
