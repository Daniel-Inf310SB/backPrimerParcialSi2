from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.database import engine, Base
from app.core.firebase import init_firebase

# 🔥 Importar todos los modelos para que SQLAlchemy registre relaciones/FKs
from app.modules.usuarios import model as usuarios_model
from app.modules.vehiculos import model as vehiculos_model
from app.modules.talleres import model as talleres_model
from app.modules.tecnicos import model as tecnicos_model
from app.modules.solicitudes import model as solicitudes_model
from app.modules.pagos import model as pagos_model  # 👈 NUEVO

from app.modules.auth.router import router as auth_router
from app.modules.vehiculos.router import router as vehiculos_router
from app.modules.talleres.router import router as talleres_router
from app.modules.tecnicos.router import router as tecnicos_router
from app.modules.solicitudes.router import router as solicitudes_router
from app.modules.pagos.router import router as pagos_router

import app.core.cloudinary_config


app = FastAPI(
    title="Sistema de emergencias vehiculares",
    version="1.0.0"
)

# 🔥 Crear tablas registradas en Base
Base.metadata.create_all(bind=engine)


@app.on_event("startup")
def startup_event():
    try:
        init_firebase()
        print("✅ Firebase inicializado correctamente")
    except Exception as e:
        print(f"❌ Error inicializando Firebase: {e}")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# ROUTERS
# =========================
app.include_router(auth_router)
app.include_router(vehiculos_router, prefix="/vehiculos", tags=["Vehiculos"])
app.include_router(talleres_router)
app.include_router(tecnicos_router)
app.include_router(solicitudes_router)
app.include_router(pagos_router)


@app.get("/")
def home():
    return {"mensaje": "Sistema de emergencias vehiculares 🚗🔥"}