from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.modules.usuarios.schema import UsuarioResponse


class TecnicoBase(BaseModel):
    especialidad: Optional[str] = None
    observaciones: Optional[str] = None
    disponible: Optional[bool] = True
    activo: Optional[bool] = True


class TecnicoUpdateRequest(BaseModel):
    especialidad: Optional[str] = None
    observaciones: Optional[str] = None
    disponible: Optional[bool] = None
    activo: Optional[bool] = None


class TecnicoDisponibilidadUpdateRequest(BaseModel):
    disponible: bool


class TecnicoUbicacionUpdateRequest(BaseModel):
    latitud_actual: float
    longitud_actual: float


class TecnicoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    taller_id: int

    codigo_tecnico: Optional[str] = None
    especialidad: Optional[str] = None
    observaciones: Optional[str] = None

    disponible: bool
    activo: bool

    latitud_actual: Optional[float] = None
    longitud_actual: Optional[float] = None
    fecha_ultima_ubicacion: Optional[datetime] = None

    fecha_registro: Optional[datetime] = None
    fecha_actualizacion: Optional[datetime] = None


class TecnicoDetalleResponse(TecnicoResponse):
    usuario: Optional[UsuarioResponse] = None


class TecnicoResumenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    taller_id: int
    codigo_tecnico: Optional[str] = None
    especialidad: Optional[str] = None
    disponible: bool
    activo: bool


class TecnicoUsuarioResponse(BaseModel):
    tecnico: TecnicoDetalleResponse
    usuario: UsuarioResponse


class MessageResponse(BaseModel):
    message: str