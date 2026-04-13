import random
from datetime import datetime

from app.db.database import SessionLocal
from app.modules.usuarios.model import Usuario
from app.modules.vehiculos.model import Vehiculo, TipoVehiculo


MARCAS = ["Toyota", "Suzuki", "Kia", "Hyundai", "Nissan", "Chevrolet"]
MODELOS = ["Corolla", "Swift", "Rio", "Accent", "Sentra", "Spark"]
COLORES = ["Rojo", "Blanco", "Negro", "Gris", "Azul"]
TIPOS = [
    "Automóvil",
    "Motocicleta",
    "Camioneta",
    "SUV",
    "Furgón",
    "Camión",
]


def generar_placa():
    letras = ''.join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3))
    numeros = ''.join(random.choices("0123456789", k=3))
    return f"{letras}-{numeros}"


def run():
    db = SessionLocal()

    try:
        print("🔧 Creando tipos de vehículo...")

        tipos_db = {}

        for tipo in TIPOS:
            existente = db.query(TipoVehiculo).filter(
                TipoVehiculo.nombre == tipo
            ).first()

            if existente:
                tipos_db[tipo] = existente
                continue

            nuevo = TipoVehiculo(
                nombre=tipo,
                descripcion=f"Tipo {tipo}",
                activo=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )

            db.add(nuevo)
            db.commit()
            db.refresh(nuevo)

            tipos_db[tipo] = nuevo

        print("🚗 Asociando vehículos a clientes...")

        usuarios = db.query(Usuario).all()

        total_vehiculos = 0

        for usuario in usuarios:
            cantidad = random.randint(1, 5)

            for _ in range(cantidad):
                placa = generar_placa()

                # evitar duplicados
                existe = db.query(Vehiculo).filter(
                    Vehiculo.placa == placa
                ).first()

                if existe:
                    continue

                vehiculo = Vehiculo(
                    usuario_id=usuario.id,
                    tipo_vehiculo_id=random.choice(list(tipos_db.values())).id,
                    marca=random.choice(MARCAS),
                    modelo=random.choice(MODELOS),
                    placa=placa,
                    color=random.choice(COLORES),
                    anio=random.randint(2005, 2024),
                    activo=True,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )

                db.add(vehiculo)
                total_vehiculos += 1

            db.commit()

        print(f"[OK] Vehículos creados: {total_vehiculos}")

    except Exception as e:
        db.rollback()
        print(f"[ERROR] seed_vehiculos: {e}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    run()