import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    # 🔥 APP
    APP_NAME: str = os.getenv("APP_NAME", "Asistencia Vial API")
    ENV: str = os.getenv("ENV", "development")

    # 🔐 SEGURIDAD / JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "supersecret")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60)
    )

    # 🗄️ BASE DE DATOS
    DATABASE_URL: str = os.getenv("DATABASE_URL")

    # ☁️ CLOUDINARY
    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    CLOUDINARY_API_KEY: str = os.getenv("CLOUDINARY_API_KEY", "")
    CLOUDINARY_API_SECRET: str = os.getenv("CLOUDINARY_API_SECRET", "")

    # 📧 BREVO (EMAIL)
    BREVO_API_KEY: str = os.getenv("BREVO_API_KEY", "")
    BREVO_SENDER_EMAIL: str = os.getenv("BREVO_SENDER_EMAIL", "")
    BREVO_SENDER_NAME: str = os.getenv("BREVO_SENDER_NAME", "Asistencia Vial")

    # 🌐 URLs (opcional pero útil)
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "")
    BACKEND_URL: str = os.getenv("BACKEND_URL", "")


settings = Settings()