from typing import Any

from firebase_admin import messaging


async def enviar_push(
    tokens: list[str],
    title: str,
    body: str,
    data: dict[str, str] | None = None,
) -> dict[str, Any]:
    """
    Envía una notificación push a múltiples tokens FCM.
    """

    if not tokens:
        return {
            "success": 0,
            "failure": 0,
            "message": "No hay tokens para enviar.",
        }

    # FCM exige strings en data
    payload_data = {str(k): str(v) for k, v in (data or {}).items()}

    message = messaging.MulticastMessage(
        notification=messaging.Notification(
            title=title,
            body=body,
        ),
        data=payload_data,
        tokens=tokens,
    )

    response = messaging.send_each_for_multicast(message)

    return {
        "success": response.success_count,
        "failure": response.failure_count,
    }