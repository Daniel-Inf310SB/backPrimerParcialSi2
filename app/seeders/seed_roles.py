from app.db.database import SessionLocal
from app.modules.usuarios.model import Rol


ROLES = [
    {
        "nombre": "Administrador",
        "descripcion": "Control total del sistema"
    },
    {
        "nombre": "Cliente",
        "descripcion": "Usuario que reporta emergencias vehiculares"
    },
    {
        "nombre": "Taller",
        "descripcion": "Cuenta principal de taller proveedor de servicios"
    },
    {
        "nombre": "Tecnico",
        "descripcion": "Personal técnico asignado por un taller"
    }
]


def run():
    db = SessionLocal()
    try:
        creados = 0

        for item in ROLES:
            existe = db.query(Rol).filter(Rol.nombre == item["nombre"]).first()
            if not existe:
                rol = Rol(
                    nombre=item["nombre"],
                    descripcion=item["descripcion"],
                    activo=True
                )
                db.add(rol)
                creados += 1

        db.commit()
        print(f"[OK] Roles sembrados. Nuevos: {creados}")
    except Exception as e:
        db.rollback()
        print(f"[ERROR] seed_roles: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()