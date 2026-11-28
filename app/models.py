# app/models.py
import enum
from datetime import datetime

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.config import ahora_local
from app.database import Base


class EstadoCita(str, enum.Enum):
    confirmada = "confirmada"
    cancelada = "cancelada"


class Servicio(Base):
    __tablename__ = "servicios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)
    descripcion: Mapped[str | None] = mapped_column(String(300))
    precio: Mapped[int]
    duracion_min: Mapped[int]
    activo: Mapped[bool] = mapped_column(default=True)


class Cita(Base):
    __tablename__ = "citas"

    id: Mapped[int] = mapped_column(primary_key=True)
    servicio_id: Mapped[int] = mapped_column(ForeignKey("servicios.id"))
    cliente_nombre: Mapped[str] = mapped_column(String(100))
    cliente_telefono: Mapped[str] = mapped_column(String(20))
    inicio: Mapped[datetime] = mapped_column(index=True)
    fin: Mapped[datetime]
    precio_cobrado: Mapped[int]
    estado: Mapped[EstadoCita] = mapped_column(default=EstadoCita.confirmada)
    creada_en: Mapped[datetime] = mapped_column(default=ahora_local)

    servicio: Mapped["Servicio"] = relationship()
