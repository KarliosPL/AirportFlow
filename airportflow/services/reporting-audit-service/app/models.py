from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text

from airportflow_common.database import Base


class ZdarzenieAudytowe(Base):
    __tablename__ = "Zdarzenia_Audytowe"

    id_zdarzenia = Column(Integer, primary_key=True, autoincrement=True)
    typ_zdarzenia = Column(String(80), nullable=False, index=True)
    zrodlo_serwisu = Column(String(60), nullable=False, index=True)
    typ_encji = Column(String(60), nullable=False)
    id_encji = Column(String(60), nullable=True)
    id_aktora = Column(Integer, nullable=True)
    email_aktora = Column(String(150), nullable=True)
    rola_aktora = Column(String(40), nullable=True)
    poziom = Column(String(20), nullable=False, default="INFO", index=True)
    podsumowanie = Column(String(500), nullable=False)
    szczegoly_json = Column(Text, nullable=True)
    utworzono_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
