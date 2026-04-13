from app.services.email_service import EmailService

try:
    result = EmailService.enviar_codigo_verificacion(
        destinatario_email="adrianaysamuel4ever@gmail.com",
        destinatario_nombre="Samuel",
        codigo="123456"
    )

    print("✅ CORREO ENVIADO")
    print(result)

except Exception as e:
    print("❌ ERROR AL ENVIAR CORREO")
    print(e)