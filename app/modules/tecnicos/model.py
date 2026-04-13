from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Float,
    Text,
)
from sqlalchemy.orm import relationship

from app.db.database import Base


class Tecnico(Base):
    __tablename__ = "tecnicos"

    id = Column(Integer, primary_key=True, index=True)

    usuario_id = Column(
        Integer,
        ForeignKey("usuarios.id"),
        unique=True,
        nullable=False,
    )

    taller_id = Column(
        Integer,
        ForeignKey("talleres.id"),
        nullable=False,
    )

    codigo_tecnico = Column(String(30), unique=True, nullable=True)
    especialidad = Column(String(100), nullable=True)
    observaciones = Column(Text, nullable=True)

    disponible = Column(Boolean, default=True)
    activo = Column(Boolean, default=True)

    latitud_actual = Column(Float, nullable=True)
    longitud_actual = Column(Float, nullable=True)
    fecha_ultima_ubicacion = Column(DateTime, nullable=True)

    fecha_registro = Column(DateTime, default=datetime.utcnow)
    fecha_actualizacion = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    usuario = relationship("Usuario", back_populates="tecnico")
    taller = relationship("Taller", back_populates="tecnicos")

    asignaciones = relationship(
        "SolicitudAsignacionTecnico",
        back_populates="tecnico",
        cascade="all, delete-orphan",
    )