from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base


class Role(Base):
    __tablename__ = "Role"

    id_roli = Column(Integer, primary_key=True, autoincrement=True)
    nazwa = Column(String(50), unique=True, nullable=False)
    poziom_uprawnien = Column(Integer, nullable=False, default=20)
    opis = Column(String(255), nullable=True)

    uzytkownicy = relationship("Uzytkownik", back_populates="rola")


class Uzytkownik(Base):
    __tablename__ = "Uzytkownicy"

    id_uzytkownika = Column(Integer, primary_key=True, autoincrement=True)
    id_roli = Column(Integer, ForeignKey("Role.id_roli"), nullable=False)
    id_lotniska = Column(Integer, nullable=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    haslo_hash = Column(String(255), nullable=False)
    imie = Column(String(80), nullable=False)
    nazwisko = Column(String(80), nullable=False)
    stanowisko = Column(String(100), nullable=True)
    telefon = Column(String(30), nullable=True)
    aktywny = Column(Boolean, nullable=False, default=True)
    utworzono_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    rola = relationship("Role", back_populates="uzytkownicy")
