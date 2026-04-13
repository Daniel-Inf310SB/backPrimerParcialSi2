from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.pagos.schema import (
    MetodoPagoCreate,
    MetodoPagoOut,
    MetodoPagoUpdate,
)
from app.modules.pagos.service import (
    crear_metodo_pago,
    listar_metodos_pago,
    obtener_metodo_pago_por_id,
    actualizar_metodo_pago,
    eliminar_metodo_pago,
    desactivar_metodo_pago,
)

router = APIRouter(prefix="/metodos-pago", tags=["Métodos de Pago"])


# =========================
# CLIENTE / GENERAL
# =========================
@router.get("/disponibles", response_model=List[MetodoPagoOut])
def listar_metodos_disponibles(
    db: Session = Depends(get_db),
):
    return listar_metodos_pago(db=db, solo_activos=True)


# =========================
# ADMIN
# =========================
@router.get("/", response_model=List[MetodoPagoOut])
def listar_todos_los_metodos(
    solo_activos: bool = Query(False),
    db: Session = Depends(get_db),
):
    return listar_metodos_pago(db=db, solo_activos=solo_activos)


@router.get("/{metodo_id}", response_model=MetodoPagoOut)
def obtener_metodo(
    metodo_id: int,
    db: Session = Depends(get_db),
):
    return obtener_metodo_pago_por_id(db=db, metodo_id=metodo_id)


@router.post("/", response_model=MetodoPagoOut, status_code=201)
def crear_metodo(
    payload: MetodoPagoCreate,
    db: Session = Depends(get_db),
):
    return crear_metodo_pago(db=db, payload=payload)


@router.put("/{metodo_id}", response_model=MetodoPagoOut)
def actualizar_metodo(
    metodo_id: int,
    payload: MetodoPagoUpdate,
    db: Session = Depends(get_db),
):
    return actualizar_metodo_pago(
        db=db,
        metodo_id=metodo_id,
        payload=payload,
    )


@router.patch("/{metodo_id}/desactivar", response_model=MetodoPagoOut)
def desactivar_metodo(
    metodo_id: int,
    db: Session = Depends(get_db),
):
    return desactivar_metodo_pago(db=db, metodo_id=metodo_id)


@router.delete("/{metodo_id}")
def eliminar_metodo(
    metodo_id: int,
    db: Session = Depends(get_db),
):
    return eliminar_metodo_pago(db=db, metodo_id=metodo_id)