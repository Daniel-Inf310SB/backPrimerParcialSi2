import tempfile
import httpx
from openai import OpenAI
import os

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


async def transcribir_audio_desde_url(audio_url: str) -> str | None:
    """
    Descarga el audio temporalmente desde Cloudinary y lo transcribe.
    """
    try:
        async with httpx.AsyncClient(timeout=60) as http_client:
            response = await http_client.get(audio_url)
            response.raise_for_status()

        with tempfile.NamedTemporaryFile(delete=True, suffix=".mp3") as tmp:
            tmp.write(response.content)
            tmp.flush()

            with open(tmp.name, "rb") as f:
                transcript = client.audio.transcriptions.create(
                    model="gpt-4o-transcribe",
                    file=f,
                )

        return transcript.text
    except Exception:
        return None