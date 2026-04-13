from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

from app.db.database import Base


class TipoVehiculo(Base):
    __tablename__ = "tipos_vehiculo"

    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(100), unique=True, nullable=False, index=True)
    descripcion = Column(String(255), nullable=True)
    activo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    vehiculos = relationship(
        "Vehiculo",
        back_populates="tipo_vehiculo",
        cascade="all, delete",
    )

    def __repr__(self):
        return f"<TipoVehiculo(id={self.id}, nombre='{self.nombre}')>"


class Vehiculo(Base):
    __tablename__ = "vehiculos"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False, index=True)
    tipo_vehiculo_id = Column(
        Integer,
        ForeignKey("tipos_vehiculo.id"),
        nullable=False,
        index=True,
    )

    marca = Column(String(100), nullable=False)
    modelo = Column(String(100), nullable=False)
    placa = Column(String(20), unique=True, nullable=False, index=True)
    color = Column(String(50), nullable=True)
    anio = Column(Integer, nullable=True)
    activo = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )

    usuario = relationship(
        "Usuario",
        back_populates="vehiculos",
    )

    tipo_vehiculo = relationship(
        "TipoVehiculo",
        back_populates="vehiculos",
    )

    def __repr__(self):
        return (
            f"<Vehiculo(id={self.id}, placa='{self.placa}', "
            f"marca='{self.marca}', modelo='{self.modelo}')>"
        )