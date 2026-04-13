import os
from datetime import datetime, timedelta

from app.modules.talleres.model import Taller
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.modules.auth.dependencies import get_current_user
from app.modules.usuarios.schema import (
    RegisterResponse,
    VerifyEmailRequest,
    ResendCodeRequest,
    CheckAvailabilityRequest,
    CheckAvailabilityResponse,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    TokenResponse,
    MessageResponse,
    UsuarioResponse,
)
from app.modules.usuarios.model import (
    Usuario,
    Rol,
    UsuarioRol,
    CodigoVerificacion,
    UsuarioPushToken,
)
from app.services.email_service import EmailService
from app.services.cloudinary_service import upload_image_to_cloudinary
from app.modules.auth.utils import (
    generar_codigo_verificacion,
    generar_sugerencias_username,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/check-availability", response_model=CheckAvailabilityResponse)
def check_availability(payload: CheckAvailabilityRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower() if payload.email else None
    username = payload.username.strip().lower() if payload.username else None

    existe_email = (
        db.query(Usuario).filter(Usuario.email == email).first()
        if email else None
    )

    existe_username = (
        db.query(Usuario).filter(Usuario.username == username).first()
        if username else None
    )

    suggestions = generar_sugerencias_username(username) if username and existe_username else []

    return CheckAvailabilityResponse(
        email_available=not bool(existe_email),
        username_available=not bool(existe_username),
        username_suggestions=suggestions,
    )


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_cliente(
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    nombres: str = Form(...),
    apellidos: str = Form(...),
    celular: str | None = Form(None),
    ci: str | None = Form(None),
    direccion: str | None = Form(None),
    foto_perfil: UploadFile | None = File(None),
    db: Session = Depends(get_db),
):
    username = username.strip().lower()
    email = email.strip().lower()
    nombres = nombres.strip()
    apellidos = apellidos.strip()
    celular = celular.strip() if celular else None
    ci = ci.strip() if ci else None
    direccion = direccion.strip() if direccion else None

    if not username:
        raise HTTPException(status_code=400, detail="El username es obligatorio")

    if " " in username:
        raise HTTPException(status_code=400, detail="El username no debe contener espacios")

    if not email:
        raise HTTPException(status_code=400, detail="El email es obligatorio")

    if not nombres:
        raise HTTPException(status_code=400, detail="Los nombres son obligatorios")

    if not apellidos:
        raise HTTPException(status_code=400, detail="Los apellidos son obligatorios")

    if len(password.encode("utf-8")) > 72:
        raise HTTPException(status_code=400, detail="La contraseña no puede superar 72 bytes")

    if password != confirm_password:
        raise HTTPException(status_code=400, detail="Las contraseñas no coinciden")

    existe_email = db.query(Usuario).filter(Usuario.email == email).first()
    if existe_email:
        if not existe_email.email_verificado:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Este correo ya fue registrado pero no está verificado",
                    "email_not_verified": True,
                    "email": existe_email.email,
                },
            )

        raise HTTPException(status_code=400, detail="El email ya está registrado")

    existe_username = db.query(Usuario).filter(Usuario.username == username).first()
    if existe_username:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "El username ya está en uso",
                "suggestions": generar_sugerencias_username(username),
            },
        )

    rol_cliente = db.query(Rol).filter(Rol.nombre == "Cliente").first()
    if not rol_cliente:
        raise HTTPException(status_code=500, detail="No existe el rol Cliente")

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
                status_code=400,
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
        db.commit()
        db.refresh(usuario)

        db.add(
            UsuarioRol(
                usuario_id=usuario.id,
                rol_id=rol_cliente.id,
            )
        )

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

        try:
            EmailService.enviar_codigo_verificacion(
                destinatario_email=usuario.email,
                destinatario_nombre=usuario.nombres or usuario.username,
                codigo=codigo,
            )
        except Exception:
            raise HTTPException(
                status_code=500,
                detail="Usuario creado, pero no se pudo enviar el correo de verificación"
            )

        return RegisterResponse(
            message="Usuario registrado correctamente. Revisa tu correo para verificar tu cuenta.",
            usuario=usuario,
        )

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error registrando usuario: {str(e)}")


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    codigo = payload.codigo.strip()

    usuario = db.query(Usuario).filter(Usuario.email == email).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if usuario.email_verificado:
        raise HTTPException(status_code=400, detail="El correo ya fue verificado")

    registro = (
        db.query(CodigoVerificacion)
        .filter(
            CodigoVerificacion.usuario_id == usuario.id,
            CodigoVerificacion.codigo == codigo,
            CodigoVerificacion.tipo == "registro",
            CodigoVerificacion.usado == False,
        )
        .order_by(CodigoVerificacion.id.desc())
        .first()
    )

    if not registro:
        raise HTTPException(status_code=400, detail="Código inválido")

    if registro.fecha_expiracion < datetime.utcnow():
        raise HTTPException(status_code=400, detail="El código expiró")

    try:
        registro.usado = True
        usuario.email_verificado = True

        codigos_pendientes = (
            db.query(CodigoVerificacion)
            .filter(
                CodigoVerificacion.usuario_id == usuario.id,
                CodigoVerificacion.tipo == "registro",
                CodigoVerificacion.usado == False,
                CodigoVerificacion.id != registro.id,
            )
            .all()
        )

        for item in codigos_pendientes:
            item.usado = True

        taller = db.query(Taller).filter(Taller.usuario_id == usuario.id).first()
        if taller:
            taller.activo = True
            taller.disponible = False
            taller.estado_aprobacion = "pendiente"

        db.commit()

        return {"message": "Correo verificado correctamente"}

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error verificando correo: {str(e)}")


