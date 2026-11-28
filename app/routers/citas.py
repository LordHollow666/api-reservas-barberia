from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app import models, reglas, schemas
from app.config import ahora_local
from app.database import get_db

router = APIRouter(prefix="/citas", tags=["Citas"])


def _buscar_o_404(db: Session, cita_id: int) -> models.Cita:
    cita = db.get(models.Cita, cita_id)
    if cita is None:
        raise HTTPException(status_code=404, detail="Cita no encontrada")
    return cita


@router.get(
    "/disponibilidad",
    response_model=schemas.Disponibilidad,
    summary="Ver las horas libres de un día",
)
def ver_disponibilidad(fecha: date, servicio_id: int, db: Session = Depends(get_db)):
    servicio = reglas.obtener_servicio_reservable(db, servicio_id)
    return schemas.Disponibilidad(
        fecha=fecha,
        servicio_id=servicio.id,
        duracion_min=servicio.duracion_min,
        horas_libres=reglas.horas_libres(db, fecha, servicio.duracion_min),
    )


@router.post(
    "",
    response_model=schemas.CitaRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Reservar una cita",
)
def reservar_cita(datos: schemas.CitaCrear, db: Session = Depends(get_db)):
    servicio = reglas.obtener_servicio_reservable(db, datos.servicio_id)
    fin = datos.inicio + timedelta(minutes=servicio.duracion_min)

    reglas.validar_horario(datos.inicio, fin)
    if reglas.hay_cruce(db, datos.inicio, fin):
        raise HTTPException(status_code=409, detail="Ese horario ya está ocupado")

    cita = models.Cita(
        servicio_id=servicio.id,
        cliente_nombre=datos.cliente_nombre,
        cliente_telefono=datos.cliente_telefono,
        inicio=datos.inicio,
        fin=fin,
        precio_cobrado=servicio.precio,
    )
    db.add(cita)
    db.commit()
    db.refresh(cita)
    return cita


@router.get(
    "",
    response_model=list[schemas.CitaRespuesta],
    summary="Listar citas",
)
def listar_citas(
    fecha: date | None = None,
    estado: models.EstadoCita | None = None,
    servicio_id: int | None = None,
    limite: int = Query(10, ge=1, le=100),
    desplazamiento: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    consulta = (
        select(models.Cita)
        .options(joinedload(models.Cita.servicio))
        .order_by(models.Cita.inicio)
    )
    if fecha is not None:
        desde = datetime.combine(fecha, time.min)
        consulta = consulta.where(
            models.Cita.inicio >= desde, models.Cita.inicio < desde + timedelta(days=1)
        )
    if estado is not None:
        consulta = consulta.where(models.Cita.estado == estado)
    if servicio_id is not None:
        consulta = consulta.where(models.Cita.servicio_id == servicio_id)

    consulta = consulta.limit(limite).offset(desplazamiento)
    return db.scalars(consulta).all()


@router.get(
    "/{cita_id}",
    response_model=schemas.CitaRespuesta,
    summary="Ver una cita",
)
def obtener_cita(cita_id: int, db: Session = Depends(get_db)):
    return _buscar_o_404(db, cita_id)


@router.post(
    "/{cita_id}/cancelar",
    response_model=schemas.CitaRespuesta,
    summary="Cancelar una cita",
)
def cancelar_cita(cita_id: int, db: Session = Depends(get_db)):
    cita = _buscar_o_404(db, cita_id)

    if cita.estado == models.EstadoCita.cancelada:
        raise HTTPException(status_code=409, detail="La cita ya estaba cancelada")
    if cita.inicio <= ahora_local():
        raise HTTPException(status_code=409, detail="No se puede cancelar una cita que ya pasó")

    cita.estado = models.EstadoCita.cancelada
    db.commit()
    db.refresh(cita)
    return cita