from datetime import datetime
from decimal import Decimal

from app.db.database import SessionLocal
from app.modules.usuarios.model import Usuario, Rol, UsuarioRol
from app.modules.talleres.model import Taller
from app.modules.tecnicos.model import Tecnico

# ==========================================
# CONFIG
# ==========================================
TOTAL_TALLERES = 30
TECNICOS_POR_TALLER = 10

PASSWORD_TALLER = "Taller123*"
PASSWORD_TECNICO = "Tecnico123*"

# 15 zonas base de Santa Cruz de la Sierra.
# Se usan como puntos de referencia para repartir 2 talleres por zona.
ZONAS_SCZ = [
    {
        "nombre": "Distrito 1 - Centro",
        "direccion_base": "Centro, Santa Cruz de la Sierra",
        "lat": -17.7833,
        "lng": -63.1821,
    },
    {
        "nombre": "Distrito 2 - Norte Interno",
        "direccion_base": "Zona Norte Interno, Santa Cruz de la Sierra",
        "lat": -17.7608,
        "lng": -63.1765,
    },
    {
        "nombre": "Distrito 3 - Este Interno",
        "direccion_base": "Zona Este Interno, Santa Cruz de la Sierra",
        "lat": -17.7812,
        "lng": -63.1504,
    },
    {
        "nombre": "Distrito 4 - Sur Interno",
        "direccion_base": "Zona Sur Interno, Santa Cruz de la Sierra",
        "lat": -17.8156,
        "lng": -63.1810,
    },
    {
        "nombre": "Distrito 5 - Oeste Interno",
        "direccion_base": "Zona Oeste Interno, Santa Cruz de la Sierra",
        "lat": -17.7820,
        "lng": -63.2120,
    },
    {
        "nombre": "Distrito 6 - Noroeste",
        "direccion_base": "Zona Noroeste, Santa Cruz de la Sierra",
        "lat": -17.7445,
        "lng": -63.2088,
    },
    {
        "nombre": "Distrito 7 - Norte",
        "direccion_base": "Zona Norte, Santa Cruz de la Sierra",
        "lat": -17.7218,
        "lng": -63.1714,
    },
    {
        "nombre": "Distrito 8 - Noreste",
        "direccion_base": "Zona Noreste, Santa Cruz de la Sierra",
        "lat": -17.7312,
        "lng": -63.1328,
    },
    {
        "nombre": "Distrito 9 - Este",
        "direccion_base": "Zona Este, Santa Cruz de la Sierra",
        "lat": -17.7819,
        "lng": -63.1104,
    },
    {
        "nombre": "Distrito 10 - Sudeste",
        "direccion_base": "Zona Sudeste, Santa Cruz de la Sierra",
        "lat": -17.8248,
        "lng": -63.1322,
    },
    {
        "nombre": "Distrito 11 - Sur",
        "direccion_base": "Zona Sur, Santa Cruz de la Sierra",
        "lat": -17.8502,
        "lng": -63.1739,
    },
    {
        "nombre": "Distrito 12 - Sudoeste",
        "direccion_base": "Zona Sudoeste, Santa Cruz de la Sierra",
        "lat": -17.8361,
        "lng": -63.2147,
    },
    {
        "nombre": "Distrito 13 - Oeste",
        "direccion_base": "Zona Oeste, Santa Cruz de la Sierra",
        "lat": -17.7901,
        "lng": -63.2415,
    },
    {
        "nombre": "Distrito 14 - Doble Vía La Guardia",
        "direccion_base": "Doble Vía La Guardia, Santa Cruz de la Sierra",
        "lat": -17.8088,
        "lng": -63.2303,
    },
    {
        "nombre": "Distrito 15 - Doble Vía al Norte",
        "direccion_base": "Doble Vía al Norte, Santa Cruz de la Sierra",
        "lat": -17.7039,
        "lng": -63.1677,
    },
]


# ==========================================
# HASH PASSWORD
# ==========================================
def hash_password(password: str) -> str:
    """
    Intenta usar tu función real del proyecto.
    Si no existe, usa passlib como fallback.
    """
    try:
        from app.core.security import get_password_hash
        return get_password_hash(password)
    except Exception:
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        return pwd_context.hash(password)


