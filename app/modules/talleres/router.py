from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.usuarios.model import Usuario
from app.modules.talleres.schema import (
    RegisterTallerResponse,
    TallerProfileResponse,
    TallerUpdate,
)
from app.modules.talleres.service import (
    registrar_taller,
    obtener_mi_taller,
    actualizar_mi_taller,
)

router = APIRouter(prefix="/talleres", tags=["Talleres"])


@router.post(
    "/registro",
    response_model=RegisterTallerResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar usuario con rol Taller y crear su taller",
)
async def registrar_taller_route(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),

    nombres: Optional[str] = Form(None),
    apellidos: Optional[str] = Form(None),
    celular: Optional[str] = Form(None),
    ci: Optional[str] = Form(None),
    direccion: Optional[str] = Form(None),  # dirección del usuario

    nombre_taller: str = Form(...),
    descripcion_taller: Optional[str] = Form(None),
    direccion_taller: Optional[str] = Form(None),  # NUEVO

    latitud: Optional[float] = Form(None),
    longitud: Optional[float] = Form(None),

    radio_cobertura_km: int = Form(10),
    capacidad_atencion: int = Form(1),

    foto_perfil: UploadFile | None = File(None),

    db: Session = Depends(get_db),
):
    return await registrar_taller(
        db=db,
        username=username,
        email=email,
        password=password,
        confirm_password=confirm_password,
        nombres=nombres,
        apellidos=apellidos,
        celular=celular,
        ci=ci,
        direccion=direccion,
        nombre_taller=nombre_taller,
        descripcion_taller=descripcion_taller,
        direccion_taller=direccion_taller,  # NUEVO
        latitud=latitud,
        longitud=longitud,
        radio_cobertura_km=radio_cobertura_km,
        capacidad_atencion=capacidad_atencion,
        foto_perfil=foto_perfil,
    )


@router.get(
    "/mi-perfil",
    response_model=TallerProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener el perfil del taller autenticado",
)
def obtener_mi_taller_route(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_mi_taller(db, current_user)


@router.patch(
    "/mi-perfil",
    response_model=TallerProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar datos editables del taller autenticado",
)
def actualizar_mi_taller_route(
    payload: TallerUpdate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return actualizar_mi_taller(db, current_user, payload)