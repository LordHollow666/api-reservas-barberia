from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.config import (
    DIAS_CERRADOS,
    HORA_APERTURA,
    HORA_CIERRE,
    INTERVALO_MIN,
    ahora_local,
)


def obtener_servicio_reservable(db: Session, servicio_id: int) -> models.Servicio:
    servicio = db.get(models.Servicio, servicio_id)
    if servicio is None:
        raise HTTPException(status_code=404, detail="Servicio no encontrado")
    if not servicio.activo:
        raise HTTPException(
            status_code=409, detail="Ese servicio no está disponible actualmente"
        )
    return servicio


def validar_horario(inicio: datetime, fin: datetime) -> None:
    if inicio <= ahora_local():
        raise HTTPException(
            status_code=422, detail="No se puede reservar una hora que ya pasó")

    if inicio.weekday() in DIAS_CERRADOS:
        raise HTTPException(
            status_code=422, detail="La barbería está cerrada ese día")

    apertura = datetime.combine(inicio.date(), HORA_APERTURA)
    cierre = datetime.combine(inicio.date(), HORA_CIERRE)
    if inicio < apertura or fin > cierre:
        raise HTTPException(
            status_code=422,
            detail=f"La cita debe quedar entre las {HORA_APERTURA:%H:%M} y las {HORA_CIERRE:%H:%M}",
        )


def hay_cruce(db: Session, inicio: datetime, fin: datetime) -> bool:
    consulta = (
        select(models.Cita.id)
        .where(
            models.Cita.estado == models.EstadoCita.confirmada,
            models.Cita.inicio < fin,
            models.Cita.fin > inicio,
        )
        .limit(1)
    )
    return db.scalars(consulta).first() is not None


def horas_libres(db: Session, dia: date, duracion_min: int) -> list[str]:
    if dia.weekday() in DIAS_CERRADOS:
        return []

    apertura = datetime.combine(dia, HORA_APERTURA)
    cierre = datetime.combine(dia, HORA_CIERRE)
    duracion = timedelta(minutes=duracion_min)
    ahora = ahora_local()

    ocupadas = db.execute(
        select(models.Cita.inicio, models.Cita.fin).where(
            models.Cita.estado == models.EstadoCita.confirmada,
            models.Cita.inicio < cierre,
            models.Cita.fin > apertura,
        )
    ).all()

    libres = []
    bloque = apertura
    while bloque + duracion <= cierre:
        fin = bloque + duracion
        choca = any(inicio < fin and fin_ocupada >
                    bloque for inicio, fin_ocupada in ocupadas)
        if bloque > ahora and not choca:
            libres.append(bloque.strftime("%H:%M"))
        bloque += timedelta(minutes=INTERVALO_MIN)
    return libres