@router.post("/resend-code")
def resend_code(payload: ResendCodeRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()

    usuario = db.query(Usuario).filter(Usuario.email == email).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    if usuario.email_verificado:
        raise HTTPException(status_code=400, detail="El correo ya fue verificado")

    try:
        codigos_previos = (
            db.query(CodigoVerificacion)
            .filter(
                CodigoVerificacion.usuario_id == usuario.id,
                CodigoVerificacion.tipo == "registro",
                CodigoVerificacion.usado == False,
            )
            .all()
        )

        for item in codigos_previos:
            item.usado = True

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

        try:
            EmailService.enviar_codigo_verificacion(
                destinatario_email=usuario.email,
                destinatario_nombre=usuario.nombres or usuario.username,
                codigo=codigo,
            )
        except Exception:
            raise HTTPException(
                status_code=500,
                detail="Se generó el nuevo código, pero no se pudo enviar el correo"
            )

        return {"message": "Código reenviado correctamente"}

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error reenviando código: {str(e)}")


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip().lower()
    password = payload.password

    usuario = (
        db.query(Usuario)
        .filter(
            or_(
                Usuario.email == identifier,
                Usuario.username == identifier,
            )
        )
        .first()
    )

    if not usuario:
        raise HTTPException(status_code=400, detail="Credenciales inválidas")

    if not verify_password(password, usuario.password_hash):
        raise HTTPException(status_code=400, detail="Credenciales inválidas")

    if not usuario.activo:
        raise HTTPException(status_code=403, detail="Usuario inactivo")

    if not usuario.email_verificado:
        raise HTTPException(
            status_code=403,
            detail="Debes verificar tu correo antes de iniciar sesión",
        )

    try:
        usuario.ultimo_acceso = datetime.utcnow()

        # 🔥 registrar o reactivar token push si viene en el login
        if payload.push_token and payload.push_token.strip():
            push_token = payload.push_token.strip()
            plataforma = (payload.plataforma or "mobile").strip().lower()
            proveedor = (payload.proveedor or "fcm").strip().lower()
            user_agent = payload.user_agent.strip() if payload.user_agent else None

            registro_token = (
                db.query(UsuarioPushToken)
                .filter(UsuarioPushToken.token == push_token)
                .first()
            )

            if registro_token:
                registro_token.usuario_id = usuario.id
                registro_token.plataforma = plataforma
                registro_token.proveedor = proveedor
                registro_token.user_agent = user_agent
                registro_token.activo = True
                registro_token.ultimo_uso = datetime.utcnow()
            else:
                nuevo_token = UsuarioPushToken(
                    usuario_id=usuario.id,
                    token=push_token,
                    plataforma=plataforma,
                    proveedor=proveedor,
                    user_agent=user_agent,
                    activo=True,
                    ultimo_uso=datetime.utcnow(),
                )
                db.add(nuevo_token)

        db.commit()
        db.refresh(usuario)

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error iniciando sesión: {str(e)}")

    access_token = create_access_token(
        data={
            "sub": str(usuario.id),
            "email": usuario.email,
            "username": usuario.username,
        }
    )

    refresh_token = create_refresh_token(
        data={
            "sub": str(usuario.id),
            "email": usuario.email,
            "username": usuario.username,
        }
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        usuario=usuario,
    )


@router.get("/me", response_model=UsuarioResponse)
def me(usuario: Usuario = Depends(get_current_user)):
    return usuario


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except ValueError:
        raise HTTPException(status_code=401, detail="Refresh token inválido o expirado")

    token_type = decoded.get("type")
    user_id = decoded.get("sub")

    if token_type != "refresh":
        raise HTTPException(status_code=401, detail="Token no válido para refresh")

    if not user_id:
        raise HTTPException(status_code=401, detail="Refresh token inválido")

    usuario = db.query(Usuario).filter(Usuario.id == int(user_id)).first()

    if not usuario:
        raise HTTPException(status_code=401, detail="Usuario no encontrado")

    if not usuario.activo:
        raise HTTPException(status_code=403, detail="Usuario inactivo")

    access_token = create_access_token(
        data={
            "sub": str(usuario.id),
            "email": usuario.email,
            "username": usuario.username,
        }
    )

    new_refresh_token = create_refresh_token(
        data={
            "sub": str(usuario.id),
            "email": usuario.email,
            "username": usuario.username,
        }
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        usuario=usuario,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    try:
        if payload.push_token and payload.push_token.strip():
            push_token = payload.push_token.strip()

            registro_token = (
                db.query(UsuarioPushToken)
                .filter(
                    UsuarioPushToken.token == push_token,
                    UsuarioPushToken.usuario_id == usuario.id,
                )
                .first()
            )

            if registro_token:
                registro_token.activo = False
                registro_token.ultimo_uso = datetime.utcnow()

        db.commit()

        return MessageResponse(message="Sesión cerrada correctamente")

    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error cerrando sesión: {str(e)}")