from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base


class LiniaLotnicza(Base):
    __tablename__ = "Linie_Lotnicze"

    id_linii = Column(Integer, primary_key=True, autoincrement=True)
    kod_iata = Column(String(3), unique=True, nullable=False)
    nazwa = Column(String(120), nullable=False)
    kraj = Column(String(80), nullable=False)

    samoloty = relationship("Samolot", back_populates="linia")
    loty = relationship("Lot", back_populates="linia")


class Samolot(Base):
    __tablename__ = "Samoloty"

    id_samolotu = Column(Integer, primary_key=True, autoincrement=True)
    id_linii = Column(Integer, ForeignKey("Linie_Lotnicze.id_linii"), nullable=False)
    nr_rejestracyjny = Column(String(20), unique=True, nullable=False)
    model = Column(String(80), nullable=False)
    kategoria_icao = Column(String(5), nullable=False)
    liczba_miejsc = Column(Integer, nullable=False)
    status = Column(String(30), nullable=False, default="AKTYWNY")

    linia = relationship("LiniaLotnicza", back_populates="samoloty")
    loty = relationship("Lot", back_populates="samolot")


class Lot(Base):
    __tablename__ = "Loty"

    id_lotu = Column(Integer, primary_key=True, autoincrement=True)
    numer_lotu = Column(String(20), nullable=False, index=True)
    id_linii = Column(Integer, ForeignKey("Linie_Lotnicze.id_linii"), nullable=False)
    id_samolotu = Column(Integer, ForeignKey("Samoloty.id_samolotu"), nullable=False)
    id_lotniska_wylotu = Column(Integer, nullable=False)
    id_lotniska_przylotu = Column(Integer, nullable=False)
    typ_operacji = Column(String(20), nullable=False, default="ODLOT")
    planowany_wylot = Column(DateTime, nullable=False)
    planowany_przylot = Column(DateTime, nullable=False)
    rzeczywisty_wylot = Column(DateTime, nullable=True)
    rzeczywisty_przylot = Column(DateTime, nullable=True)
    status = Column(String(30), nullable=False, default="ZAPLANOWANY", index=True)
    kod_opoznienia = Column(String(10), nullable=True)
    minuty_opoznienia = Column(Integer, nullable=False, default=0)
    liczba_pasazerow = Column(Integer, nullable=False, default=0)

    linia = relationship("LiniaLotnicza", back_populates="loty")
    samolot = relationship("Samolot", back_populates="loty")
    historia = relationship(
        "HistoriaZdarzenLotu",
        back_populates="lot",
        cascade="all, delete-orphan",
        order_by="HistoriaZdarzenLotu.utworzono_at.desc()",
    )


class HistoriaZdarzenLotu(Base):
    __tablename__ = "Historia_Zdarzen_Lotu"

    id_zdarzenia = Column(Integer, primary_key=True, autoincrement=True)
    id_lotu = Column(Integer, ForeignKey("Loty.id_lotu", ondelete="CASCADE"), nullable=False, index=True)
    id_uzytkownika = Column(Integer, nullable=True)
    typ_zdarzenia = Column(String(50), nullable=False)
    wartosc_stara = Column(String(255), nullable=True)
    wartosc_nowa = Column(String(255), nullable=True)
    powod = Column(String(500), nullable=True)
    utworzono_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    lot = relationship("Lot", back_populates="historia")
