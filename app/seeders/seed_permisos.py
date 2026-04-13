from app.db.database import SessionLocal
from app.modules.usuarios.model import Permiso, Rol, RolPermiso


PERMISOS = [
    # usuarios
    {"nombre": "Ver usuarios", "codigo": "usuarios.ver", "descripcion": "Permite listar usuarios", "modulo": "usuarios"},
    {"nombre": "Crear usuario", "codigo": "usuarios.crear", "descripcion": "Permite crear usuarios", "modulo": "usuarios"},
    {"nombre": "Editar usuario", "codigo": "usuarios.editar", "descripcion": "Permite editar usuarios", "modulo": "usuarios"},
    {"nombre": "Eliminar usuario", "codigo": "usuarios.eliminar", "descripcion": "Permite eliminar usuarios", "modulo": "usuarios"},

    # roles
    {"nombre": "Ver roles", "codigo": "roles.ver", "descripcion": "Permite listar roles", "modulo": "usuarios"},
    {"nombre": "Crear rol", "codigo": "roles.crear", "descripcion": "Permite crear roles", "modulo": "usuarios"},
    {"nombre": "Editar rol", "codigo": "roles.editar", "descripcion": "Permite editar roles", "modulo": "usuarios"},
    {"nombre": "Eliminar rol", "codigo": "roles.eliminar", "descripcion": "Permite eliminar roles", "modulo": "usuarios"},

    # permisos
    {"nombre": "Ver permisos", "codigo": "permisos.ver", "descripcion": "Permite listar permisos", "modulo": "usuarios"},
    {"nombre": "Asignar permisos", "codigo": "permisos.asignar", "descripcion": "Permite asignar permisos a roles", "modulo": "usuarios"},

    # bitacora
    {"nombre": "Ver bitacora", "codigo": "bitacora.ver", "descripcion": "Permite consultar la bitácora", "modulo": "usuarios"},

    # vehiculos
    {"nombre": "Ver vehiculos", "codigo": "vehiculos.ver", "descripcion": "Permite ver vehículos", "modulo": "vehiculos"},
    {"nombre": "Crear vehiculo", "codigo": "vehiculos.crear", "descripcion": "Permite registrar vehículos", "modulo": "vehiculos"},
    {"nombre": "Editar vehiculo", "codigo": "vehiculos.editar", "descripcion": "Permite editar vehículos", "modulo": "vehiculos"},
    {"nombre": "Eliminar vehiculo", "codigo": "vehiculos.eliminar", "descripcion": "Permite eliminar vehículos", "modulo": "vehiculos"},

    # talleres
    {"nombre": "Ver talleres", "codigo": "talleres.ver", "descripcion": "Permite ver talleres", "modulo": "talleres"},
    {"nombre": "Crear taller", "codigo": "talleres.crear", "descripcion": "Permite registrar talleres", "modulo": "talleres"},
    {"nombre": "Editar taller", "codigo": "talleres.editar", "descripcion": "Permite editar talleres", "modulo": "talleres"},
    {"nombre": "Gestionar disponibilidad taller", "codigo": "talleres.disponibilidad", "descripcion": "Permite gestionar disponibilidad del taller", "modulo": "talleres"},

    # solicitudes
    {"nombre": "Ver solicitudes", "codigo": "solicitudes.ver", "descripcion": "Permite ver solicitudes", "modulo": "solicitudes"},
    {"nombre": "Crear solicitud", "codigo": "solicitudes.crear", "descripcion": "Permite registrar solicitudes", "modulo": "solicitudes"},
    {"nombre": "Aceptar solicitud", "codigo": "solicitudes.aceptar", "descripcion": "Permite aceptar solicitudes", "modulo": "solicitudes"},
    {"nombre": "Rechazar solicitud", "codigo": "solicitudes.rechazar", "descripcion": "Permite rechazar solicitudes", "modulo": "solicitudes"},
    {"nombre": "Actualizar estado solicitud", "codigo": "solicitudes.actualizar_estado", "descripcion": "Permite actualizar el estado de la solicitud", "modulo": "solicitudes"},

    # notificaciones
    {"nombre": "Ver notificaciones", "codigo": "notificaciones.ver", "descripcion": "Permite ver notificaciones", "modulo": "usuarios"},
    {"nombre": "Enviar notificaciones", "codigo": "notificaciones.enviar", "descripcion": "Permite enviar notificaciones", "modulo": "usuarios"},
]

PERMISOS_ADMIN = [
    "usuarios.ver", "usuarios.crear", "usuarios.editar", "usuarios.eliminar",
    "roles.ver", "roles.crear", "roles.editar", "roles.eliminar",
    "permisos.ver", "permisos.asignar",
    "bitacora.ver",
    "vehiculos.ver", "vehiculos.crear", "vehiculos.editar", "vehiculos.eliminar",
    "talleres.ver", "talleres.crear", "talleres.editar", "talleres.disponibilidad",
    "solicitudes.ver", "solicitudes.crear", "solicitudes.aceptar", "solicitudes.rechazar", "solicitudes.actualizar_estado",
    "notificaciones.ver", "notificaciones.enviar",
]

PERMISOS_CLIENTE = [
    "vehiculos.ver", "vehiculos.crear", "vehiculos.editar", "vehiculos.eliminar",
    "solicitudes.ver", "solicitudes.crear",
    "notificaciones.ver",
]

PERMISOS_TALLER = [
    "talleres.ver", "talleres.editar", "talleres.disponibilidad",
    "solicitudes.ver", "solicitudes.aceptar", "solicitudes.rechazar", "solicitudes.actualizar_estado",
    "notificaciones.ver",
]

PERMISOS_TECNICO = [
    "solicitudes.ver", "solicitudes.actualizar_estado",
    "notificaciones.ver",
]


def asignar_permisos_a_rol(db, rol_nombre: str, codigos: list[str]):
    rol = db.query(Rol).filter(Rol.nombre == rol_nombre).first()
    if not rol:
        return

    for codigo in codigos:
        permiso = db.query(Permiso).filter(Permiso.codigo == codigo).first()
        if not permiso:
            continue

        existe = db.query(RolPermiso).filter(
            RolPermiso.rol_id == rol.id,
            RolPermiso.permiso_id == permiso.id
        ).first()

        if not existe:
            db.add(RolPermiso(rol_id=rol.id, permiso_id=permiso.id))


def run():
    db = SessionLocal()
    try:
        nuevos = 0

        for item in PERMISOS:
            existe = db.query(Permiso).filter(Permiso.codigo == item["codigo"]).first()
            if not existe:
                db.add(
                    Permiso(
                        nombre=item["nombre"],
                        codigo=item["codigo"],
                        descripcion=item["descripcion"],
                        modulo=item["modulo"],
                        activo=True
                    )
                )
                nuevos += 1

        db.commit()

        asignar_permisos_a_rol(db, "Administrador", PERMISOS_ADMIN)
        asignar_permisos_a_rol(db, "Cliente", PERMISOS_CLIENTE)
        asignar_permisos_a_rol(db, "Taller", PERMISOS_TALLER)
        asignar_permisos_a_rol(db, "Tecnico", PERMISOS_TECNICO)

        db.commit()
        print(f"[OK] Permisos sembrados. Nuevos: {nuevos}")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] seed_permisos: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()