from __future__ import annotations

from sqlalchemy import BigInteger, Column, Date, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base

BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")


class ZasobNaziemny(Base):
    __tablename__ = "zasoby_naziemne"

    id_zasobu = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, nullable=False, default=1)
    typ_zasobu = Column(String(40), nullable=False)
    nr_inwentarzowy = Column(String(30), unique=True, nullable=False)
    status = Column(String(20), nullable=False, default="DOSTEPNY", index=True)
    ostatni_przeglad = Column(Date, nullable=True)

    rezerwacje = relationship("RezerwacjaZasobu", back_populates="zasob")


class RezerwacjaZasobu(Base):
    __tablename__ = "rezerwacje_zasobow"

    id_rezerwacji = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_zasobu = Column(Integer, ForeignKey("zasoby_naziemne.id_zasobu"), nullable=False, index=True)
    id_zadania = Column(BIGINT_PK, nullable=False, index=True)
    czas_od = Column(DateTime, nullable=False)
    czas_do = Column(DateTime, nullable=False)
    status = Column(String(20), nullable=False, default="POTWIERDZONA", index=True)

    zasob = relationship("ZasobNaziemny", back_populates="rezerwacje")
