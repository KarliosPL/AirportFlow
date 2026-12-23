from __future__ import annotations

from datetime import datetime

from sqlalchemy import CHAR, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from airportflow_common.database import BIGINT_PK, Base


class LiniaLotnicza(Base):
    __tablename__ = "linie_lotnicze"

    id_linii = Column(Integer, primary_key=True, autoincrement=True)
    kod_iata = Column(String(3), unique=True, nullable=False)
    nazwa = Column(String(100), nullable=False)
    kraj = Column(String(60), nullable=False)

    samoloty = relationship("Samolot", back_populates="linia")
    loty = relationship("Lot", back_populates="linia")


class Samolot(Base):
    __tablename__ = "samoloty"

    id_samolotu = Column(Integer, primary_key=True, autoincrement=True)
    id_linii = Column(Integer, ForeignKey("linie_lotnicze.id_linii"), nullable=False)
    nr_rejestracyjny = Column(String(15), unique=True, nullable=False)
    model = Column(String(50), nullable=False)
    kategoria_icao = Column(CHAR(1), nullable=False)
    liczba_miejsc = Column(Integer, nullable=False)
    status = Column(String(20), nullable=False, default="AKTYWNY")

    linia = relationship("LiniaLotnicza", back_populates="samoloty")
    loty = relationship("Lot", back_populates="samolot")


class Lot(Base):
    __tablename__ = "loty"

    id_lotu = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    numer_lotu = Column(String(10), nullable=False, index=True)
    id_linii = Column(Integer, ForeignKey("linie_lotnicze.id_linii"), nullable=False)
    id_samolotu = Column(Integer, ForeignKey("samoloty.id_samolotu"), nullable=False)
    id_lotniska_wylotu = Column(Integer, nullable=False)
    id_lotniska_przylotu = Column(Integer, nullable=False)
    planowany_wylot = Column(DateTime, nullable=False)
    rzeczywisty_wylot = Column(DateTime, nullable=True)
    planowany_przylot = Column(DateTime, nullable=False)
    rzeczywisty_przylot = Column(DateTime, nullable=True)
    status = Column(String(20), nullable=False, default="ZAPLANOWANY", index=True)
    kod_opoznienia = Column(String(10), nullable=True)

    linia = relationship("LiniaLotnicza", back_populates="loty")
    samolot = relationship("Samolot", back_populates="loty")
    historia = relationship(
        "HistoriaZdarzenLotu",
        back_populates="lot",
        cascade="all, delete-orphan",
        order_by="HistoriaZdarzenLotu.czas_zdarzenia.desc()",
    )


class HistoriaZdarzenLotu(Base):
    __tablename__ = "historia_zdarzen_lotu"

    id_zdarzenia = Column(BIGINT_PK, primary_key=True, autoincrement=True)
    id_lotu = Column(BIGINT_PK, ForeignKey("loty.id_lotu", ondelete="CASCADE"), nullable=False, index=True)
    id_uzytkownika = Column(Integer, nullable=True)
    typ_zdarzenia = Column(String(30), nullable=False)
    stara_wartosc = Column(String(100), nullable=True)
    nowa_wartosc = Column(String(100), nullable=True)
    powod = Column(Text, nullable=True)
    czas_zdarzenia = Column(DateTime, nullable=False, default=datetime.utcnow)

    lot = relationship("Lot", back_populates="historia")
