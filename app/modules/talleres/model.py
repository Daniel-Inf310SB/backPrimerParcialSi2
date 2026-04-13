from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Float
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.database import Base

class Taller(Base):
    __tablename__ = "talleres"

    id = Column(Integer, primary_key=True, index=True)

    usuario_id = Column(Integer, ForeignKey("usuarios.id"), unique=True, nullable=False)

    nombre = Column(String(150), nullable=False)
    descripcion = Column(Text, nullable=True)

    # 🔥 UBICACIÓN COMPLETA
    direccion_taller = Column(String(255), nullable=True)  # ← NUEVO
    latitud = Column(Float, nullable=True)
    longitud = Column(Float, nullable=True)

    radio_cobertura_km = Column(Integer, default=10)
    capacidad_atencion = Column(Integer, default=1)

    disponible = Column(Boolean, default=True)
    activo = Column(Boolean, default=True)

    estado_aprobacion = Column(String(30), default="pendiente", nullable=False)

    comision_pct = Column(Integer, default=10)

    fecha_registro = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="taller")

    tecnicos = relationship(
        "Tecnico",
        back_populates="taller",
        cascade="all, delete-orphan"
    )

