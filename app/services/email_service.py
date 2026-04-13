import base64
import requests

from app.core.config import settings


class EmailService:
    BREVO_URL = "https://api.brevo.com/v3/smtp/email"

    @staticmethod
    def _get_headers() -> dict:
        if not settings.BREVO_API_KEY:
            raise ValueError("BREVO_API_KEY no está configurado")

        if not settings.BREVO_SENDER_EMAIL:
            raise ValueError("BREVO_SENDER_EMAIL no está configurado")

        return {
            "accept": "application/json",
            "api-key": settings.BREVO_API_KEY,
            "content-type": "application/json",
        }

    # =========================
    # 🔐 VERIFICACIÓN (NO SE TOCA)
    # =========================
    @staticmethod
    def enviar_codigo_verificacion(
        destinatario_email: str,
        destinatario_nombre: str,
        codigo: str,
    ) -> dict:
        headers = EmailService._get_headers()

        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; background-color: #f8f9fa; padding: 24px;">
                <div style="max-width: 520px; margin: auto; background: white; border-radius: 12px; padding: 32px; border: 1px solid #e9ecef;">
                    <h2 style="margin-top: 0; color: #212529;">Verificación de correo</h2>
                    <p>Hola <strong>{destinatario_nombre}</strong>,</p>
                    <p>Tu código es:</p>
                    <div style="font-size: 32px; font-weight: bold; text-align: center;">
                        {codigo}
                    </div>
                </div>
            </body>
        </html>
        """

        payload = {
            "sender": {
                "name": settings.BREVO_SENDER_NAME,
                "email": settings.BREVO_SENDER_EMAIL,
            },
            "to": [
                {
                    "email": destinatario_email,
                    "name": destinatario_nombre,
                }
            ],
            "subject": "Código de verificación",
            "htmlContent": html_content,
        }

        response = requests.post(
            EmailService.BREVO_URL,
            json=payload,
            headers=headers,
            timeout=20,
        )

        if response.status_code not in (200, 201, 202):
            raise Exception(f"Error al enviar email: {response.text}")

        return response.json() if response.text else {"message": "Correo enviado"}

    # =========================
    # 💰 FACTURA (CORREGIDO)
    # =========================
    @staticmethod
    def enviar_factura_pago(
        destinatario_email: str,
        destinatario_nombre: str,
        solicitud_id: int,
        total: float,
        moneda: str,
        metodo_pago: str,
        pdf_bytes: bytes,   # 🔥 CAMBIO CLAVE
        referencia_pago: str | None = None,
    ) -> dict:
        headers = EmailService._get_headers()

        referencia_html = ""
        if referencia_pago:
            referencia_html = f"<p><strong>Referencia:</strong> {referencia_pago}</p>"

        html_content = f"""
        <html>
            <body style="font-family: Arial; padding: 20px;">
                <h2>Pago confirmado</h2>

                <p>Hola <strong>{destinatario_nombre}</strong>,</p>

                <p>Tu pago fue registrado correctamente.</p>

                <p><strong>Solicitud:</strong> #{solicitud_id}</p>
                <p><strong>Monto:</strong> {moneda} {total:.2f}</p>
                <p><strong>Método:</strong> {metodo_pago}</p>
                {referencia_html}

                <p>Adjuntamos tu factura en PDF.</p>
            </body>
        </html>
        """

        # 🔥 CONVERTIR PDF A BASE64
        pdf_base64 = base64.b64encode(pdf_bytes).decode("utf-8")

        payload = {
            "sender": {
                "name": settings.BREVO_SENDER_NAME,
                "email": settings.BREVO_SENDER_EMAIL,
            },
            "to": [
                {
                    "email": destinatario_email,
                    "name": destinatario_nombre,
                }
            ],
            "subject": f"Factura - Solicitud #{solicitud_id}",
            "htmlContent": html_content,
            "attachment": [
                {
                    "name": f"factura_pago_solicitud_{solicitud_id}.pdf",
                    "content": pdf_base64,  # 🔥 AQUÍ ESTÁ LA SOLUCIÓN
                }
            ],
        }

        response = requests.post(
            EmailService.BREVO_URL,
            json=payload,
            headers=headers,
            timeout=30,
        )

        if response.status_code not in (200, 201, 202):
            raise Exception(f"Error al enviar factura por email: {response.text}")

        return response.json() if response.text else {"message": "Factura enviada"}