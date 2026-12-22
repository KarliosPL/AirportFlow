from __future__ import annotations

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base


class Lotnisko(Base):
    __tablename__ = "Lotniska"

    id_lotniska = Column(Integer, primary_key=True, autoincrement=True)
    kod_iata = Column(String(3), unique=True, nullable=False)
    kod_icao = Column(String(4), unique=True, nullable=False)
    nazwa = Column(String(150), nullable=False)
    miasto = Column(String(100), nullable=False)
    kraj = Column(String(80), nullable=False)
    strefa_czasowa = Column(String(60), nullable=False, default="Europe/Warsaw")
    status = Column(String(30), nullable=False, default="AKTYWNE")

    pasy = relationship("PasStartowy", back_populates="lotnisko")
    stanowiska = relationship("StanowiskoPostojowe", back_populates="lotnisko")
    bramki = relationship("Bramka", back_populates="lotnisko")


class PasStartowy(Base):
    __tablename__ = "Pasy_Startowe"

    id_pasa = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, ForeignKey("Lotniska.id_lotniska"), nullable=False)
    oznaczenie = Column(String(20), nullable=False)
    dlugosc_m = Column(Integer, nullable=False)
    szerokosc_m = Column(Integer, nullable=False, default=45)
    status = Column(String(30), nullable=False, default="AKTYWNY")

    lotnisko = relationship("Lotnisko", back_populates="pasy")


class StanowiskoPostojowe(Base):
    __tablename__ = "Stanowiska_Postojowe"

    id_stanowiska = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, ForeignKey("Lotniska.id_lotniska"), nullable=False)
    numer = Column(String(20), nullable=False)
    max_kategoria_icao = Column(String(5), nullable=False)
    czy_rekaw = Column(Boolean, nullable=False, default=False)
    status = Column(String(30), nullable=False, default="WOLNE")

    lotnisko = relationship("Lotnisko", back_populates="stanowiska")
    bramki = relationship("Bramka", back_populates="stanowisko")


class Bramka(Base):
    __tablename__ = "Bramki"

    id_bramki = Column(Integer, primary_key=True, autoincrement=True)
    id_lotniska = Column(Integer, ForeignKey("Lotniska.id_lotniska"), nullable=False)
    id_stanowiska = Column(Integer, ForeignKey("Stanowiska_Postojowe.id_stanowiska"), nullable=True)
    terminal = Column(String(20), nullable=False)
    numer = Column(String(20), nullable=False)
    status = Column(String(30), nullable=False, default="AKTYWNA")

    lotnisko = relationship("Lotnisko", back_populates="bramki")
    stanowisko = relationship("StanowiskoPostojowe", back_populates="bramki")
