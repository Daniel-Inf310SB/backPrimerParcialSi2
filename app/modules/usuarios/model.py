from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.database import Base


# =========================
# 👤 USUARIO
# =========================
class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)

    nombres = Column(String(100), nullable=True)
    apellidos = Column(String(100), nullable=True)
    celular = Column(String(30), nullable=True)
    ci = Column(String(30), nullable=True)
    direccion = Column(String(255), nullable=True)

    foto_perfil = Column(String(500), nullable=True)  # URL de Cloudinary

    activo = Column(Boolean, default=True)
    email_verificado = Column(Boolean, default=False)

    fecha_registro = Column(DateTime, default=datetime.utcnow)
    ultimo_acceso = Column(DateTime, nullable=True)

    # Relaciones
    roles = relationship(
        "UsuarioRol",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )
    bitacoras = relationship(
        "Bitacora",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )
    notificaciones = relationship(
        "Notificacion",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )
    push_tokens = relationship(
        "UsuarioPushToken",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )
    codigos_verificacion = relationship(
        "CodigoVerificacion",
        back_populates="usuario",
        cascade="all, delete-orphan"
    )
    vehiculos = relationship(
        "Vehiculo",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )
    taller = relationship(
        "Taller",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan"
    )
    tecnico = relationship(
        "Tecnico",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan"
    )
    pagos_transacciones = relationship(
        "PagoTransaccion",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )

    pagos_historial = relationship(
        "PagoHistorial",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )

    pagos_comprobantes = relationship(
        "PagoComprobante",
        back_populates="usuario",
        cascade="all, delete-orphan",
    )


# =========================
# 🛡️ ROL
# =========================
class Rol(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False)
    descripcion = Column(String(255), nullable=True)
    activo = Column(Boolean, default=True)

    # Relaciones
    usuarios = relationship(
        "UsuarioRol",
        back_populates="rol",
        cascade="all, delete-orphan"
    )
    permisos = relationship(
        "RolPermiso",
        back_populates="rol",
        cascade="all, delete-orphan"
    )


# =========================
# 🔐 PERMISO
# =========================
class Permiso(Base):
    __tablename__ = "permisos"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), nullable=False)
    codigo = Column(String(100), unique=True, nullable=False)
    descripcion = Column(String(255), nullable=True)
    modulo = Column(String(100), nullable=True)  # usuarios, solicitudes, talleres, etc.
    activo = Column(Boolean, default=True)

    # Relaciones
    roles = relationship(
        "RolPermiso",
        back_populates="permiso",
        cascade="all, delete-orphan"
    )


# =========================
# 🔗 USUARIO - ROL
# =========================
class UsuarioRol(Base):
    __tablename__ = "usuario_roles"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    rol_id = Column(Integer, ForeignKey("roles.id"), nullable=False)

    fecha_asignacion = Column(DateTime, default=datetime.utcnow)

    # Relaciones
    usuario = relationship("Usuario", back_populates="roles")
    rol = relationship("Rol", back_populates="usuarios")



# =========================
# 🔗 ROL - PERMISO
# =========================
class RolPermiso(Base):
    __tablename__ = "rol_permisos"

    id = Column(Integer, primary_key=True, index=True)
    rol_id = Column(Integer, ForeignKey("roles.id"), nullable=False)
    permiso_id = Column(Integer, ForeignKey("permisos.id"), nullable=False)

    # Relaciones
    rol = relationship("Rol", back_populates="permisos")
    permiso = relationship("Permiso", back_populates="roles")


# =========================
# 📜 BITÁCORA
# =========================
class Bitacora(Base):
    __tablename__ = "bitacoras"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    accion = Column(String(100), nullable=True)
    modulo = Column(String(100), nullable=True)
    descripcion = Column(Text, nullable=True)

    metodo_http = Column(String(20), nullable=True)
    ruta = Column(String(255), nullable=True)
    ip = Column(String(50), nullable=True)

    estado = Column(String(50), nullable=True)  # exito / error
    fecha = Column(DateTime, default=datetime.utcnow)

    # Relaciones
    usuario = relationship("Usuario", back_populates="bitacoras")


# =========================
# 🔔 NOTIFICACIÓN
# =========================
class Notificacion(Base):
    __tablename__ = "notificaciones"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    # referencia principal al flujo
    solicitud_id = Column(
        Integer,
        ForeignKey("solicitudes_emergencia.id"),
        nullable=True
    )

    titulo = Column(String(150), nullable=False)
    mensaje = Column(Text, nullable=False)
    tipo = Column(String(50), nullable=True)  # sistema, solicitud, pago, verificacion, etc.
    canal = Column(String(30), nullable=True)  # mobile_push, web_push, in_app
    data_json = Column(Text, nullable=True)    # opcional para payload extra

    leida = Column(Boolean, default=False)
    enviada = Column(Boolean, default=True)

    fecha_envio = Column(DateTime, default=datetime.utcnow)
    fecha_lectura = Column(DateTime, nullable=True)

    # Relaciones
    usuario = relationship("Usuario", back_populates="notificaciones")
    solicitud = relationship("SolicitudEmergencia")


# =========================
# 📲 TOKEN PUSH / FCM
# =========================
class UsuarioPushToken(Base):
    __tablename__ = "usuarios_push_tokens"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    token = Column(Text, nullable=False, unique=True)
    plataforma = Column(String(20), nullable=False)   # mobile, web
    proveedor = Column(String(20), default="fcm")     # fcm
    user_agent = Column(String(255), nullable=True)

    activo = Column(Boolean, default=True)

    fecha_registro = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )
    ultimo_uso = Column(DateTime, nullable=True)

    # Relaciones
    usuario = relationship("Usuario", back_populates="push_tokens")


# =========================
# ✅ CÓDIGO DE VERIFICACIÓN
# =========================
class CodigoVerificacion(Base):
    __tablename__ = "codigos_verificacion"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)

    codigo = Column(String(20), nullable=False)
    tipo = Column(String(50), default="registro")  # registro / recuperacion
    usado = Column(Boolean, default=False)

    fecha_creacion = Column(DateTime, default=datetime.utcnow)
    fecha_expiracion = Column(DateTime, nullable=False)

    # Relaciones
    usuario = relationship("Usuario", back_populates="codigos_verificacion")