from __future__ import annotations

from sqlalchemy import Column, DateTime, Integer, String

from airportflow_common.database import BIGINT_PK, Base


class PrzydzialInfrastruktury(Base):
    __tablename__ = "przydzialy_infrastruktury"

    id_przydzialu = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_lotu = Column(BIGINT_PK, nullable=False, index=True)
    typ_operacji = Column(String(20), nullable=False)
    id_pasa = Column(Integer, nullable=True)
    id_stanowiska = Column(Integer, nullable=True)
    id_bramki = Column(Integer, nullable=True)
    czas_od = Column(DateTime, nullable=False)
    czas_do = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False, default="AKTYWNY", index=True)
