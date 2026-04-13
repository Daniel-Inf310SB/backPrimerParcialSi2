from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.modules.vehiculos.model import Vehiculo, TipoVehiculo
from app.modules.vehiculos.schema import VehiculoCreate, VehiculoUpdate


def listar_tipos_vehiculo(db: Session):
    return (
        db.query(TipoVehiculo)
        .filter(TipoVehiculo.activo == True)
        .order_by(TipoVehiculo.nombre.asc())
        .all()
    )


def crear_vehiculo(db: Session, usuario_id: int, data: VehiculoCreate):
    tipo = db.query(TipoVehiculo).filter(
        TipoVehiculo.id == data.tipo_vehiculo_id,
        TipoVehiculo.activo == True
    ).first()

    if not tipo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El tipo de vehículo no existe o está inactivo."
        )

    placa_existente = db.query(Vehiculo).filter(
        Vehiculo.placa == data.placa
    ).first()

    if placa_existente:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un vehículo con esa placa."
        )

    vehiculo = Vehiculo(
        usuario_id=usuario_id,
        tipo_vehiculo_id=data.tipo_vehiculo_id,
        marca=data.marca.strip(),
        modelo=data.modelo.strip(),
        placa=data.placa.strip().upper(),
        color=data.color.strip() if data.color else None,
        anio=data.anio,
        activo=True,
    )

    db.add(vehiculo)
    db.commit()
    db.refresh(vehiculo)
    return vehiculo


def listar_mis_vehiculos(db: Session, usuario_id: int):
    return (
        db.query(Vehiculo)
        .options(joinedload(Vehiculo.tipo_vehiculo))
        .filter(Vehiculo.usuario_id == usuario_id)
        .order_by(Vehiculo.created_at.desc())
        .all()
    )


def obtener_mi_vehiculo(db: Session, usuario_id: int, vehiculo_id: int):
    vehiculo = (
        db.query(Vehiculo)
        .options(joinedload(Vehiculo.tipo_vehiculo))
        .filter(
            Vehiculo.id == vehiculo_id,
            Vehiculo.usuario_id == usuario_id
        )
        .first()
    )

    if not vehiculo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehículo no encontrado."
        )

    return vehiculo


def actualizar_mi_vehiculo(
    db: Session,
    usuario_id: int,
    vehiculo_id: int,
    data: VehiculoUpdate
):
    vehiculo = db.query(Vehiculo).filter(
        Vehiculo.id == vehiculo_id,
        Vehiculo.usuario_id == usuario_id
    ).first()

    if not vehiculo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehículo no encontrado."
        )

    if data.tipo_vehiculo_id is not None:
        tipo = db.query(TipoVehiculo).filter(
            TipoVehiculo.id == data.tipo_vehiculo_id,
            TipoVehiculo.activo == True
        ).first()

        if not tipo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El tipo de vehículo no existe o está inactivo."
            )
        vehiculo.tipo_vehiculo_id = data.tipo_vehiculo_id

    if data.placa is not None:
        nueva_placa = data.placa.strip().upper()

        placa_existente = db.query(Vehiculo).filter(
            Vehiculo.placa == nueva_placa,
            Vehiculo.id != vehiculo_id
        ).first()

        if placa_existente:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya existe otro vehículo con esa placa."
            )

        vehiculo.placa = nueva_placa

    if data.marca is not None:
        vehiculo.marca = data.marca.strip()

    if data.modelo is not None:
        vehiculo.modelo = data.modelo.strip()

    if data.color is not None:
        vehiculo.color = data.color.strip() if data.color else None

    if data.anio is not None:
        vehiculo.anio = data.anio

    if data.activo is not None:
        vehiculo.activo = data.activo

    db.commit()
    db.refresh(vehiculo)
    return vehiculo


def inactivar_mi_vehiculo(db: Session, usuario_id: int, vehiculo_id: int):
    vehiculo = db.query(Vehiculo).filter(
        Vehiculo.id == vehiculo_id,
        Vehiculo.usuario_id == usuario_id
    ).first()

    if not vehiculo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehículo no encontrado."
        )

    vehiculo.activo = False
    db.commit()
    db.refresh(vehiculo)
    return vehiculo


def eliminar_mi_vehiculo(db: Session, usuario_id: int, vehiculo_id: int):
    vehiculo = db.query(Vehiculo).filter(
        Vehiculo.id == vehiculo_id,
        Vehiculo.usuario_id == usuario_id
    ).first()

    if not vehiculo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vehículo no encontrado."
        )

    db.delete(vehiculo)
    db.commit()

    return {"message": "Vehículo eliminado correctamente."}