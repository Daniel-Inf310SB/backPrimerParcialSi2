import os
import uuid
import cloudinary.uploader

from fastapi import UploadFile, HTTPException


# =========================
# SUBIR ARCHIVO DESDE UploadFile (IMÁGENES, ETC)
# =========================
async def upload_file_to_cloudinary(
    file: UploadFile,
    folder: str,
    resource_type: str = "auto",
) -> dict:
    try:
        content = await file.read()

        base_name = os.path.splitext(file.filename or "archivo")[0]

        # 🔥 evitar sobrescritura
        unique_name = f"{base_name}_{uuid.uuid4().hex[:8]}"

        result = cloudinary.uploader.upload(
            content,
            folder=folder,
            resource_type=resource_type,
            public_id=unique_name,
            overwrite=True,
        )

        return {
            "secure_url": result.get("secure_url"),
            "public_id": result.get("public_id"),
            "resource_type": result.get("resource_type"),
            "format": result.get("format"),
            "original_filename": result.get("original_filename"),
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error subiendo archivo a Cloudinary: {str(e)}"
        )


# =========================
# SUBIR SOLO IMÁGENES
# =========================
async def upload_image_to_cloudinary(
    file: UploadFile,
    folder: str = "usuarios/perfiles"
) -> str:
    result = await upload_file_to_cloudinary(
        file=file,
        folder=folder,
        resource_type="image",
    )
    return result["secure_url"]


# =========================
# 🔥 SUBIR PDF DESDE BYTES (CORREGIDO)
# =========================
async def upload_bytes_to_cloudinary(
    file_bytes: bytes,
    filename: str,
    folder: str,
    resource_type: str = "raw",
) -> dict:
    try:
        # 🔥 asegurar nombre válido
        safe_filename = filename or "archivo.pdf"

        # 🔥 asegurar extensión .pdf
        if not safe_filename.lower().endswith(".pdf"):
            safe_filename = f"{safe_filename}.pdf"

        # 🔥 quitar extensión para base_name
        base_name = os.path.splitext(safe_filename)[0]

        # 🔥 evitar sobrescritura
        unique_name = f"{base_name}_{uuid.uuid4().hex[:8]}.pdf"

        result = cloudinary.uploader.upload(
            file_bytes,
            folder=folder,
            resource_type=resource_type,  # 🔥 raw para PDF
            public_id=unique_name,        # 👈 AHORA SÍ CON .pdf
            overwrite=True,
        )

        return {
            "secure_url": result.get("secure_url"),
            "public_id": result.get("public_id"),
            "resource_type": result.get("resource_type"),
            "format": result.get("format"),
            "original_filename": result.get("original_filename"),
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error subiendo PDF a Cloudinary: {str(e)}"
        )