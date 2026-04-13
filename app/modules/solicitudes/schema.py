from datetime import datetime
from typing import List, Optional, Literal

from pydantic import BaseModel, Field, ConfigDict

from typing import Optional
from pydantic import BaseModel


# =========================
# EVIDENCIAS
# =========================
class EvidenciaSolicitudResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    tipo: Literal["imagen", "audio", "texto"]
    url_archivo: Optional[str] = None
    public_id: Optional[str] = None
    nombre_archivo: Optional[str] = None
    mime_type: Optional[str] = None
    contenido_texto: Optional[str] = None
    transcripcion_audio: Optional[str] = None
    resultado_analisis: Optional[str] = None
    orden: int
    activo: bool
    fecha_subida: datetime


# =========================
# HISTORIAL
# =========================
class HistorialSolicitudResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    usuario_id: Optional[int] = None
    estado_anterior: Optional[str] = None
    estado_nuevo: str
    accion: Optional[str] = None
    observacion: Optional[str] = None
    fecha: datetime


# =========================
# CANDIDATAS
# =========================
class SolicitudCandidataTallerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    taller_id: int
    orden_prioridad: int
    distancia_km: Optional[float] = None
    radio_base_km: Optional[int] = None
    radio_permitido_km: Optional[int] = None
    fuera_radio_original: bool
    busqueda_expandida: bool
    estado: str
    notificado: bool
    fecha_notificacion: Optional[datetime] = None
    fecha_respuesta: Optional[datetime] = None
    observacion_respuesta: Optional[str] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime


# =========================
# ASIGNACIÓN
# =========================
class SolicitudAsignacionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    taller_id: int
    candidata_id: Optional[int] = None
    tipo_asignacion: str
    estado: str
    distancia_km: Optional[float] = None
    tiempo_estimado_min: Optional[int] = None
    observacion: Optional[str] = None
    fecha_asignacion: datetime
    fecha_actualizacion: datetime


class SolicitudAsignacionTecnicoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    taller_id: int
    tecnico_id: int
    estado: str
    observacion: Optional[str] = None
    tiempo_estimado_min: Optional[int] = None
    fecha_asignacion: datetime
    fecha_salida: Optional[datetime] = None
    fecha_llegada: Optional[datetime] = None
    fecha_inicio_diagnostico: Optional[datetime] = None
    fecha_inicio_reparacion: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    fecha_actualizacion: datetime
    activo: bool


# =========================
# MÉTRICAS
# =========================
class SolicitudMetricaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    cantidad_candidatos: int
    cantidad_notificados: int
    distancia_taller_asignado_km: Optional[float] = None
    tiempo_estimado_llegada_min: Optional[int] = None
    tiempo_busqueda_ms: Optional[int] = None
    tiempo_hasta_primer_contacto_seg: Optional[int] = None
    tiempo_hasta_asignacion_seg: Optional[int] = None
    tiempo_total_atencion_seg: Optional[int] = None
    hubo_busqueda_expandida: bool
    fecha_primer_contacto: Optional[datetime] = None
    fecha_asignacion: Optional[datetime] = None
    fecha_inicio_servicio: Optional[datetime] = None
    fecha_fin_servicio: Optional[datetime] = None
    fecha_creacion: datetime
    fecha_actualizacion: datetime


# =========================
# SERVICIO REALIZADO
# =========================
class SolicitudServicioRealizadoBase(BaseModel):
    tecnico_id: Optional[int] = None
    descripcion_trabajo: str = Field(..., min_length=3)
    diagnostico: Optional[str] = None
    recomendaciones: Optional[str] = None
    observaciones: Optional[str] = None
    requiere_pago: bool = True
    costo_mano_obra: float = Field(default=0, ge=0)


class SolicitudServicioRealizadoCreate(SolicitudServicioRealizadoBase):
    pass


class SolicitudServicioRealizadoUpdate(BaseModel):
    tecnico_id: Optional[int] = None
    descripcion_trabajo: Optional[str] = Field(default=None, min_length=3)
    diagnostico: Optional[str] = None
    recomendaciones: Optional[str] = None
    observaciones: Optional[str] = None
    requiere_pago: Optional[bool] = None
    costo_mano_obra: Optional[float] = Field(default=None, ge=0)


# =========================
# MATERIALES UTILIZADOS
# =========================
class SolicitudMaterialUtilizadoBase(BaseModel):
    nombre_material: str = Field(..., min_length=2, max_length=150)
    descripcion: Optional[str] = None
    cantidad: int = Field(default=1, ge=1)
    unidad: Optional[str] = Field(default=None, max_length=50)
    precio_unitario: float = Field(default=0, ge=0)


class SolicitudMaterialUtilizadoCreate(SolicitudMaterialUtilizadoBase):
    pass


class SolicitudMaterialUtilizadoUpdate(BaseModel):
    nombre_material: Optional[str] = Field(default=None, min_length=2, max_length=150)
    descripcion: Optional[str] = None
    cantidad: Optional[int] = Field(default=None, ge=1)
    unidad: Optional[str] = Field(default=None, max_length=50)
    precio_unitario: Optional[float] = Field(default=None, ge=0)


class SolicitudMaterialUtilizadoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    servicio_id: int
    nombre_material: str
    descripcion: Optional[str] = None
    cantidad: int
    unidad: Optional[str] = None
    precio_unitario: float
    subtotal: float
    fecha_registro: datetime

# =========================
# COBRO
# =========================
class SolicitudCobroResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    servicio_id: Optional[int] = None
    metodo_pago_id: Optional[int] = None

    subtotal: float
    descuento: float
    recargo: float
    total: float

    moneda: str

    porcentaje_comision: float
    comision_plataforma: float
    monto_taller: float

    metodo_pago: Optional[str] = None
    estado_pago: str
    detalle_cobro: Optional[str] = None
    referencia_pago: Optional[str] = None
    comprobante_url: Optional[str] = None

    fecha_generacion: datetime
    fecha_pago: Optional[datetime] = None
    fecha_actualizacion: datetime

# =========================
# RESPUESTA DEL SERVICIO
# =========================
class SolicitudServicioRealizadoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solicitud_id: int
    tecnico_id: Optional[int] = None
    descripcion_trabajo: str
    diagnostico: Optional[str] = None
    recomendaciones: Optional[str] = None
    observaciones: Optional[str] = None
    requiere_pago: bool
    costo_mano_obra: float
    total_materiales: float
    total_referencial: float
    fecha_registro: datetime
    fecha_actualizacion: datetime
    materiales: List[SolicitudMaterialUtilizadoResponse] = []
    cobro: Optional[SolicitudCobroResponse] = None


# =========================
# INPUTS EXISTENTES
# =========================
class SolicitudUpdateEstado(BaseModel):
    estado: str = Field(..., max_length=50)
    observacion: Optional[str] = None
    tiempo_estimado_min: Optional[int] = None


class SolicitudResponderPayload(BaseModel):
    observacion: Optional[str] = None


class SolicitudAsignarTecnicoPayload(BaseModel):
    tecnico_id: int
    observacion: Optional[str] = None
    tiempo_estimado_min: Optional[int] = None


class SolicitudActualizarAsignacionTecnicoPayload(BaseModel):
    estado: Optional[str] = None
    observacion: Optional[str] = None
    tiempo_estimado_min: Optional[int] = None
    activo: Optional[bool] = None


# =========================
# RESPONSES
# =========================
class SolicitudResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    vehiculo_id: int
    taller_id: Optional[int] = None
    tecnico_id: Optional[int] = None

    titulo: Optional[str] = None
    descripcion: Optional[str] = None

    latitud: float
    longitud: float
    direccion_referencia: Optional[str] = None

    tipo_problema_reportado: Optional[str] = None
    nivel_urgencia_reportado: Optional[str] = None

    clasificacion_ia: Optional[str] = None
    prioridad: Optional[str] = None
    resumen_ia: Optional[str] = None

    estado: str
    estado_asignacion: str

    tiempo_estimado_min: Optional[int] = None
    observaciones_taller: Optional[str] = None

    activo: bool
    fecha_reporte: datetime
    fecha_asignacion: Optional[datetime] = None
    fecha_cierre: Optional[datetime] = None
    fecha_actualizacion: datetime

    evidencias: List[EvidenciaSolicitudResponse] = []
    historial: List[HistorialSolicitudResponse] = []
    candidatas: List[SolicitudCandidataTallerResponse] = []
    asignacion: Optional[SolicitudAsignacionResponse] = None
    asignacion_tecnico: Optional[SolicitudAsignacionTecnicoResponse] = None
    metricas: Optional[SolicitudMetricaResponse] = None

    servicio_realizado: Optional[SolicitudServicioRealizadoResponse] = None
    cobro: Optional[SolicitudCobroResponse] = None


class SolicitudListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    vehiculo_id: int
    taller_id: Optional[int] = None
    tecnico_id: Optional[int] = None

    titulo: Optional[str] = None
    descripcion: Optional[str] = None

    latitud: float
    longitud: float
    direccion_referencia: Optional[str] = None

    tipo_problema_reportado: Optional[str] = None
    nivel_urgencia_reportado: Optional[str] = None
    clasificacion_ia: Optional[str] = None
    prioridad: Optional[str] = None
    resumen_ia: Optional[str] = None

    estado: str
    estado_asignacion: str

    tiempo_estimado_min: Optional[int] = None
    observaciones_taller: Optional[str] = None

    activo: bool
    fecha_reporte: datetime
    fecha_asignacion: Optional[datetime] = None
    fecha_cierre: Optional[datetime] = None
    fecha_actualizacion: datetime

    asignacion_tecnico: Optional[SolicitudAsignacionTecnicoResponse] = None
    servicio_realizado: Optional[SolicitudServicioRealizadoResponse] = None
    cobro: Optional[SolicitudCobroResponse] = None

class RegistrarPagoCobroData(BaseModel):
    metodo_pago_id: int
    referencia_pago: Optional[str] = None
    observacion: Optional[str] = None