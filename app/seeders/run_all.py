import app.db.import_models

from app.seeders.seed_roles import run as run_roles
from app.seeders.seed_permisos import run as run_permisos
from app.seeders.seed_admin import run as run_admin
from app.seeders.seed_clientes import run as run_clientes
from app.seeders.seed_vehiculos import run as run_vehiculos
from app.seeders.seed_talleres_tecnicos import run as run_talleres_tecnicos
from app.seeders.metodos_pago_seeder import run as run_metodos_pago


def run():
    print("=== INICIANDO SEEDERS ===")

    run_roles()
    run_permisos()
    run_admin()
    run_clientes()
    run_vehiculos()
    run_talleres_tecnicos()

    run_metodos_pago()

    print("=== SEEDERS FINALIZADOS ===")


if __name__ == "__main__":
    run()