import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.modules.auth.utils import (
    generar_codigo_verificacion,
    generar_sugerencias_username,
)
from app.modules.usuarios.model import Usuario, Rol, UsuarioRol, CodigoVerificacion
from app.modules.talleres.model import Taller
from app.modules.talleres.schema import (
    RegisterTallerResponse,
    TallerProfileResponse,
    TallerUpdate,
)
from app.services.cloudinary_service import upload_image_to_cloudinary
from app.services.email_service import EmailService


async def registrar_taller(
    db: Session,
    username: str,
    email: str,
    password: str,
    confirm_password: str,
    nombres: Optional[str],
    apellidos: Optional[str],
    celular: Optional[str],
    ci: Optional[str],
    direccion: Optional[str],
    nombre_taller: str,
    descripcion_taller: Optional[str],
    direccion_taller: Optional[str],  # NUEVO
    latitud: Optional[float],
    longitud: Optional[float],
    radio_cobertura_km: int,
    capacidad_atencion: int,
    foto_perfil: UploadFile | None = None,
) -> RegisterTallerResponse:
    username = username.strip().lower()
    email = email.strip().lower()

    nombres = nombres.strip() if nombres else None
    apellidos = apellidos.strip() if apellidos else None
    celular = celular.strip() if celular else None
    ci = ci.strip() if ci else None
    direccion = direccion.strip() if direccion else None

    nombre_taller = nombre_taller.strip()
    descripcion_taller = descripcion_taller.strip() if descripcion_taller else None
    direccion_taller = direccion_taller.strip() if direccion_taller else None

    if not username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El username es obligatorio",
        )

    if " " in username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El username no debe contener espacios",
        )

    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email es obligatorio",
        )

    if not nombre_taller:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El nombre del taller es obligatorio",
        )

    if len(password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña no puede superar 72 bytes",
        )

    if password != confirm_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Las contraseñas no coinciden",
        )

    existe_email = db.query(Usuario).filter(Usuario.email == email).first()
    if existe_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El email ya está registrado",
        )

    existe_username = db.query(Usuario).filter(Usuario.username == username).first()
    if existe_username:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "El username ya está en uso",
                "suggestions": generar_sugerencias_username(username),
            },
        )

    rol_taller = db.query(Rol).filter(Rol.nombre == "Taller").first()
    if not rol_taller:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No existe el rol Taller",
        )

    foto_url = None
    if foto_perfil:
        allowed_types = {
            "image/jpeg",
            "image/png",
            "image/webp",
            "image/jpg",
            "image/heic",
            "image/heif",
            "application/octet-stream",
        }

        allowed_extensions = {
            ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"
        }

        filename = (foto_perfil.filename or "").lower()
        extension = os.path.splitext(filename)[1].lower()
        content_type = (foto_perfil.content_type or "").lower()

        is_valid_type = content_type in allowed_types
        is_valid_extension = extension in allowed_extensions

        if not is_valid_type and not is_valid_extension:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato de imagen no permitido. Usa JPG, JPEG, PNG, WEBP, HEIC o HEIF",
            )

        foto_url = await upload_image_to_cloudinary(
            foto_perfil,
            folder="usuarios/perfiles",
        )

    try:
        usuario = Usuario(
            username=username,
            email=email,
            password_hash=hash_password(password),
            nombres=nombres,
            apellidos=apellidos,
            celular=celular,
            ci=ci,
            direccion=direccion,
            foto_perfil=foto_url,
            activo=True,
            email_verificado=False,
            fecha_registro=datetime.utcnow(),
        )
        db.add(usuario)
        db.flush()

        usuario_rol = UsuarioRol(
            usuario_id=usuario.id,
            rol_id=rol_taller.id,
        )
        db.add(usuario_rol)

        taller = Taller(
            usuario_id=usuario.id,
            nombre=nombre_taller,
            descripcion=descripcion_taller,
            direccion_taller=direccion_taller,  # NUEVO
            latitud=latitud,
            longitud=longitud,
            radio_cobertura_km=radio_cobertura_km,
            capacidad_atencion=capacidad_atencion,
            disponible=False,
            activo=False,
            estado_aprobacion="pendiente",
            comision_pct=10,
            fecha_registro=datetime.utcnow(),
        )
        db.add(taller)

        codigo = generar_codigo_verificacion()
        db.add(
            CodigoVerificacion(
                usuario_id=usuario.id,
                codigo=codigo,
                tipo="registro",
                usado=False,
                fecha_expiracion=datetime.utcnow() + timedelta(minutes=10),
            )
        )

        db.commit()
        db.refresh(usuario)
        db.refresh(taller)

        try:
            EmailService.enviar_codigo_verificacion(
                destinatario_email=usuario.email,
                destinatario_nombre=usuario.nombres or usuario.username,
                codigo=codigo,
            )
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Taller registrado, pero no se pudo enviar el correo de verificación",
            )

        return RegisterTallerResponse(
            message="Taller registrado correctamente. Revisa tu correo para verificar la cuenta. El taller queda pendiente de aprobación.",
            usuario=usuario,
            taller=taller,
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error registrando taller: {str(e)}",
        )


def obtener_mi_taller(db: Session, current_user: Usuario) -> TallerProfileResponse:
    taller = db.query(Taller).filter(Taller.usuario_id == current_user.id).first()

    if not taller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe un taller asociado a este usuario",
        )

    return TallerProfileResponse(
        id=taller.id,
        nombre=taller.nombre,
        descripcion=taller.descripcion,
        direccion_taller=taller.direccion_taller,
        latitud=taller.latitud,
        longitud=taller.longitud,
        radio_cobertura_km=taller.radio_cobertura_km,
        capacidad_atencion=taller.capacidad_atencion,
        disponible=taller.disponible,
        activo=taller.activo,
        estado_aprobacion=taller.estado_aprobacion,
        comision_pct=taller.comision_pct,
        fecha_registro=taller.fecha_registro,
        usuario=current_user,
    )


def actualizar_mi_taller(
    db: Session,
    current_user: Usuario,
    payload: TallerUpdate,
) -> TallerProfileResponse:
    taller = db.query(Taller).filter(Taller.usuario_id == current_user.id).first()

    if not taller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe un taller asociado a este usuario",
        )

    data = payload.model_dump(exclude_unset=True)

    campos_bloqueados = {"activo", "estado_aprobacion", "comision_pct", "usuario_id"}
    for field in campos_bloqueados:
        data.pop(field, None)

    if "direccion_taller" in data and data["direccion_taller"] is not None:
        data["direccion_taller"] = data["direccion_taller"].strip()

    for field, value in data.items():
        setattr(taller, field, value)

    try:
        db.commit()
        db.refresh(taller)

        return TallerProfileResponse(
            id=taller.id,
            nombre=taller.nombre,
            descripcion=taller.descripcion,
            direccion_taller=taller.direccion_taller,
            latitud=taller.latitud,
            longitud=taller.longitud,
            radio_cobertura_km=taller.radio_cobertura_km,
            capacidad_atencion=taller.capacidad_atencion,
            disponible=taller.disponible,
            activo=taller.activo,
            estado_aprobacion=taller.estado_aprobacion,
            comision_pct=taller.comision_pct,
            fecha_registro=taller.fecha_registro,
            usuario=current_user,
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error actualizando taller: {str(e)}",
        )