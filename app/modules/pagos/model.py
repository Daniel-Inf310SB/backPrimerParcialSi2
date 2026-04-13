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
)
from sqlalchemy.orm import relationship

from app.db.database import Base


# =========================
# 💳 MÉTODO DE PAGO
# =========================
class MetodoPago(Base):
    __tablename__ = "metodos_pago"

    id = Column(Integer, primary_key=True, index=True)

    nombre = Column(String(100), nullable=False, unique=True)
    codigo = Column(String(50), nullable=False, unique=True)
    descripcion = Column(Text, nullable=True)

    proveedor = Column(String(50), nullable=True)  # stripe, qr, efectivo, transferencia
    requiere_pasarela = Column(Boolean, default=False)
    activo = Column(Boolean, default=True)

    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relaciones
    cobros = relationship(
        "SolicitudCobro",
        back_populates="metodo_pago_rel",
    )

    transacciones = relationship(
        "PagoTransaccion",
        back_populates="metodo_pago",
    )


# =========================
# 💸 TRANSACCIÓN DE PAGO
# =========================
class PagoTransaccion(Base):
    __tablename__ = "pagos_transacciones"

    id = Column(Integer, primary_key=True, index=True)

    cobro_id = Column(
        Integer,
        ForeignKey("solicitud_cobros.id"),
        nullable=False,
    )

    metodo_pago_id = Column(
        Integer,
        ForeignKey("metodos_pago.id"),
        nullable=True,
    )

    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        nullable=True,
    )

    proveedor = Column(String(50), nullable=True)  # stripe, qr, manual
    tipo = Column(String(30), nullable=False, default="pago")
    # pago, reintento, confirmacion, webhook, reverso

    monto = Column(Float, nullable=False, default=0)
    moneda = Column(String(10), default="BOB")

    estado = Column(String(30), nullable=False, default="pendiente")
    # pendiente, procesando, exitoso, fallido, cancelado, reembolsado

    payment_intent_id = Column(String(150), nullable=True)
    charge_id = Column(String(150), nullable=True)
    checkout_session_id = Column(String(150), nullable=True)

    referencia_externa = Column(String(150), nullable=True)
    codigo_respuesta = Column(String(100), nullable=True)
    mensaje_respuesta = Column(Text, nullable=True)

    request_payload = Column(Text, nullable=True)
    response_payload = Column(Text, nullable=True)

    confirmada = Column(Boolean, default=False)
    fecha_confirmacion = Column(DateTime, nullable=True)

    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relaciones
    cobro = relationship(
        "SolicitudCobro",
        back_populates="transacciones",
    )

    metodo_pago = relationship(
        "MetodoPago",
        back_populates="transacciones",
    )

    usuario = relationship(
        "Usuario",
        back_populates="pagos_transacciones",
    )


# =========================
# 🕓 HISTORIAL DE PAGO
# =========================
class PagoHistorial(Base):
    __tablename__ = "pagos_historial"

    id = Column(Integer, primary_key=True, index=True)

    cobro_id = Column(
        Integer,
        ForeignKey("solicitud_cobros.id"),
        nullable=False,
    )

    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        nullable=True,
    )

    estado_anterior = Column(String(30), nullable=True)
    estado_nuevo = Column(String(30), nullable=False)

    accion = Column(String(100), nullable=True)
    observacion = Column(Text, nullable=True)

    referencia_externa = Column(String(150), nullable=True)

    fecha = Column(DateTime, default=datetime.utcnow)

    # Relaciones
    cobro = relationship(
        "SolicitudCobro",
        back_populates="historial",
    )

    usuario = relationship(
        "Usuario",
        back_populates="pagos_historial",
    )


# =========================
# 🧾 COMPROBANTE DE PAGO
# =========================
class PagoComprobante(Base):
    __tablename__ = "pagos_comprobantes"

    id = Column(Integer, primary_key=True, index=True)

    cobro_id = Column(
        Integer,
        ForeignKey("solicitud_cobros.id"),
        nullable=False,
    )

    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        nullable=True,
    )

    tipo = Column(String(30), nullable=False, default="comprobante")
    # comprobante, voucher, factura, recibo, captura

    url_archivo = Column(String(500), nullable=False)
    public_id = Column(String(255), nullable=True)
    nombre_archivo = Column(String(255), nullable=True)
    mime_type = Column(String(100), nullable=True)

    descripcion = Column(Text, nullable=True)
    activo = Column(Boolean, default=True)

    fecha_subida = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    # Relaciones
    cobro = relationship(
        "SolicitudCobro",
        back_populates="comprobantes",
    )

    usuario = relationship(
        "Usuario",
        back_populates="pagos_comprobantes",
    )