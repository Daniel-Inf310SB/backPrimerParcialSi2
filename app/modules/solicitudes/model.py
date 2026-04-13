from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    Float,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


# =========================
# 🚨 SOLICITUD / INCIDENTE
# =========================
class SolicitudEmergencia(Base):
    __tablename__ = "solicitudes_emergencia"

    id = Column(Integer, primary_key=True, index=True)

    # Quién reporta
    cliente_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    # Vehículo relacionado
    vehiculo_id = Column(Integer, ForeignKey("vehiculos.id"), nullable=False)

    # Asignación final
    taller_id = Column(Integer, ForeignKey("talleres.id"), nullable=True)

    # Información principal del incidente
    titulo = Column(String(150), nullable=True)
    descripcion = Column(Text, nullable=True)

    # Ubicación
    latitud = Column(Float, nullable=False)
    longitud = Column(Float, nullable=False)
    direccion_referencia = Column(String(255), nullable=True)

    # Clasificación manual / preliminar del cliente
    tipo_problema_reportado = Column(String(100), nullable=True)
    nivel_urgencia_reportado = Column(String(50), nullable=True)

    # Resultado del sistema / IA
    clasificacion_ia = Column(String(100), nullable=True)
    prioridad = Column(String(50), nullable=True)
    resumen_ia = Column(Text, nullable=True)

    # Estado del servicio
    estado = Column(String(50), nullable=False, default="pendiente")
    # pendiente, en_revision, aceptada, rechazada, en_proceso, pendiente_pago, atendido, cancelado

    # Estado del flujo de asignación
    estado_asignacion = Column(String(50), nullable=False, default="pendiente")
    # pendiente, buscando, notificada, asignada, sin_taller, cerrada

    # Atención
    tiempo_estimado_min = Column(Integer, nullable=True)
    observaciones_taller = Column(Text, nullable=True)

    # Fechas clave
    fecha_reporte = Column(DateTime, default=datetime.utcnow)
    fecha_asignacion = Column(DateTime, nullable=True)
    fecha_cierre = Column(DateTime, nullable=True)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Control
    activo = Column(Boolean, default=True)

    # Relaciones
    cliente = relationship("Usuario", foreign_keys=[cliente_id])
    vehiculo = relationship("Vehiculo")
    taller = relationship("Taller")

    evidencias = relationship(
        "EvidenciaSolicitud",
        back_populates="solicitud",
        cascade="all, delete-orphan",
    )

    historial = relationship(
        "HistorialSolicitud",
        back_populates="solicitud",
        cascade="all, delete-orphan",
    )

    candidatas = relationship(
        "SolicitudCandidataTaller",
        back_populates="solicitud",
        cascade="all, delete-orphan",
    )

    asignacion = relationship(
        "SolicitudAsignacion",
        back_populates="solicitud",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # 👇 vuelve a estar
    asignacion_tecnico = relationship(
        "SolicitudAsignacionTecnico",
        back_populates="solicitud",
        uselist=False,
        cascade="all, delete-orphan",
    )

    metricas = relationship(
        "SolicitudMetrica",
        back_populates="solicitud",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # 👇 detalle técnico realizado
    servicio_realizado = relationship(
        "SolicitudServicioRealizado",
        back_populates="solicitud",
        uselist=False,
        cascade="all, delete-orphan",
    )

    # 👇 cobro final
    cobro = relationship(
        "SolicitudCobro",
        back_populates="solicitud",
        uselist=False,
        cascade="all, delete-orphan",
    )


# =========================
# 🏪 CANDIDATOS DE ASIGNACIÓN
# =========================
class SolicitudCandidataTaller(Base):
    __tablename__ = "solicitud_candidata_taller"
    __table_args__ = (
        UniqueConstraint("solicitud_id", "taller_id", name="uq_solicitud_taller_candidata"),
    )

    id = Column(Integer, primary_key=True, index=True)

    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
    )
    taller_id = Column(
        Integer,
        ForeignKey("talleres.id"),
        nullable=False,
    )

    orden_prioridad = Column(Integer, nullable=False)
    distancia_km = Column(Float, nullable=True)

    radio_base_km = Column(Integer, nullable=True)
    radio_permitido_km = Column(Integer, nullable=True)

    fuera_radio_original = Column(Boolean, default=False)
    busqueda_expandida = Column(Boolean, default=False)

    estado = Column(String(50), nullable=False, default="pendiente")
    # pendiente, notificado, visto, aceptado, rechazado, expirado, descartado, asignado

    notificado = Column(Boolean, default=False)
    fecha_notificacion = Column(DateTime, nullable=True)
    fecha_respuesta = Column(DateTime, nullable=True)

    observacion_respuesta = Column(Text, nullable=True)

    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    solicitud = relationship("SolicitudEmergencia", back_populates="candidatas")
    taller = relationship("Taller")


# =========================
# ✅ ASIGNACIÓN FINAL
# =========================
class SolicitudAsignacion(Base):
    __tablename__ = "solicitud_asignaciones"

    id = Column(Integer, primary_key=True, index=True)

    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
        unique=True,
    )
    taller_id = Column(Integer, ForeignKey("talleres.id"), nullable=False)
    candidata_id = Column(
        Integer,
        ForeignKey("solicitud_candidata_taller.id"),
        nullable=True,
    )

    tipo_asignacion = Column(String(50), nullable=False, default="automatica")
    # automatica, reasignacion, manual

    estado = Column(String(50), nullable=False, default="activa")
    # activa, cancelada, finalizada

    distancia_km = Column(Float, nullable=True)
    tiempo_estimado_min = Column(Integer, nullable=True)

    observacion = Column(Text, nullable=True)

    fecha_asignacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    solicitud = relationship("SolicitudEmergencia", back_populates="asignacion")
    taller = relationship("Taller")
    candidata = relationship("SolicitudCandidataTaller")


