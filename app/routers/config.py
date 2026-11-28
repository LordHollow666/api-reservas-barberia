# app/config.py
from datetime import datetime, time, timedelta, timezone

ZONA_COLOMBIA = timezone(timedelta(hours=-5))

HORA_APERTURA = time(8, 0)
HORA_CIERRE = time(18, 0)
INTERVALO_MIN = 30
DIAS_CERRADOS = {6}

def ahora_local() -> datetime:
    """hora actual en colombia, sin zona horaria adjunta"""
    return datetime.now(ZONA_COLOMBIA).replace(tzinfo=None)
