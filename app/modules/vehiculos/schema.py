from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


# =========================
# TIPO VEHICULO
# =========================

class TipoVehiculoBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    descripcion: Optional[str] = Field(None, max_length=255)
    activo: bool = True


class TipoVehiculoResponse(TipoVehiculoBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime
    updated_at: datetime


# =========================
# VEHICULO
# =========================

class VehiculoBase(BaseModel):
    tipo_vehiculo_id: int
    marca: str = Field(..., min_length=2, max_length=100)
    modelo: str = Field(..., min_length=1, max_length=100)
    placa: str = Field(..., min_length=5, max_length=20)
    color: Optional[str] = Field(None, max_length=50)
    anio: Optional[int] = Field(None, ge=1900, le=2100)


class VehiculoCreate(VehiculoBase):
    pass


class VehiculoUpdate(BaseModel):
    tipo_vehiculo_id: Optional[int] = None
    marca: Optional[str] = Field(None, min_length=2, max_length=100)
    modelo: Optional[str] = Field(None, min_length=1, max_length=100)
    placa: Optional[str] = Field(None, min_length=5, max_length=20)
    color: Optional[str] = Field(None, max_length=50)
    anio: Optional[int] = Field(None, ge=1900, le=2100)
    activo: Optional[bool] = None


class VehiculoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    tipo_vehiculo_id: int
    marca: str
    modelo: str
    placa: str
    color: Optional[str]
    anio: Optional[int]
    activo: bool
    created_at: datetime
    updated_at: datetime


class VehiculoDetalleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int
    marca: str
    modelo: str
    placa: str
    color: Optional[str]
    anio: Optional[int]
    activo: bool
    created_at: datetime
    updated_at: datetime
    tipo_vehiculo: TipoVehiculoResponse