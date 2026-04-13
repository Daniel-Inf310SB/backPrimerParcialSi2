import random


def generar_codigo_verificacion() -> str:
    return f"{random.randint(0, 999999):06d}"


def generar_sugerencias_username(username: str) -> list[str]:
    base = username.strip().lower().replace(" ", "")
    return [
        f"{base}01",
        f"{base}123",
        f"{base}_app",
        f"{base}.oficial",
    ]