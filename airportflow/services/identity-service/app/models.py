from __future__ import annotations

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from airportflow_common.database import Base


class Role(Base):
    __tablename__ = "role"

    id_roli = Column(Integer, primary_key=True, autoincrement=True)
    nazwa_roli = Column(String(40), unique=True, nullable=False)
    poziom_uprawnien = Column(Integer, nullable=False, default=20)
    opis = Column(String(200), nullable=True)

    uzytkownicy = relationship("Uzytkownik", back_populates="rola")


class Uzytkownik(Base):
    __tablename__ = "uzytkownicy"

    id_uzytkownika = Column(Integer, primary_key=True, autoincrement=True)
    id_roli = Column(Integer, ForeignKey("role.id_roli"), nullable=False)
    id_lotniska = Column(Integer, nullable=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    haslo_hash = Column(String(255), nullable=False)
    imie = Column(String(50), nullable=False)
    nazwisko = Column(String(60), nullable=False)
    stanowisko = Column(String(60), nullable=True)
    aktywny = Column(Boolean, nullable=False, default=True)

    rola = relationship("Role", back_populates="uzytkownicy")