# ==========================================
# HELPERS
# ==========================================
def get_or_create_role(db, nombre: str, descripcion: str) -> Rol:
    rol = db.query(Rol).filter(Rol.nombre == nombre).first()
    if rol:
        return rol

    rol = Rol(
        nombre=nombre,
        descripcion=descripcion,
        activo=True,
    )
    db.add(rol)
    db.flush()
    return rol


def assign_role_if_missing(db, usuario_id: int, rol_id: int):
    exists = (
        db.query(UsuarioRol)
        .filter(
            UsuarioRol.usuario_id == usuario_id,
            UsuarioRol.rol_id == rol_id,
        )
        .first()
    )
    if not exists:
        db.add(
            UsuarioRol(
                usuario_id=usuario_id,
                rol_id=rol_id,
                fecha_asignacion=datetime.utcnow(),
            )
        )


def build_taller_location(index_zero_based: int):
    """
    30 talleres => 15 zonas * 2 talleres.
    Cada zona tendrá dos talleres con pequeño offset.
    """
    zona_idx = index_zero_based // 2
    offset_idx = index_zero_based % 2

    zona = ZONAS_SCZ[zona_idx]

    # pequeño desplazamiento para que no queden en la misma coordenada
    lat_offset = 0.0045 if offset_idx == 0 else -0.0045
    lng_offset = 0.0045 if offset_idx == 0 else -0.0045

    lat = round(zona["lat"] + lat_offset, 6)
    lng = round(zona["lng"] + lng_offset, 6)

    direccion = f"{zona['direccion_base']} - Punto {offset_idx + 1}"

    return zona["nombre"], direccion, lat, lng


def get_or_create_usuario(
    db,
    *,
    username: str,
    email: str,
    password_plain: str,
    nombres: str,
    apellidos: str,
    celular: str,
    ci: str,
    direccion: str,
) -> Usuario:
    usuario = db.query(Usuario).filter(Usuario.username == username).first()
    if usuario:
        # lo actualizamos para asegurar estado activo y datos correctos
        usuario.email = email
        usuario.nombres = nombres
        usuario.apellidos = apellidos
        usuario.celular = celular
        usuario.ci = ci
        usuario.direccion = direccion
        usuario.activo = True
        usuario.email_verificado = True
        if not usuario.password_hash:
            usuario.password_hash = hash_password(password_plain)
        return usuario

    usuario = Usuario(
        username=username,
        email=email,
        password_hash=hash_password(password_plain),
        nombres=nombres,
        apellidos=apellidos,
        celular=celular,
        ci=ci,
        direccion=direccion,
        activo=True,
        email_verificado=True,
        fecha_registro=datetime.utcnow(),
    )
    db.add(usuario)
    db.flush()
    return usuario


