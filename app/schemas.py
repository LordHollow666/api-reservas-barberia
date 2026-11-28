from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, field_validator

from app.config import INTERVALO_MIN
from app.models import EstadoCita


class ServicioCrear(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    descripcion: str | None = Field(default=None, max_length=300)
    precio: int = Field(gt=0, description="Precio en pesos colombianos")
    duracion_min: int = Field(ge=5, le=480, description="Duración en minutos")


class ServicioActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=100)
    descripcion: str | None = Field(default=None, max_length=300)
    precio: int | None = Field(default=None, gt=0)
    duracion_min: int | None = Field(default=None, ge=5, le=480)
    activo: bool | None = None


class ServicioRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: str | None
    precio: int
    duracion_min: int
    activo: bool


class CitaCrear(BaseModel):
    servicio_id: int = Field(gt=0)
    cliente_nombre: str = Field(min_length=2, max_length=100)
    cliente_telefono: str = Field(
        pattern=r"^\+?\d{7,15}$",
        description="Solo dígitos, con + opcional al inicio",
    )
    inicio: NaiveDatetime = Field(
        description="Hora local de Colombia, por ejemplo 2026-12-01T10:30:00"
    )

    @field_validator("inicio")
    @classmethod
    def validar_bloque(cls, valor: datetime) -> datetime:
        if valor.minute % INTERVALO_MIN != 0 or valor.second != 0 or valor.microsecond != 0:
            raise ValueError(
                f"La hora debe ser en bloques de {INTERVALO_MIN} minutos (ej. 10:00 o 10:30)"
            )
        return valor


class CitaRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_nombre: str
    cliente_telefono: str
    inicio: datetime
    fin: datetime
    precio_cobrado: int
    estado: EstadoCita
    creada_en: datetime
    servicio: ServicioRespuesta


class Disponibilidad(BaseModel):
    fecha: date
    servicio_id: int
    duracion_min: int
    horas_libres: list[str]