# =========================
# 👨‍🔧 ASIGNACIÓN DE TÉCNICO
# =========================
class SolicitudAsignacionTecnico(Base):
    __tablename__ = "solicitud_asignaciones_tecnicos"

    id = Column(Integer, primary_key=True, index=True)

    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
        unique=True,
    )

    taller_id = Column(
        Integer,
        ForeignKey("talleres.id"),
        nullable=False,
    )

    tecnico_id = Column(
        Integer,
        ForeignKey("tecnicos.id"),
        nullable=False,
    )

    estado = Column(String(50), nullable=False, default="asignado")
    # asignado, en_camino, llego_al_cliente, en_diagnostico, en_reparacion, finalizado, cancelado

    observacion = Column(Text, nullable=True)
    tiempo_estimado_min = Column(Integer, nullable=True)

    fecha_asignacion = Column(DateTime, default=datetime.utcnow)
    fecha_salida = Column(DateTime, nullable=True)
    fecha_llegada = Column(DateTime, nullable=True)
    fecha_inicio_diagnostico = Column(DateTime, nullable=True)
    fecha_inicio_reparacion = Column(DateTime, nullable=True)
    fecha_fin = Column(DateTime, nullable=True)

    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    activo = Column(Boolean, default=True)

    solicitud = relationship(
        "SolicitudEmergencia",
        back_populates="asignacion_tecnico",
    )
    taller = relationship("Taller")
    tecnico = relationship(
        "Tecnico",
        back_populates="asignaciones",
    )


# =========================
# 📊 MÉTRICAS DE SOLICITUD
# =========================
class SolicitudMetrica(Base):
    __tablename__ = "solicitud_metricas"

    id = Column(Integer, primary_key=True, index=True)

    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
        unique=True,
    )

    cantidad_candidatos = Column(Integer, default=0)
    cantidad_notificados = Column(Integer, default=0)

    distancia_taller_asignado_km = Column(Float, nullable=True)
    tiempo_estimado_llegada_min = Column(Integer, nullable=True)

    tiempo_busqueda_ms = Column(Integer, nullable=True)
    tiempo_hasta_primer_contacto_seg = Column(Integer, nullable=True)
    tiempo_hasta_asignacion_seg = Column(Integer, nullable=True)
    tiempo_total_atencion_seg = Column(Integer, nullable=True)

    hubo_busqueda_expandida = Column(Boolean, default=False)

    fecha_primer_contacto = Column(DateTime, nullable=True)
    fecha_asignacion = Column(DateTime, nullable=True)
    fecha_inicio_servicio = Column(DateTime, nullable=True)
    fecha_fin_servicio = Column(DateTime, nullable=True)

    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    solicitud = relationship("SolicitudEmergencia", back_populates="metricas")


# =========================
# 📎 EVIDENCIAS DE SOLICITUD
# =========================
class EvidenciaSolicitud(Base):
    __tablename__ = "evidencias_solicitud"

    id = Column(Integer, primary_key=True, index=True)
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
    )

    tipo = Column(String(30), nullable=False)
    # imagen, audio, texto

    url_archivo = Column(String(500), nullable=True)
    public_id = Column(String(255), nullable=True)
    nombre_archivo = Column(String(255), nullable=True)
    mime_type = Column(String(100), nullable=True)

    contenido_texto = Column(Text, nullable=True)
    transcripcion_audio = Column(Text, nullable=True)

    resultado_analisis = Column(Text, nullable=True)

    orden = Column(Integer, default=1)
    activo = Column(Boolean, default=True)
    fecha_subida = Column(DateTime, default=datetime.utcnow)

    solicitud = relationship(
        "SolicitudEmergencia",
        back_populates="evidencias",
    )


