from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


# =========================
# 💳 MÉTODO DE PAGO
# =========================
class MetodoPagoBase(BaseModel):
    nombre: str
    codigo: str
    descripcion: Optional[str] = None
    proveedor: Optional[str] = None
    requiere_pasarela: bool = False
    activo: bool = True


class MetodoPagoCreate(MetodoPagoBase):
    pass


class MetodoPagoUpdate(BaseModel):
    nombre: Optional[str] = None
    codigo: Optional[str] = None
    descripcion: Optional[str] = None
    proveedor: Optional[str] = None
    requiere_pasarela: Optional[bool] = None
    activo: Optional[bool] = None


class MetodoPagoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    codigo: str
    descripcion: Optional[str] = None
    proveedor: Optional[str] = None
    requiere_pasarela: bool
    activo: bool
    fecha_creacion: datetime
    fecha_actualizacion: datetime