from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.modules.pagos.model import MetodoPago
from app.modules.pagos.schema import MetodoPagoCreate, MetodoPagoUpdate


# =========================
# 💳 MÉTODOS DE PAGO
# =========================
def crear_metodo_pago(db: Session, payload: MetodoPagoCreate) -> MetodoPago:
    existente_codigo = (
        db.query(MetodoPago)
        .filter(MetodoPago.codigo == payload.codigo.strip().lower())
        .first()
    )
    if existente_codigo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un método de pago con ese código.",
        )

    existente_nombre = (
        db.query(MetodoPago)
        .filter(MetodoPago.nombre == payload.nombre.strip())
        .first()
    )
    if existente_nombre:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe un método de pago con ese nombre.",
        )

    metodo = MetodoPago(
        nombre=payload.nombre.strip(),
        codigo=payload.codigo.strip().lower(),
        descripcion=payload.descripcion.strip() if payload.descripcion else None,
        proveedor=payload.proveedor.strip().lower() if payload.proveedor else None,
        requiere_pasarela=payload.requiere_pasarela,
        activo=payload.activo,
    )

    db.add(metodo)
    db.commit()
    db.refresh(metodo)
    return metodo


def listar_metodos_pago(db: Session, solo_activos: bool = False):
    query = db.query(MetodoPago)

    if solo_activos:
        query = query.filter(MetodoPago.activo == True)

    return query.order_by(MetodoPago.id.asc()).all()


def obtener_metodo_pago_por_id(db: Session, metodo_id: int) -> MetodoPago:
    metodo = db.query(MetodoPago).filter(MetodoPago.id == metodo_id).first()

    if not metodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Método de pago no encontrado.",
        )

    return metodo


def actualizar_metodo_pago(
    db: Session,
    metodo_id: int,
    payload: MetodoPagoUpdate,
) -> MetodoPago:
    metodo = obtener_metodo_pago_por_id(db, metodo_id)

    if payload.codigo is not None:
        nuevo_codigo = payload.codigo.strip().lower()
        existente_codigo = (
            db.query(MetodoPago)
            .filter(
                MetodoPago.codigo == nuevo_codigo,
                MetodoPago.id != metodo_id,
            )
            .first()
        )
        if existente_codigo:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya existe otro método de pago con ese código.",
            )
        metodo.codigo = nuevo_codigo

    if payload.nombre is not None:
        nuevo_nombre = payload.nombre.strip()
        existente_nombre = (
            db.query(MetodoPago)
            .filter(
                MetodoPago.nombre == nuevo_nombre,
                MetodoPago.id != metodo_id,
            )
            .first()
        )
        if existente_nombre:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ya existe otro método de pago con ese nombre.",
            )
        metodo.nombre = nuevo_nombre

    if payload.descripcion is not None:
        metodo.descripcion = payload.descripcion.strip() if payload.descripcion else None

    if payload.proveedor is not None:
        metodo.proveedor = payload.proveedor.strip().lower() if payload.proveedor else None

    if payload.requiere_pasarela is not None:
        metodo.requiere_pasarela = payload.requiere_pasarela

    if payload.activo is not None:
        metodo.activo = payload.activo

    db.commit()
    db.refresh(metodo)
    return metodo


def eliminar_metodo_pago(db: Session, metodo_id: int):
    metodo = obtener_metodo_pago_por_id(db, metodo_id)

    db.delete(metodo)
    db.commit()

    return {"detail": "Método de pago eliminado correctamente."}


def desactivar_metodo_pago(db: Session, metodo_id: int) -> MetodoPago:
    metodo = obtener_metodo_pago_por_id(db, metodo_id)
    metodo.activo = False
    db.commit()
    db.refresh(metodo)
    return metodo