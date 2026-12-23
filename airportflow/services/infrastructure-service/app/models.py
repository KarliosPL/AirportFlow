from __future__ import annotations

from sqlalchemy import CHAR, Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base


class Lotnisko(Base):
    __tablename__ = "lotniska"

    id_lotniska = Column(Integer, primary_key=True, autoincrement=True)
    kod_iata = Column(CHAR(3), unique=True, nullable=False)
    kod_icao = Column(CHAR(4), unique=True, nullable=False)
    nazwa = Column(String(120), nullable=False)
    miasto = Column(String(80), nullable=False)
    kraj = Column(String(60), nullable=False)
    strefa_czasowa = Column(String(40), nullable=False, default="Europe/Warsaw")
    status = Column(String(20), nullable=False, default="AKTYWNE")

    pasy = relationship("PasStartowy", back_populates="lotnisko")
    stanowiska = relationship("StanowiskoPostojowe", back_populates="lotnisko")
    bramki = relationship("Bramka", back_populates="lotnisko")


class PasStartowy(Base):
    __tablename__ = "pasy_startowe"

    id_pasa = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, ForeignKey("lotniska.id_lotniska"), nullable=False)
    oznaczenie = Column(String(10), nullable=False)
    dlugosc_m = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="AKTYWNY")

    lotnisko = relationship("Lotnisko", back_populates="pasy")


class StanowiskoPostojowe(Base):
    __tablename__ = "stanowiska_postojowe"

    id_stanowiska = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, ForeignKey("lotniska.id_lotniska"), nullable=False)
    numer_stanowiska = Column(String(15), nullable=False)
    max_kategoria_icao = Column(CHAR(1), nullable=False)
    czy_rekaw = Column(Boolean, nullable=False, default=False)
    status = Column(String(20), nullable=False, default="WOLNE")

    lotnisko = relationship("Lotnisko", back_populates="stanowiska")
    bramki = relationship("Bramka", back_populates="stanowisko")


class Bramka(Base):
    __tablename__ = "bramki"

    id_bramki = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, ForeignKey("lotniska.id_lotniska"), nullable=False)
    id_stanowiska = Column(Integer, ForeignKey("stanowiska_postojowe.id_stanowiska"), nullable=True)
    terminal = Column(String(20), nullable=False)
    numer_bramki = Column(String(10), nullable=False)
    status = Column(String(20), nullable=False, default="AKTYWNA")

    lotnisko = relationship("Lotnisko", back_populates="bramki")
    stanowisko = relationship("StanowiskoPostojowe", back_populates="bramki")
