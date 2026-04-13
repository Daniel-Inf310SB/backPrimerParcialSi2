from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.usuarios.model import Usuario
from app.modules.vehiculos.schema import (
    TipoVehiculoResponse,
    VehiculoCreate,
    VehiculoResponse,
    VehiculoDetalleResponse,
    VehiculoUpdate,
)
from app.modules.vehiculos.service import (
    listar_tipos_vehiculo,
    crear_vehiculo,
    listar_mis_vehiculos,
    obtener_mi_vehiculo,
    actualizar_mi_vehiculo,
    inactivar_mi_vehiculo,
    eliminar_mi_vehiculo,
)

router = APIRouter()


@router.get(
    "/tipos/listar",
    response_model=List[TipoVehiculoResponse],
    summary="Listar tipos de vehículo"
)
def get_tipos_vehiculo(db: Session = Depends(get_db)):
    return listar_tipos_vehiculo(db)


@router.post(
    "",
    response_model=VehiculoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar vehículo"
)
def post_vehiculo(
    data: VehiculoCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return crear_vehiculo(db, current_user.id, data)


@router.get(
    "/mis-vehiculos",
    response_model=List[VehiculoDetalleResponse],
    summary="Obtener mis vehículos"
)
def get_mis_vehiculos(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return listar_mis_vehiculos(db, current_user.id)


@router.get(
    "/{vehiculo_id}",
    response_model=VehiculoDetalleResponse,
    summary="Obtener detalle de mi vehículo"
)
def get_mi_vehiculo(
    vehiculo_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_mi_vehiculo(db, current_user.id, vehiculo_id)


@router.put(
    "/{vehiculo_id}",
    response_model=VehiculoResponse,
    summary="Actualizar vehículo"
)
def put_mi_vehiculo(
    vehiculo_id: int,
    data: VehiculoUpdate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return actualizar_mi_vehiculo(db, current_user.id, vehiculo_id, data)


@router.patch(
    "/{vehiculo_id}/inactivar",
    response_model=VehiculoResponse,
    summary="Inactivar vehículo"
)
def patch_inactivar_mi_vehiculo(
    vehiculo_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return inactivar_mi_vehiculo(db, current_user.id, vehiculo_id)


@router.delete(
    "/{vehiculo_id}",
    summary="Eliminar vehículo"
)
def delete_mi_vehiculo(
    vehiculo_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return eliminar_mi_vehiculo(db, current_user.id, vehiculo_id)