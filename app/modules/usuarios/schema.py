from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, ConfigDict


# =========================
# 🛡️ ROL
# =========================
class RolResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: Optional[str] = None
    activo: bool


# =========================
# 🔗 USUARIO - ROL
# =========================
class UsuarioRolResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fecha_asignacion: Optional[datetime] = None
    rol: RolResponse


# =========================
# 👤 USUARIO
# =========================
class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    celular: Optional[str] = None
    ci: Optional[str] = None
    direccion: Optional[str] = None
    foto_perfil: Optional[str] = None
    activo: bool
    email_verificado: bool
    fecha_registro: Optional[datetime] = None

    # 🔥 incluye roles
    roles: list[UsuarioRolResponse] = []


# =========================
# 📝 RESPUESTAS GENERALES
# =========================
class RegisterResponse(BaseModel):
    message: str
    usuario: UsuarioResponse


class VerifyEmailRequest(BaseModel):
    email: EmailStr
    codigo: str = Field(..., min_length=6, max_length=6)


class ResendCodeRequest(BaseModel):
    email: EmailStr


class CheckAvailabilityRequest(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(default=None, min_length=3, max_length=50)


class CheckAvailabilityResponse(BaseModel):
    email_available: bool
    username_available: bool
    username_suggestions: list[str] = []


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, max_length=150)
    password: str = Field(..., min_length=1)

    # 🔥 token push opcional
    push_token: Optional[str] = None
    plataforma: Optional[str] = Field(default="mobile", max_length=20)   # mobile / web
    proveedor: Optional[str] = Field(default="fcm", max_length=20)       # fcm
    user_agent: Optional[str] = Field(default=None, max_length=255)


class LogoutRequest(BaseModel):
    push_token: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    usuario: UsuarioResponse


class MessageResponse(BaseModel):
    message: str