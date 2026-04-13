from datetime import datetime

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.modules.usuarios.model import Usuario, Rol, UsuarioRol


def run():
    db = SessionLocal()
    try:
        rol_cliente = db.query(Rol).filter(Rol.nombre == "Cliente").first()
        if not rol_cliente:
            print("[ERROR] No existe el rol Cliente. Ejecuta primero seed_roles.")
            return

        creados = 0

        for i in range(1, 51):
            username = f"cliente{i}"
            email = f"cliente{i}@correo.com"

            existe = db.query(Usuario).filter(Usuario.email == email).first()
            if existe:
                continue

            usuario = Usuario(
                username=username,
                email=email,
                password_hash=hash_password("Cliente123*"),
                nombres=f"Cliente{i}",
                apellidos=f"Apellido{i}",
                celular=f"7{str(i).zfill(7)}",
                ci=f"CI{i:05d}",
                direccion=f"Zona {i}, Santa Cruz",
                activo=True,
                email_verificado=True,
                fecha_registro=datetime.utcnow(),
            )

            db.add(usuario)
            db.commit()
            db.refresh(usuario)

            db.add(
                UsuarioRol(
                    usuario_id=usuario.id,
                    rol_id=rol_cliente.id
                )
            )
            db.commit()

            creados += 1

        print(f"[OK] Clientes sembrados. Nuevos: {creados}")

    except Exception as e:
        db.rollback()
        print(f"[ERROR] seed_clientes: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run()