# =========================
# 🕓 HISTORIAL DE SOLICITUD
# =========================
class HistorialSolicitud(Base):
    __tablename__ = "historial_solicitud"

    id = Column(Integer, primary_key=True, index=True)
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
    )

    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=True)

    estado_anterior = Column(String(50), nullable=True)
    estado_nuevo = Column(String(50), nullable=False)

    accion = Column(String(100), nullable=True)
    observacion = Column(Text, nullable=True)

    fecha = Column(DateTime, default=datetime.utcnow)

    solicitud = relationship(
        "SolicitudEmergencia",
        back_populates="historial",
    )

    usuario = relationship("Usuario")


# =========================
# 🔧 SERVICIO REALIZADO
# =========================
class SolicitudServicioRealizado(Base):
    __tablename__ = "solicitud_servicios_realizados"

    id = Column(Integer, primary_key=True, index=True)

    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
        unique=True,
    )

    tecnico_id = Column(
        Integer,
        ForeignKey("tecnicos.id"),
        nullable=True,
    )

    descripcion_trabajo = Column(Text, nullable=False)
    diagnostico = Column(Text, nullable=True)
    recomendaciones = Column(Text, nullable=True)
    observaciones = Column(Text, nullable=True)

    requiere_pago = Column(Boolean, default=True)

    costo_mano_obra = Column(Float, default=0)
    total_materiales = Column(Float, default=0)
    total_referencial = Column(Float, default=0)

    fecha_registro = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    solicitud = relationship(
        "SolicitudEmergencia",
        back_populates="servicio_realizado",
    )
    tecnico = relationship("Tecnico")

    materiales = relationship(
        "SolicitudMaterialUtilizado",
        back_populates="servicio",
        cascade="all, delete-orphan",
    )

    cobro = relationship(
        "SolicitudCobro",
        back_populates="servicio",
        uselist=False,
    )


# =========================
# 🧰 MATERIALES UTILIZADOS
# =========================
class SolicitudMaterialUtilizado(Base):
    __tablename__ = "solicitud_materiales_utilizados"

    id = Column(Integer, primary_key=True, index=True)

    servicio_id = Column(
        Integer,
        ForeignKey("solicitud_servicios_realizados.id"),
        nullable=False,
    )

    nombre_material = Column(String(150), nullable=False)
    descripcion = Column(Text, nullable=True)

    cantidad = Column(Integer, default=1)
    unidad = Column(String(50), nullable=True)

    precio_unitario = Column(Float, nullable=False, default=0)
    subtotal = Column(Float, nullable=False, default=0)

    fecha_registro = Column(DateTime, default=datetime.utcnow)

    servicio = relationship(
        "SolicitudServicioRealizado",
        back_populates="materiales",
    )

from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Text,
    Float,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


# =========================
# 💳 COBRO DE SOLICITUD
# =========================
class SolicitudCobro(Base):
    __tablename__ = "solicitud_cobros"

    id = Column(Integer, primary_key=True, index=True)

    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=False,
        unique=True,
    )

    servicio_id = Column(
        Integer,
        ForeignKey("solicitud_servicios_realizados.id"),
        nullable=True,
        unique=True,
    )

    metodo_pago_id = Column(
        Integer,
        ForeignKey("metodos_pago.id"),
        nullable=True,
    )

    # =========================
    # MONTOS BASE DEL COBRO
    # =========================
    subtotal = Column(Float, default=0)
    descuento = Column(Float, default=0)
    recargo = Column(Float, default=0)
    total = Column(Float, nullable=False, default=0)
    # total = lo que paga el cliente

    moneda = Column(String(10), default="BOB")

    # =========================
    # COMISIÓN / LIQUIDACIÓN
    # =========================
    porcentaje_comision = Column(Float, default=10.0)
    comision_plataforma = Column(Float, default=0)
    monto_taller = Column(Float, default=0)
    # monto_taller = total - comision_plataforma

    # =========================
    # DATOS DE PAGO
    # =========================
    # Puedes mantenerlo por compatibilidad / lectura rápida
    metodo_pago = Column(String(50), nullable=True)

    estado_pago = Column(String(30), default="pendiente")
    # pendiente, pagado, rechazado, anulado

    detalle_cobro = Column(Text, nullable=True)
    referencia_pago = Column(String(150), nullable=True)
    comprobante_url = Column(String(500), nullable=True)

    fecha_generacion = Column(DateTime, default=datetime.utcnow)
    fecha_pago = Column(DateTime, nullable=True)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # =========================
    # RELACIONES
    # =========================
    solicitud = relationship(
        "SolicitudEmergencia",
        back_populates="cobro",
    )

    servicio = relationship(
        "SolicitudServicioRealizado",
        back_populates="cobro",
    )

    metodo_pago_rel = relationship(
        "MetodoPago",
        back_populates="cobros",
    )

    transacciones = relationship(
        "PagoTransaccion",
        back_populates="cobro",
        cascade="all, delete-orphan",
    )

    historial = relationship(
        "PagoHistorial",
        back_populates="cobro",
        cascade="all, delete-orphan",
    )

    comprobantes = relationship(
        "PagoComprobante",
        back_populates="cobro",
        cascade="all, delete-orphan",
    )