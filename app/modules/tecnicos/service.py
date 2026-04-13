from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.modules.tecnicos.model import Tecnico
from app.modules.talleres.model import Taller
from app.modules.usuarios.model import Usuario


def _get_taller_by_user(db: Session, usuario_actual: Usuario) -> Taller:
    taller = (
        db.query(Taller)
        .filter(Taller.usuario_id == usuario_actual.id)
        .first()
    )

    if not taller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró un taller asociado al usuario autenticado.",
        )

    return taller


def _get_tecnico_or_404(db: Session, tecnico_id: int) -> Tecnico:
    tecnico = (
        db.query(Tecnico)
        .options(joinedload(Tecnico.usuario), joinedload(Tecnico.taller))
        .filter(Tecnico.id == tecnico_id)
        .first()
    )

    if not tecnico:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Técnico no encontrado.",
        )

    return tecnico


def listar_tecnicos(db: Session):
    return (
        db.query(Tecnico)
        .options(joinedload(Tecnico.usuario), joinedload(Tecnico.taller))
        .order_by(Tecnico.id.asc())
        .all()
    )


def listar_tecnicos_de_mi_taller(
    db: Session,
    usuario_actual: Usuario,
):
    taller = _get_taller_by_user(db, usuario_actual)

    return (
        db.query(Tecnico)
        .options(joinedload(Tecnico.usuario))
        .filter(Tecnico.taller_id == taller.id)
        .order_by(Tecnico.id.asc())
        .all()
    )


def listar_tecnicos_por_taller(
    db: Session,
    taller_id: int,
):
    return (
        db.query(Tecnico)
        .options(joinedload(Tecnico.usuario))
        .filter(Tecnico.taller_id == taller_id)
        .order_by(Tecnico.id.asc())
        .all()
    )


def obtener_tecnico_por_id(
    db: Session,
    tecnico_id: int,
):
    return _get_tecnico_or_404(db, tecnico_id)


def obtener_usuario_de_tecnico(
    db: Session,
    tecnico_id: int,
):
    tecnico = _get_tecnico_or_404(db, tecnico_id)

    if not tecnico.usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El técnico no tiene un usuario asociado.",
        )

    return {
        "tecnico": tecnico,
        "usuario": tecnico.usuario,
    }


def obtener_mi_perfil_tecnico(
    db: Session,
    usuario_actual: Usuario,
):
    tecnico = (
        db.query(Tecnico)
        .options(joinedload(Tecnico.usuario), joinedload(Tecnico.taller))
        .filter(Tecnico.usuario_id == usuario_actual.id)
        .first()
    )

    if not tecnico:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró un perfil técnico asociado al usuario autenticado.",
        )

    return tecnico


def actualizar_tecnico(
    db: Session,
    tecnico_id: int,
    usuario_actual: Usuario,
    especialidad: str | None = None,
    observaciones: str | None = None,
    disponible: bool | None = None,
    activo: bool | None = None,
):
    taller = _get_taller_by_user(db, usuario_actual)
    tecnico = _get_tecnico_or_404(db, tecnico_id)

    if tecnico.taller_id != taller.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes actualizar un técnico que no pertenece a tu taller.",
        )

    if especialidad is not None:
        tecnico.especialidad = especialidad.strip() if especialidad else None

    if observaciones is not None:
        tecnico.observaciones = observaciones.strip() if observaciones else None

    if disponible is not None:
        tecnico.disponible = disponible

    if activo is not None:
        tecnico.activo = activo

    tecnico.fecha_actualizacion = datetime.utcnow()

    db.commit()
    db.refresh(tecnico)

    return tecnico


def actualizar_disponibilidad_tecnico(
    db: Session,
    tecnico_id: int,
    usuario_actual: Usuario,
    disponible: bool,
):
    taller = _get_taller_by_user(db, usuario_actual)
    tecnico = _get_tecnico_or_404(db, tecnico_id)

    if tecnico.taller_id != taller.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No puedes actualizar la disponibilidad de un técnico que no pertenece a tu taller.",
        )

    tecnico.disponible = disponible
    tecnico.fecha_actualizacion = datetime.utcnow()

    db.commit()
    db.refresh(tecnico)

    return tecnico


def actualizar_mi_ubicacion_tecnico(
    db: Session,
    usuario_actual: Usuario,
    latitud_actual: float,
    longitud_actual: float,
):
    tecnico = (
        db.query(Tecnico)
        .filter(Tecnico.usuario_id == usuario_actual.id)
        .first()
    )

    if not tecnico:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró un perfil técnico asociado al usuario autenticado.",
        )

    tecnico.latitud_actual = latitud_actual
    tecnico.longitud_actual = longitud_actual
    tecnico.fecha_ultima_ubicacion = datetime.utcnow()
    tecnico.fecha_actualizacion = datetime.utcnow()

    db.commit()
    db.refresh(tecnico)

    return tecnico