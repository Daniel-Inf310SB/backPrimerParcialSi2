from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.modules.pagos.model import MetodoPago


def seed_metodos_pago(db: Session):
    print("\n--- SEED: MÉTODOS DE PAGO ---")

    metodos = [
        {
            "nombre": "Tarjeta",
            "codigo": "tarjeta",
            "descripcion": "Pago con tarjeta mediante Stripe",
            "proveedor": "stripe",
            "requiere_pasarela": True,
        },
        {
            "nombre": "QR",
            "codigo": "qr",
            "descripcion": "Pago mediante código QR",
            "proveedor": "qr",
            "requiere_pasarela": False,
        },
        {
            "nombre": "Efectivo",
            "codigo": "efectivo",
            "descripcion": "Pago en efectivo al técnico o en taller",
            "proveedor": "manual",
            "requiere_pasarela": False,
        },
    ]

    for data in metodos:
        existente = (
            db.query(MetodoPago)
            .filter(MetodoPago.codigo == data["codigo"])
            .first()
        )

        if existente:
            cambios = False

            for key, value in data.items():
                if getattr(existente, key) != value:
                    setattr(existente, key, value)
                    cambios = True

            if not existente.activo:
                existente.activo = True
                cambios = True

            if cambios:
                print(f"🔄 Método actualizado: {data['codigo']}")
            else:
                print(f"✔️ Método sin cambios: {data['codigo']}")
        else:
            metodo = MetodoPago(**data)
            db.add(metodo)
            print(f"✅ Método creado: {data['nombre']}")

    db.commit()
    print("🎉 Seed de métodos de pago completado\n")


def run():
    db = SessionLocal()
    try:
        seed_metodos_pago(db)
    except Exception as e:
        db.rollback()
        print(f"❌ Error en seed_metodos_pago: {e}")
        raise
    finally:
        db.close()