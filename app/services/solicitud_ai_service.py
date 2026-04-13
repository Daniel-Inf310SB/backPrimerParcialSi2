import json
from typing import Optional

from app.services.openai_client import client


async def analizar_solicitud_con_ia(
    descripcion: Optional[str],
    tipo_problema_reportado: Optional[str],
    nivel_urgencia_reportado: Optional[str],
    texto_adicional: Optional[str],
    direccion_referencia: Optional[str],
    image_urls: list[str],
    transcripciones_audio: list[str],
) -> dict:
    prompt = f"""
Eres un sistema de triage para emergencias vehiculares.

Debes analizar la solicitud y responder SOLO con JSON válido con esta estructura exacta:

{{
  "tipo_problema_reportado": "choque|llanta|bateria|motor|electrico|grua_requerida|otro",
  "nivel_urgencia_reportado": "baja|media|alta|critica",
  "clasificacion_ia": "choque|llanta|bateria|motor|electrico|grua_requerida|otro",
  "prioridad": "baja|media|alta|critica",
  "resumen_ia": "texto breve y claro",
  "requiere_grua": true,
  "senales_detectadas": ["lista", "de", "hallazgos"]
}}

Contexto:
- descripcion: {descripcion or ""}
- tipo_problema_reportado: {tipo_problema_reportado or ""}
- nivel_urgencia_reportado: {nivel_urgencia_reportado or ""}
- texto_adicional: {texto_adicional or ""}
- direccion_referencia: {direccion_referencia or ""}
- transcripciones_audio: {" | ".join([t for t in transcripciones_audio if t])}

Reglas:
- Sé conservador.
- No afirmes lesiones humanas con certeza.
- Si observas humo, fuego, volcamiento o daño severo visible, usa prioridad alta o critica.
- Si parece una llanta pinchada sin riesgo adicional, usa baja o media.
- Si el vehículo parece inmovilizado o gravemente dañado, considera grua_requerida o requiere_grua=true.
- "tipo_problema_reportado" debe representar el problema principal más probable.
- "nivel_urgencia_reportado" debe representar la urgencia general más probable.
- Devuelve SOLO JSON válido, sin markdown.
""".strip()

    content = [
        {
            "type": "input_text",
            "text": prompt,
        }
    ]

    for url in image_urls:
        content.append({
            "type": "input_image",
            "image_url": url,
        })

    response = client.responses.create(
        model="gpt-5.4",
        input=[
            {
                "role": "user",
                "content": content,
            }
        ],
    )

    raw_text = response.output_text.strip()
    return json.loads(raw_text)