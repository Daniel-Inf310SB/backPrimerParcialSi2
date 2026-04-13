from datetime import datetime

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.modules.usuarios.model import Usuario, Rol, UsuarioRol


def run():
    db = SessionLocal()
    try:
        admin_email = "admin@asistencia.com"
        admin_username = "admin"

        admin = db.query(Usuario).filter(Usuario.email == admin_email).first()

        if not admin:
            admin = Usuario(
                username=admin_username,
                email=admin_email,
                password_hash=hash_password("Admin123*"),
                nombres="Administrador",
                apellidos="General",
                celular="70000000",
                ci="1000000",
                direccion="Santa Cruz, Bolivia",
                activo=True,
                email_verificado=True,
                fecha_registro=datetime.utcnow(),
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            print("[OK] Usuario administrador creado")
        else:
            print("[INFO] El administrador ya existe")

        rol_admin = db.query(Rol).filter(Rol.nombre == "Administrador").first()
        if not rol_admin:
            print("[ERROR] No existe el rol Administrador. Ejecuta primero seed_roles.")
            return

        existe_rel = db.query(UsuarioRol).filter(
            UsuarioRol.usuario_id == admin.id,
            UsuarioRol.rol_id == rol_admin.id
        ).first()

        if not existe_rel:
            db.add(
                UsuarioRol(
                    usuario_id=admin.id,
                    rol_id=rol_admin.id
                )
            )
            db.commit()
            print("[OK] Rol Administrador asignado al admin")
        else:
            print("[INFO] El admin ya tiene el rol Administrador")

    except Exception as e:
        db.rollback()
        print(f"[ERROR] seed_admin: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()