# ==========================================
# SEED MAIN
# ==========================================
def run():
    db = SessionLocal()

    try:
        # Roles
        rol_taller = get_or_create_role(
            db,
            "Taller",
            "Cuenta principal de taller proveedor de servicios",
        )
        rol_tecnico = get_or_create_role(
            db,
            "Tecnico",
            "Personal técnico asignado por un taller",
        )

        talleres_creados = 0
        talleres_existentes = 0
        tecnicos_creados = 0
        tecnicos_existentes = 0

        tecnico_global_idx = 1

        for taller_num in range(1, TOTAL_TALLERES + 1):
            taller_username = f"taller{taller_num:03d}"
            taller_email = f"{taller_username}@vialassist.com"
            taller_ci = f"700{taller_num:05d}"
            taller_cel = f"700{taller_num:05d}"[:8]

            zona_nombre, direccion_taller, latitud, longitud = build_taller_location(taller_num - 1)

            usuario_taller = get_or_create_usuario(
                db,
                username=taller_username,
                email=taller_email,
                password_plain=PASSWORD_TALLER,
                nombres=f"Taller {taller_num:03d}",
                apellidos="Santa Cruz",
                celular=taller_cel,
                ci=taller_ci,
                direccion=direccion_taller,
            )

            assign_role_if_missing(db, usuario_taller.id, rol_taller.id)

            taller = db.query(Taller).filter(Taller.usuario_id == usuario_taller.id).first()

            if taller:
                talleres_existentes += 1
                taller.nombre = f"Taller {taller_num:03d}"
                taller.descripcion = (
                    f"Taller operativo ubicado en {zona_nombre}, "
                    "disponible para atención de emergencias vehiculares."
                )
                taller.direccion_taller = direccion_taller
                taller.latitud = latitud
                taller.longitud = longitud
                taller.radio_cobertura_km = 12
                taller.capacidad_atencion = 3
                taller.disponible = True
                taller.activo = True
                taller.estado_aprobacion = "aprobado"
                taller.comision_pct = 10
            else:
                taller = Taller(
                    usuario_id=usuario_taller.id,
                    nombre=f"Taller {taller_num:03d}",
                    descripcion=(
                        f"Taller operativo ubicado en {zona_nombre}, "
                        "disponible para atención de emergencias vehiculares."
                    ),
                    direccion_taller=direccion_taller,
                    latitud=latitud,
                    longitud=longitud,
                    radio_cobertura_km=12,
                    capacidad_atencion=3,
                    disponible=True,
                    activo=True,
                    estado_aprobacion="aprobado",
                    comision_pct=10,
                    fecha_registro=datetime.utcnow(),
                )
                db.add(taller)
                db.flush()
                talleres_creados += 1

            # 10 técnicos por taller
            for tecnico_local_num in range(1, TECNICOS_POR_TALLER + 1):
                tecnico_num = tecnico_global_idx

                tecnico_username = f"tecnico{tecnico_num:04d}"
                tecnico_email = f"{tecnico_username}@vialassist.com"
                tecnico_ci = f"800{tecnico_num:05d}"
                tecnico_cel = f"710{tecnico_num:05d}"[:8]

                especialidad = [
                    "Baterías",
                    "Electricidad automotriz",
                    "Cambio de llantas",
                    "Diagnóstico general",
                    "Auxilio vial",
                ][(tecnico_local_num - 1) % 5]

                usuario_tecnico = get_or_create_usuario(
                    db,
                    username=tecnico_username,
                    email=tecnico_email,
                    password_plain=PASSWORD_TECNICO,
                    nombres=f"Tecnico {tecnico_num:04d}",
                    apellidos=f"Taller {taller_num:03d}",
                    celular=tecnico_cel,
                    ci=tecnico_ci,
                    direccion=direccion_taller,
                )

                assign_role_if_missing(db, usuario_tecnico.id, rol_tecnico.id)

                tecnico = db.query(Tecnico).filter(Tecnico.usuario_id == usuario_tecnico.id).first()

                if tecnico:
                    tecnicos_existentes += 1
                    tecnico.taller_id = taller.id
                    tecnico.codigo_tecnico = f"TEC-{tecnico_num:04d}"
                    tecnico.especialidad = especialidad
                    tecnico.observaciones = f"Técnico activo del {taller.nombre}"
                    tecnico.disponible = True
                    tecnico.activo = True
                    tecnico.latitud_actual = latitud
                    tecnico.longitud_actual = longitud
                    tecnico.fecha_ultima_ubicacion = datetime.utcnow()
                else:
                    tecnico = Tecnico(
                        usuario_id=usuario_tecnico.id,
                        taller_id=taller.id,
                        codigo_tecnico=f"TEC-{tecnico_num:04d}",
                        especialidad=especialidad,
                        observaciones=f"Técnico activo del {taller.nombre}",
                        disponible=True,
                        activo=True,
                        latitud_actual=latitud,
                        longitud_actual=longitud,
                        fecha_ultima_ubicacion=datetime.utcnow(),
                        fecha_registro=datetime.utcnow(),
                    )
                    db.add(tecnico)
                    tecnicos_creados += 1

                tecnico_global_idx += 1

        db.commit()

        print("[OK] Seeder completado")
        print(f"  Talleres creados: {talleres_creados}")
        print(f"  Talleres existentes/actualizados: {talleres_existentes}")
        print(f"  Técnicos creados: {tecnicos_creados}")
        print(f"  Técnicos existentes/actualizados: {tecnicos_existentes}")
        print("")
        print("Credenciales genéricas:")
        print(f"  Talleres  -> password: {PASSWORD_TALLER}")
        print(f"  Técnicos  -> password: {PASSWORD_TECNICO}")
        print("")
        print("Ejemplos de login:")
        print("  taller001 / Taller123*")
        print("  tecnico0001 / Tecnico123*")

    except Exception as e:
        db.rollback()
        print(f"[ERROR] seed_talleres_tecnicos: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()