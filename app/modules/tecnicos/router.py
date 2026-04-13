from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.tecnicos.schema import (
    TecnicoResponse,
    TecnicoDetalleResponse,
    TecnicoUsuarioResponse,
    TecnicoUpdateRequest,
    TecnicoDisponibilidadUpdateRequest,
    TecnicoUbicacionUpdateRequest,
)
from app.modules.tecnicos.service import (
    listar_tecnicos,
    listar_tecnicos_de_mi_taller,
    listar_tecnicos_por_taller,
    obtener_tecnico_por_id,
    obtener_usuario_de_tecnico,
    obtener_mi_perfil_tecnico,
    actualizar_tecnico,
    actualizar_disponibilidad_tecnico,
    actualizar_mi_ubicacion_tecnico,
)

router = APIRouter(prefix="/tecnicos", tags=["Tecnicos"])


@router.get("/", response_model=list[TecnicoDetalleResponse])
def get_tecnicos(
    db: Session = Depends(get_db),
):
    return listar_tecnicos(db)


@router.get("/mi-taller", response_model=list[TecnicoDetalleResponse])
def get_tecnicos_de_mi_taller(
    db: Session = Depends(get_db),
    usuario_actual=Depends(get_current_user),
):
    return listar_tecnicos_de_mi_taller(
        db=db,
        usuario_actual=usuario_actual,
    )


@router.get("/taller/{taller_id}", response_model=list[TecnicoDetalleResponse])
def get_tecnicos_por_taller(
    taller_id: int,
    db: Session = Depends(get_db),
):
    return listar_tecnicos_por_taller(
        db=db,
        taller_id=taller_id,
    )


@router.get("/me", response_model=TecnicoDetalleResponse)
def get_mi_perfil_tecnico(
    db: Session = Depends(get_db),
    usuario_actual=Depends(get_current_user),
):
    return obtener_mi_perfil_tecnico(
        db=db,
        usuario_actual=usuario_actual,
    )


@router.get("/{tecnico_id}", response_model=TecnicoDetalleResponse)
def get_tecnico_by_id(
    tecnico_id: int,
    db: Session = Depends(get_db),
):
    return obtener_tecnico_por_id(
        db=db,
        tecnico_id=tecnico_id,
    )


@router.get("/{tecnico_id}/usuario", response_model=TecnicoUsuarioResponse)
def get_usuario_de_tecnico(
    tecnico_id: int,
    db: Session = Depends(get_db),
):
    return obtener_usuario_de_tecnico(
        db=db,
        tecnico_id=tecnico_id,
    )


@router.patch("/{tecnico_id}", response_model=TecnicoDetalleResponse)
def patch_tecnico(
    tecnico_id: int,
    payload: TecnicoUpdateRequest,
    db: Session = Depends(get_db),
    usuario_actual=Depends(get_current_user),
):
    return actualizar_tecnico(
        db=db,
        tecnico_id=tecnico_id,
        usuario_actual=usuario_actual,
        especialidad=payload.especialidad,
        observaciones=payload.observaciones,
        disponible=payload.disponible,
        activo=payload.activo,
    )


@router.patch("/{tecnico_id}/disponibilidad", response_model=TecnicoDetalleResponse)
def patch_disponibilidad_tecnico(
    tecnico_id: int,
    payload: TecnicoDisponibilidadUpdateRequest,
    db: Session = Depends(get_db),
    usuario_actual=Depends(get_current_user),
):
    return actualizar_disponibilidad_tecnico(
        db=db,
        tecnico_id=tecnico_id,
        usuario_actual=usuario_actual,
        disponible=payload.disponible,
    )


@router.patch("/me/ubicacion", response_model=TecnicoDetalleResponse)
def patch_mi_ubicacion_tecnico(
    payload: TecnicoUbicacionUpdateRequest,
    db: Session = Depends(get_db),
    usuario_actual=Depends(get_current_user),
):
    return actualizar_mi_ubicacion_tecnico(
        db=db,
        usuario_actual=usuario_actual,
        latitud_actual=payload.latitud_actual,
        longitud_actual=payload.longitud_actual,
    )