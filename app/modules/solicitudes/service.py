import math
import os
import time
from datetime import datetime
from io import BytesIO
from typing import List, Optional

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session, joinedload

# =========================
# SERVICES
# =========================
from app.services.audio_transcription_service import transcribir_audio_desde_url
from app.services.solicitud_ai_service import analizar_solicitud_con_ia
from app.services.cloudinary_service import (
    upload_file_to_cloudinary,
    upload_bytes_to_cloudinary,
)
from app.services.notificacion_service import (
    notificar_talleres_nueva_solicitud,
    obtener_talleres_candidatos,
    notificar_cliente_solicitud_finalizada,
    notificar_taller_tecnico_finalizado,
)
from app.services.pdf_service import generar_pdf_comprobante_pago
from app.services.email_service import EmailService

# =========================
# MODELS - SOLICITUDES
# =========================
from app.modules.solicitudes.model import (
    SolicitudEmergencia,
    EvidenciaSolicitud,
    HistorialSolicitud,
    SolicitudCandidataTaller,
    SolicitudAsignacion,
    SolicitudAsignacionTecnico,
    SolicitudMetrica,
    SolicitudServicioRealizado,
    SolicitudMaterialUtilizado,
    SolicitudCobro,
)
from app.modules.tecnicos.model import Tecnico
# =========================
# SCHEMAS
# =========================
from app.modules.solicitudes.schema import (
    SolicitudUpdateEstado,
    SolicitudServicioRealizadoCreate,
    SolicitudServicioRealizadoUpdate,
    SolicitudMaterialUtilizadoCreate,
    SolicitudMaterialUtilizadoUpdate,
)

# =========================
# OTROS MODELOS
# =========================
from app.modules.vehiculos.model import Vehiculo
from app.modules.usuarios.model import Usuario, Notificacion
from app.modules.talleres.model import Taller

# =========================
# PAGOS
# =========================
from app.modules.pagos.model import (
    MetodoPago,
    PagoTransaccion,
    PagoHistorial,
    PagoComprobante,
)

ESTADOS_VALIDOS = {
    "pendiente",
    "en_revision",
    "aceptada",
    "rechazada",
    "en_proceso",
    "atendido",
    "finalizado",
    "cancelado",
}

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/jpg",
    "image/heic",
    "image/heif",
    "application/octet-stream",
}

ALLOWED_IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"
}

ALLOWED_AUDIO_TYPES = {
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/mp4",
    "audio/aac",
    "audio/ogg",
    "audio/webm",
    "application/octet-stream",
}

ALLOWED_AUDIO_EXTENSIONS = {
    ".mp3", ".wav", ".m4a", ".aac", ".ogg", ".webm"
}
def _get_solicitud_del_taller(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
) -> SolicitudEmergencia:
    taller = _get_taller_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(
            SolicitudEmergencia.id == solicitud_id,
            SolicitudEmergencia.taller_id == taller.id,
        )
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada o no pertenece a tu taller.",
        )

    return solicitud


def _get_servicio_por_id_del_taller(
    db: Session,
    servicio_id: int,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    taller = _get_taller_by_user(db, usuario_actual)

    servicio = (
        db.query(SolicitudServicioRealizado)
        .join(SolicitudEmergencia, SolicitudEmergencia.id == SolicitudServicioRealizado.solicitud_id)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(
            SolicitudServicioRealizado.id == servicio_id,
            SolicitudEmergencia.taller_id == taller.id,
        )
        .first()
    )

    if not servicio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Servicio no encontrado o no pertenece a tu taller.",
        )

    return servicio


def _get_material_por_id_del_taller(
    db: Session,
    material_id: int,
    usuario_actual: Usuario,
) -> SolicitudMaterialUtilizado:
    taller = _get_taller_by_user(db, usuario_actual)

    material = (
        db.query(SolicitudMaterialUtilizado)
        .join(SolicitudServicioRealizado, SolicitudServicioRealizado.id == SolicitudMaterialUtilizado.servicio_id)
        .join(SolicitudEmergencia, SolicitudEmergencia.id == SolicitudServicioRealizado.solicitud_id)
        .filter(
            SolicitudMaterialUtilizado.id == material_id,
            SolicitudEmergencia.taller_id == taller.id,
        )
        .first()
    )

    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material no encontrado o no pertenece a tu taller.",
        )

    return material


def _recalcular_totales_servicio_y_cobro(
    db: Session,
    servicio: SolicitudServicioRealizado,
) -> None:
    total_materiales = 0.0

    materiales = (
        db.query(SolicitudMaterialUtilizado)
        .filter(SolicitudMaterialUtilizado.servicio_id == servicio.id)
        .all()
    )

    for material in materiales:
        material.subtotal = round(
            float(material.cantidad) * float(material.precio_unitario),
            2,
        )
        total_materiales += material.subtotal

    servicio.total_materiales = round(total_materiales, 2)

    if servicio.requiere_pago:
        servicio.total_referencial = round(
            float(servicio.costo_mano_obra) + float(servicio.total_materiales),
            2,
        )
    else:
        servicio.total_referencial = 0.0

    cobro = (
        db.query(SolicitudCobro)
        .filter(SolicitudCobro.servicio_id == servicio.id)
        .first()
    )

    total = round(float(servicio.total_referencial), 2)

    if not cobro:
        cobro = SolicitudCobro(
            solicitud_id=servicio.solicitud_id,
            servicio_id=servicio.id,
            subtotal=total,
            descuento=0,
            recargo=0,
            total=total,
            moneda="BOB",
            porcentaje_comision=10.0,
            comision_plataforma=0,
            monto_taller=0,
            estado_pago="pendiente",
            detalle_cobro="Cobro generado automáticamente a partir del servicio realizado.",
        )
        db.add(cobro)
    else:
        cobro.subtotal = total
        cobro.servicio_id = servicio.id

        if cobro.descuento is None:
            cobro.descuento = 0

        if cobro.recargo is None:
            cobro.recargo = 0

        if not cobro.moneda:
            cobro.moneda = "BOB"

        if cobro.porcentaje_comision is None:
            cobro.porcentaje_comision = 10.0

    cobro.total = round(
        float(cobro.subtotal) - float(cobro.descuento or 0) + float(cobro.recargo or 0),
        2,
    )

    porcentaje = float(cobro.porcentaje_comision or 0)

    cobro.comision_plataforma = round(
        float(cobro.total) * (porcentaje / 100),
        2,
    )

    cobro.monto_taller = round(
        float(cobro.total) - float(cobro.comision_plataforma),
        2,
    )

def _obtener_solicitud_activa_por_vehiculo(
    db: Session,
    vehiculo_id: int,
) -> Optional[SolicitudEmergencia]:
    estados_activos = {"pendiente", "en_revision", "aceptada", "en_proceso"}
    estados_asignacion_activos = {"buscando", "notificada", "asignada"}

    return (
        db.query(SolicitudEmergencia)
        .filter(
            SolicitudEmergencia.vehiculo_id == vehiculo_id,
            SolicitudEmergencia.activo == True,
            (
                (SolicitudEmergencia.estado.in_(estados_activos)) |
                (SolicitudEmergencia.estado_asignacion.in_(estados_asignacion_activos))
            ),
        )
        .order_by(SolicitudEmergencia.fecha_reporte.desc())
        .first()
    )

def _validate_upload_file(
    file: UploadFile,
    allowed_types: set[str],
    allowed_extensions: set[str],
    label: str,
) -> None:
    filename = (file.filename or "").lower()
    extension = os.path.splitext(filename)[1].lower()
    content_type = (file.content_type or "").lower()

    is_valid_type = content_type in allowed_types
    is_valid_extension = extension in allowed_extensions

    if not is_valid_type and not is_valid_extension:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Formato de {label} no permitido: {file.filename}",
        )


def calcular_tiempo_estimado_min(
    distancia_km: float | None,
    velocidad_promedio_kmh: float = 30.0,
) -> int:
    if not distancia_km or distancia_km <= 0:
        return 5
    return max(1, math.ceil((distancia_km / velocidad_promedio_kmh) * 60))


def _get_taller_by_user(db: Session, usuario_actual: Usuario) -> Taller:
    taller = (
        db.query(Taller)
        .filter(Taller.usuario_id == usuario_actual.id)
        .first()
    )

    if not taller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró un taller asociado al usuario autenticado.",
        )

    return taller


def _build_base_solicitud_query(db: Session):
    return (
        db.query(SolicitudEmergencia)
        .options(
            joinedload(SolicitudEmergencia.evidencias),
            joinedload(SolicitudEmergencia.historial),
            joinedload(SolicitudEmergencia.vehiculo),
            joinedload(SolicitudEmergencia.cliente),
            joinedload(SolicitudEmergencia.taller),
            joinedload(SolicitudEmergencia.candidatas),
            joinedload(SolicitudEmergencia.asignacion),
            joinedload(SolicitudEmergencia.asignacion_tecnico),
            joinedload(SolicitudEmergencia.metricas),
            joinedload(SolicitudEmergencia.servicio_realizado).joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudEmergencia.servicio_realizado).joinedload(SolicitudServicioRealizado.cobro),
            joinedload(SolicitudEmergencia.cobro),
        )
    )


def _crear_historial(
    db: Session,
    solicitud_id: int,
    usuario_id: int | None,
    estado_anterior: str | None,
    estado_nuevo: str,
    accion: str,
    observacion: str | None = None,
) -> None:
    historial = HistorialSolicitud(
        solicitud_id=solicitud_id,
        usuario_id=usuario_id,
        estado_anterior=estado_anterior,
        estado_nuevo=estado_nuevo,
        accion=accion,
        observacion=observacion,
    )
    db.add(historial)


def _crear_evento_historial(
    db: Session,
    solicitud: SolicitudEmergencia,
    accion: str,
    observacion: str,
    usuario_id: int | None = None,
) -> None:
    _crear_historial(
        db=db,
        solicitud_id=solicitud.id,
        usuario_id=usuario_id,
        estado_anterior=solicitud.estado,
        estado_nuevo=solicitud.estado,
        accion=accion,
        observacion=observacion,
    )


def _notificar_cliente_asignacion(
    db: Session,
    solicitud: SolicitudEmergencia,
    taller: Taller,
    tiempo_estimado_min: int,
) -> None:
    notificacion = Notificacion(
        usuario_id=solicitud.cliente_id,
        solicitud_id=solicitud.id,
        titulo="Taller asignado a tu solicitud",
        mensaje=(
            f"Tu solicitud #{solicitud.id} fue asignada al taller '{taller.nombre}'. "
            f"Tiempo estimado de llegada: {tiempo_estimado_min} min."
        ),
        tipo="solicitud_asignada",
        canal="web_push",
        leida=False,
        enviada=True,
    )
    db.add(notificacion)


async def crear_solicitud(
    db: Session,
    cliente_actual: Usuario,
    vehiculo_id: int,
    titulo: Optional[str],
    descripcion: Optional[str],
    latitud: float,
    longitud: float,
    direccion_referencia: Optional[str],
    tipo_problema_reportado: Optional[str],
    nivel_urgencia_reportado: Optional[str],
    texto_adicional: Optional[str],
    imagenes: List[UploadFile],
    audios: List[UploadFile],
) -> SolicitudEmergencia:
    vehiculo = (
        db.query(Vehiculo)
        .filter(
            Vehiculo.id == vehiculo_id,
            Vehiculo.usuario_id == cliente_actual.id,
        )
        .first()
    )

    if not vehiculo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El vehículo no existe o no pertenece al usuario autenticado.",
        )
    solicitud_activa = _obtener_solicitud_activa_por_vehiculo(
        db=db,
        vehiculo_id=vehiculo_id,
    )

    if solicitud_activa:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Ya existe una solicitud activa para este vehículo "
                f"(solicitud #{solicitud_activa.id}). "
                "Debes finalizarla o cancelarla antes de crear una nueva."
            ),
        )

    solicitud = SolicitudEmergencia(
        cliente_id=cliente_actual.id,
        vehiculo_id=vehiculo_id,
        titulo=titulo.strip() if titulo else None,
        descripcion=descripcion.strip() if descripcion else None,
        latitud=latitud,
        longitud=longitud,
        direccion_referencia=direccion_referencia.strip() if direccion_referencia else None,
        tipo_problema_reportado=tipo_problema_reportado.strip() if tipo_problema_reportado else None,
        nivel_urgencia_reportado=nivel_urgencia_reportado.strip() if nivel_urgencia_reportado else None,
        estado="pendiente",
        estado_asignacion="buscando",
    )

    db.add(solicitud)
    db.flush()

    metrica = SolicitudMetrica(
        solicitud_id=solicitud.id,
        cantidad_candidatos=0,
        cantidad_notificados=0,
        hubo_busqueda_expandida=False,
    )
    db.add(metrica)

    orden_actual = 1
    image_urls: list[str] = []
    evidencias_audio_creadas: list[EvidenciaSolicitud] = []

    if texto_adicional and texto_adicional.strip():
        db.add(
            EvidenciaSolicitud(
                solicitud_id=solicitud.id,
                tipo="texto",
                contenido_texto=texto_adicional.strip(),
                orden=orden_actual,
                activo=True,
            )
        )
        orden_actual += 1

    for imagen in imagenes:
        _validate_upload_file(
            file=imagen,
            allowed_types=ALLOWED_IMAGE_TYPES,
            allowed_extensions=ALLOWED_IMAGE_EXTENSIONS,
            label="imagen",
        )

        upload_result = await upload_file_to_cloudinary(
            file=imagen,
            folder=f"solicitudes/{solicitud.id}/imagenes",
            resource_type="image",
        )

        secure_url = upload_result.get("secure_url")

        db.add(
            EvidenciaSolicitud(
                solicitud_id=solicitud.id,
                tipo="imagen",
                url_archivo=secure_url,
                public_id=upload_result.get("public_id"),
                nombre_archivo=imagen.filename,
                mime_type=imagen.content_type,
                orden=orden_actual,
                activo=True,
            )
        )

        if secure_url:
            image_urls.append(secure_url)

        orden_actual += 1

    for audio in audios:
        _validate_upload_file(
            file=audio,
            allowed_types=ALLOWED_AUDIO_TYPES,
            allowed_extensions=ALLOWED_AUDIO_EXTENSIONS,
            label="audio",
        )

        upload_result = await upload_file_to_cloudinary(
            file=audio,
            folder=f"solicitudes/{solicitud.id}/audios",
            resource_type="video",
        )

        secure_url = upload_result.get("secure_url")

        evidencia_audio = EvidenciaSolicitud(
            solicitud_id=solicitud.id,
            tipo="audio",
            url_archivo=secure_url,
            public_id=upload_result.get("public_id"),
            nombre_archivo=audio.filename,
            mime_type=audio.content_type,
            orden=orden_actual,
            activo=True,
        )
        db.add(evidencia_audio)
        evidencias_audio_creadas.append(evidencia_audio)
        orden_actual += 1

    transcripciones_audio: list[str] = []

    for evidencia_audio in evidencias_audio_creadas:
        if evidencia_audio.url_archivo:
            transcripcion = await transcribir_audio_desde_url(evidencia_audio.url_archivo)
            evidencia_audio.transcripcion_audio = transcripcion
            if transcripcion:
                transcripciones_audio.append(transcripcion)

    try:
        analisis_ia = await analizar_solicitud_con_ia(
            descripcion=solicitud.descripcion,
            tipo_problema_reportado=solicitud.tipo_problema_reportado,
            nivel_urgencia_reportado=solicitud.nivel_urgencia_reportado,
            texto_adicional=texto_adicional,
            direccion_referencia=solicitud.direccion_referencia,
            image_urls=image_urls,
            transcripciones_audio=transcripciones_audio,
        )

        solicitud.tipo_problema_reportado = analisis_ia.get(
            "tipo_problema_reportado") or solicitud.tipo_problema_reportado
        solicitud.nivel_urgencia_reportado = analisis_ia.get(
            "nivel_urgencia_reportado") or solicitud.nivel_urgencia_reportado

        solicitud.clasificacion_ia = analisis_ia.get("clasificacion_ia")
        solicitud.prioridad = analisis_ia.get("prioridad")
        solicitud.resumen_ia = analisis_ia.get("resumen_ia")

        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="ANALISIS_IA_COMPLETADO",
            observacion=(
                f"Clasificación: {solicitud.clasificacion_ia or 'sin clasificación'}, "
                f"prioridad: {solicitud.prioridad or 'sin prioridad'}."
            ),
        )
    except Exception as e:
        solicitud.clasificacion_ia = "otro"
        solicitud.prioridad = "media"
        solicitud.resumen_ia = (
            "No se pudo completar el análisis IA automáticamente. "
            f"Error: {str(e)}"
        )

        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="ANALISIS_IA_FALLIDO",
            observacion="Se aplicaron valores por defecto de clasificación y prioridad.",
        )

    _crear_historial(
        db=db,
        solicitud_id=solicitud.id,
        usuario_id=cliente_actual.id,
        estado_anterior=None,
        estado_nuevo="pendiente",
        accion="CREAR_SOLICITUD",
        observacion="Solicitud creada por el cliente.",
    )

    start_time = time.perf_counter()
    candidatos = obtener_talleres_candidatos(db=db, solicitud=solicitud, km_extra=0)
    hubo_busqueda_expandida = False

    if not candidatos:
        candidatos = obtener_talleres_candidatos(db=db, solicitud=solicitud, km_extra=10)
        hubo_busqueda_expandida = True

    tiempo_busqueda_ms = int((time.perf_counter() - start_time) * 1000)

    for idx, item in enumerate(candidatos, start=1):
        db.add(
            SolicitudCandidataTaller(
                solicitud_id=solicitud.id,
                taller_id=item["taller"].id,
                orden_prioridad=idx,
                distancia_km=item["distancia_km"],
                radio_base_km=item["radio_base"],
                radio_permitido_km=item["radio_permitido"],
                fuera_radio_original=item["fuera_radio_original"],
                busqueda_expandida=hubo_busqueda_expandida,
                estado="pendiente",
            )
        )

    metrica.cantidad_candidatos = len(candidatos)
    metrica.tiempo_busqueda_ms = tiempo_busqueda_ms
    metrica.hubo_busqueda_expandida = hubo_busqueda_expandida

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="CANDIDATOS_GENERADOS",
        observacion=(
            f"Se generaron {len(candidatos)} talleres candidatos. "
            f"Búsqueda expandida: {'sí' if hubo_busqueda_expandida else 'no'}."
        ),
    )

    db.commit()
    db.refresh(solicitud)

    try:
        resultado_notificacion = await notificar_talleres_nueva_solicitud(
            db=db,
            solicitud=solicitud,
        )
        print(f"📣 Resultado notificación solicitud #{solicitud.id}: {resultado_notificacion}")

        notificados = resultado_notificacion.get("notificados", 0)

        metrica = (
            db.query(SolicitudMetrica)
            .filter(SolicitudMetrica.solicitud_id == solicitud.id)
            .first()
        )
        solicitud = (
            _build_base_solicitud_query(db)
            .filter(SolicitudEmergencia.id == solicitud.id)
            .first()
        )

        if metrica and solicitud:
            metrica.cantidad_notificados = notificados

            if notificados > 0:
                if not metrica.fecha_primer_contacto:
                    metrica.fecha_primer_contacto = datetime.utcnow()

                _crear_evento_historial(
                    db=db,
                    solicitud=solicitud,
                    accion="TALLERES_NOTIFICADOS",
                    observacion=f"Se notificó a {notificados} talleres candidatos.",
                )
            else:
                _crear_evento_historial(
                    db=db,
                    solicitud=solicitud,
                    accion="SIN_TALLERES_DISPONIBLES",
                    observacion="No se encontraron talleres disponibles para notificar.",
                )

        db.commit()
    except Exception as e:
        print(f"Error notificando talleres para la solicitud {solicitud.id}: {e}")

        solicitud = (
            _build_base_solicitud_query(db)
            .filter(SolicitudEmergencia.id == solicitud.id)
            .first()
        )
        if solicitud:
            _crear_evento_historial(
                db=db,
                solicitud=solicitud,
                accion="ERROR_NOTIFICACION_TALLERES",
                observacion="Ocurrió un error al intentar notificar talleres.",
            )
            db.commit()

    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud.id,
        usuario_actual=cliente_actual,
        validar_propietario=True,
    )


def listar_mis_solicitudes(
    db: Session,
    cliente_actual: Usuario,
):
    return (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.cliente_id == cliente_actual.id)
        .order_by(SolicitudEmergencia.fecha_reporte.desc())
        .all()
    )


def listar_solicitudes_recibidas_taller(
    db: Session,
    usuario_actual: Usuario,
):
    taller = _get_taller_by_user(db, usuario_actual)

    candidatas = (
        db.query(SolicitudCandidataTaller)
        .filter(
            SolicitudCandidataTaller.taller_id == taller.id,
            SolicitudCandidataTaller.notificado == True,
        )
        .order_by(SolicitudCandidataTaller.fecha_notificacion.desc().nullslast())
        .all()
    )

    solicitud_ids = [c.solicitud_id for c in candidatas]
    if not solicitud_ids:
        return []

    return (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id.in_(solicitud_ids))
        .order_by(SolicitudEmergencia.fecha_reporte.desc())
        .all()
    )


def obtener_solicitud_por_id(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
    validar_propietario: bool = True,
) -> SolicitudEmergencia:
    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == solicitud_id)
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada.",
        )

    if validar_propietario and solicitud.cliente_id != usuario_actual.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para ver esta solicitud.",
        )

    return solicitud

def obtener_solicitud_recibida_por_taller(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
) -> SolicitudEmergencia:
    taller = _get_taller_by_user(db, usuario_actual)

    candidata = (
        db.query(SolicitudCandidataTaller)
        .filter(
            SolicitudCandidataTaller.solicitud_id == solicitud_id,
            SolicitudCandidataTaller.taller_id == taller.id,
            SolicitudCandidataTaller.notificado == True,
        )
        .first()
    )

    if not candidata:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta solicitud no fue notificada a tu taller.",
        )

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(
            SolicitudEmergencia.id == solicitud_id,
            SolicitudEmergencia.estado == "pendiente",  # 🔥 AQUÍ LA CLAVE
        )
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La solicitud ya no está disponible para aceptar/rechazar.",
        )

    return solicitud

def aceptar_solicitud_taller(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
    observacion: Optional[str] = None,
) -> SolicitudEmergencia:
    taller = _get_taller_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == solicitud_id)
        .first()
    )

    if not solicitud:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")

    candidata = (
        db.query(SolicitudCandidataTaller)
        .filter(
            SolicitudCandidataTaller.solicitud_id == solicitud_id,
            SolicitudCandidataTaller.taller_id == taller.id,
            SolicitudCandidataTaller.notificado == True,
        )
        .first()
    )

    if not candidata:
        raise HTTPException(
            status_code=403,
            detail="La solicitud no fue notificada a tu taller.",
        )

    if solicitud.asignacion:
        raise HTTPException(
            status_code=409,
            detail="La solicitud ya fue asignada a otro taller.",
        )

    now = datetime.utcnow()
    tiempo_estimado = calcular_tiempo_estimado_min(candidata.distancia_km)

    estado_anterior = solicitud.estado

    candidata.estado = "aceptado"
    candidata.fecha_respuesta = now
    candidata.observacion_respuesta = observacion

    solicitud.taller_id = taller.id
    solicitud.estado = "aceptada"
    solicitud.estado_asignacion = "asignada"
    solicitud.fecha_asignacion = now
    solicitud.tiempo_estimado_min = tiempo_estimado

    asignacion = SolicitudAsignacion(
        solicitud_id=solicitud.id,
        taller_id=taller.id,
        candidata_id=candidata.id,
        tipo_asignacion="automatica",
        estado="activa",
        distancia_km=candidata.distancia_km,
        tiempo_estimado_min=tiempo_estimado,
        observacion=observacion,
        fecha_asignacion=now,
    )
    db.add(asignacion)

    otras_candidatas = (
        db.query(SolicitudCandidataTaller)
        .filter(
            SolicitudCandidataTaller.solicitud_id == solicitud.id,
            SolicitudCandidataTaller.id != candidata.id,
        )
        .all()
    )
    for otra in otras_candidatas:
        if otra.estado not in {"aceptado", "rechazado", "expirado"}:
            otra.estado = "descartado"

    metrica = (
        db.query(SolicitudMetrica)
        .filter(SolicitudMetrica.solicitud_id == solicitud.id)
        .first()
    )
    if metrica:
        metrica.distancia_taller_asignado_km = candidata.distancia_km
        metrica.tiempo_estimado_llegada_min = tiempo_estimado
        metrica.fecha_asignacion = now
        if solicitud.fecha_reporte:
            metrica.tiempo_hasta_asignacion_seg = int(
                (now - solicitud.fecha_reporte).total_seconds()
            )

    _crear_historial(
        db=db,
        solicitud_id=solicitud.id,
        usuario_id=usuario_actual.id,
        estado_anterior=estado_anterior,
        estado_nuevo="aceptada",
        accion="ACEPTAR_SOLICITUD",
        observacion=observacion or "Solicitud aceptada por el taller.",
    )

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="ASIGNACION_CONFIRMADA",
        observacion=(
            f"El taller '{taller.nombre}' aceptó la solicitud. "
            f"ETA estimado: {tiempo_estimado} min."
        ),
        usuario_id=usuario_actual.id,
    )

    _notificar_cliente_asignacion(
        db=db,
        solicitud=solicitud,
        taller=taller,
        tiempo_estimado_min=tiempo_estimado,
    )

    db.commit()

    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud.id,
        usuario_actual=usuario_actual,
        validar_propietario=False,
    )


def rechazar_solicitud_taller(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
    observacion: Optional[str] = None,
) -> SolicitudEmergencia:
    taller = _get_taller_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == solicitud_id)
        .first()
    )

    if not solicitud:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")

    candidata = (
        db.query(SolicitudCandidataTaller)
        .filter(
            SolicitudCandidataTaller.solicitud_id == solicitud_id,
            SolicitudCandidataTaller.taller_id == taller.id,
            SolicitudCandidataTaller.notificado == True,
        )
        .first()
    )

    if not candidata:
        raise HTTPException(
            status_code=403,
            detail="La solicitud no fue notificada a tu taller.",
        )

    if solicitud.asignacion:
        raise HTTPException(
            status_code=409,
            detail="La solicitud ya fue asignada a otro taller.",
        )

    candidata.estado = "rechazado"
    candidata.fecha_respuesta = datetime.utcnow()
    candidata.observacion_respuesta = observacion

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="RECHAZAR_SOLICITUD",
        observacion=observacion or f"El taller '{taller.nombre}' rechazó la solicitud.",
        usuario_id=usuario_actual.id,
    )

    quedan = (
        db.query(SolicitudCandidataTaller)
        .filter(
            SolicitudCandidataTaller.solicitud_id == solicitud.id,
            SolicitudCandidataTaller.estado.in_(["pendiente", "notificado", "visto"]),
        )
        .count()
    )

    if quedan == 0:
        solicitud.estado_asignacion = "sin_taller"

        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="SIN_TALLERES_DISPONIBLES",
            observacion="No quedan talleres pendientes o disponibles para esta solicitud.",
        )

    db.commit()

    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud.id,
        usuario_actual=usuario_actual,
        validar_propietario=False,
    )


def obtener_metricas_solicitud(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
) -> SolicitudMetrica:
    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == solicitud_id)
        .first()
    )

    if not solicitud:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")

    taller = (
        db.query(Taller)
        .filter(Taller.usuario_id == usuario_actual.id)
        .first()
    )

    es_cliente = solicitud.cliente_id == usuario_actual.id
    es_taller_asignado = solicitud.taller_id is not None and taller and solicitud.taller_id == taller.id
    es_taller_notificado = False

    if taller:
        es_taller_notificado = any(c.taller_id == taller.id for c in solicitud.candidatas)

    if not (es_cliente or es_taller_asignado or es_taller_notificado):
        raise HTTPException(status_code=403, detail="No tienes permiso para ver estas métricas.")

    metrica = (
        db.query(SolicitudMetrica)
        .filter(SolicitudMetrica.solicitud_id == solicitud_id)
        .first()
    )

    if not metrica:
        raise HTTPException(status_code=404, detail="No se encontraron métricas para esta solicitud.")

    return metrica

async def actualizar_estado_solicitud(
    db: Session,
    solicitud_id: int,
    payload: SolicitudUpdateEstado,
    usuario_actual: Usuario,
) -> SolicitudEmergencia:
    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == solicitud_id)
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada.",
        )

    if payload.estado not in ESTADOS_VALIDOS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Estado no válido. Estados permitidos: "
                f"{', '.join(sorted(ESTADOS_VALIDOS))}"
            ),
        )

    estado_anterior = solicitud.estado
    solicitud.estado = payload.estado

    if payload.tiempo_estimado_min is not None:
        solicitud.tiempo_estimado_min = payload.tiempo_estimado_min

    if payload.observacion:
        solicitud.observaciones_taller = payload.observacion

    metrica = (
        db.query(SolicitudMetrica)
        .filter(SolicitudMetrica.solicitud_id == solicitud.id)
        .first()
    )

    now = datetime.utcnow()

    if payload.estado == "en_proceso":
        if metrica and not metrica.fecha_inicio_servicio:
            metrica.fecha_inicio_servicio = now

        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="SERVICIO_INICIADO",
            observacion="El taller inició la atención del servicio.",
            usuario_id=usuario_actual.id,
        )

    elif payload.estado == "atendido":
        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="ATENCION_COMPLETADA",
            observacion=(
                payload.observacion
                or "La atención técnica fue completada. Pendiente de cierre final y validación del servicio/cobro."
            ),
            usuario_id=usuario_actual.id,
        )

    elif payload.estado in {"finalizado", "cancelado"}:
        solicitud.fecha_cierre = now
        solicitud.estado_asignacion = "cerrada"

        if metrica:
            metrica.fecha_fin_servicio = now
            if solicitud.fecha_reporte:
                metrica.tiempo_total_atencion_seg = int(
                    (now - solicitud.fecha_reporte).total_seconds()
                )

        if payload.estado == "finalizado":
            _crear_evento_historial(
                db=db,
                solicitud=solicitud,
                accion="SERVICIO_FINALIZADO",
                observacion=(
                    payload.observacion
                    or "La solicitud fue finalizada correctamente. El cliente ya puede revisar el servicio y el costo."
                ),
                usuario_id=usuario_actual.id,
            )
        else:
            _crear_evento_historial(
                db=db,
                solicitud=solicitud,
                accion="SERVICIO_CANCELADO",
                observacion=payload.observacion or "La solicitud fue cancelada.",
                usuario_id=usuario_actual.id,
            )

    _crear_historial(
        db=db,
        solicitud_id=solicitud.id,
        usuario_id=usuario_actual.id,
        estado_anterior=estado_anterior,
        estado_nuevo=payload.estado,
        accion="ACTUALIZAR_ESTADO",
        observacion=payload.observacion,
    )

    db.commit()
    db.refresh(solicitud)

    if payload.estado == "finalizado":
        await notificar_cliente_solicitud_finalizada(
            db=db,
            solicitud=solicitud,
        )

    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud.id,
        usuario_actual=usuario_actual,
        validar_propietario=False,
    )

def listar_solicitudes_asignadas_taller(
    db: Session,
    usuario_actual: Usuario,
):
    taller = _get_taller_by_user(db, usuario_actual)

    return (
        _build_base_solicitud_query(db)
        .filter(
            SolicitudEmergencia.taller_id == taller.id,
            SolicitudEmergencia.activo == True,
        )
        .order_by(
            SolicitudEmergencia.fecha_asignacion.desc().nullslast(),
            SolicitudEmergencia.fecha_reporte.desc(),
        )
        .all()
    )
def asignar_tecnico_a_solicitud(
    db: Session,
    solicitud_id: int,
    tecnico_id: int,
    usuario_actual: Usuario,
    observacion: Optional[str] = None,
    tiempo_estimado_min: Optional[int] = None,
) -> SolicitudEmergencia:
    taller = _get_taller_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(
            SolicitudEmergencia.id == solicitud_id,
            SolicitudEmergencia.taller_id == taller.id,
        )
        .first()
    )

    if not solicitud:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada o no pertenece a tu taller.")

    if solicitud.asignacion_tecnico and solicitud.asignacion_tecnico.activo:
        raise HTTPException(status_code=409, detail="La solicitud ya tiene un técnico asignado.")

    asignacion_tecnico = SolicitudAsignacionTecnico(
        solicitud_id=solicitud.id,
        taller_id=taller.id,
        tecnico_id=tecnico_id,
        estado="asignado",
        observacion=observacion,
        tiempo_estimado_min=tiempo_estimado_min,
        fecha_asignacion=datetime.utcnow(),
        activo=True,
    )
    db.add(asignacion_tecnico)

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="TECNICO_ASIGNADO",
        observacion=f"Se asignó el técnico #{tecnico_id} a la solicitud.",
        usuario_id=usuario_actual.id,
    )

    db.commit()

    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud.id,
        usuario_actual=usuario_actual,
        validar_propietario=False,
    )
ESTADOS_ASIGNACION_TECNICO_VALIDOS = {
    "asignado",
    "en_camino",
    "llego_al_cliente",
    "en_diagnostico",
    "en_reparacion",
    "finalizado",
    "cancelado",
}
async def actualizar_asignacion_tecnico_solicitud(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
    estado: Optional[str] = None,
    observacion: Optional[str] = None,
    tiempo_estimado_min: Optional[int] = None,
    activo: Optional[bool] = None,
) -> SolicitudEmergencia:
    taller = _get_taller_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(
            SolicitudEmergencia.id == solicitud_id,
            SolicitudEmergencia.taller_id == taller.id,
        )
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=404,
            detail="Solicitud no encontrada o no pertenece a tu taller.",
        )

    asignacion_tecnico = solicitud.asignacion_tecnico
    if not asignacion_tecnico:
        raise HTTPException(
            status_code=404,
            detail="La solicitud no tiene técnico asignado.",
        )

    now = datetime.utcnow()

    # ✅ guardamos el estado anterior para comparar luego
    estado_anterior = asignacion_tecnico.estado

    if estado is not None:
        if estado not in ESTADOS_ASIGNACION_TECNICO_VALIDOS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Estado no válido. Permitidos: "
                    f"{', '.join(sorted(ESTADOS_ASIGNACION_TECNICO_VALIDOS))}"
                ),
            )

        asignacion_tecnico.estado = estado

        if estado == "en_camino":
            asignacion_tecnico.fecha_salida = asignacion_tecnico.fecha_salida or now

        elif estado == "llego_al_cliente":
            asignacion_tecnico.fecha_llegada = asignacion_tecnico.fecha_llegada or now

        elif estado == "en_diagnostico":
            asignacion_tecnico.fecha_inicio_diagnostico = (
                asignacion_tecnico.fecha_inicio_diagnostico or now
            )

        elif estado == "en_reparacion":
            asignacion_tecnico.fecha_inicio_reparacion = (
                asignacion_tecnico.fecha_inicio_reparacion or now
            )
            solicitud.estado = "en_proceso"

        elif estado in {"finalizado", "cancelado"}:
            asignacion_tecnico.fecha_fin = asignacion_tecnico.fecha_fin or now

    if observacion is not None:
        asignacion_tecnico.observacion = observacion

    if tiempo_estimado_min is not None:
        asignacion_tecnico.tiempo_estimado_min = tiempo_estimado_min

    if activo is not None:
        asignacion_tecnico.activo = activo

    if asignacion_tecnico.estado == "finalizado":
        solicitud.estado = "atendido"
        solicitud.estado_asignacion = "cerrada"
        solicitud.fecha_cierre = now

    if asignacion_tecnico.estado == "cancelado":
        solicitud.estado = "cancelado"
        solicitud.estado_asignacion = "cerrada"
        solicitud.fecha_cierre = now

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="ACTUALIZAR_ASIGNACION_TECNICO",
        observacion=observacion
        or f"Se actualizó la asignación técnica a estado '{asignacion_tecnico.estado}'.",
        usuario_id=usuario_actual.id,
    )

    db.commit()
    db.refresh(solicitud)

    # ✅ notificar al cliente solo si cambió realmente
    # ✅ y solo para estados relevantes (todos menos 'asignado')
    if (
        estado is not None
        and estado_anterior != asignacion_tecnico.estado
        and asignacion_tecnico.estado in {
            "en_camino",
            "llego_al_cliente",
            "en_diagnostico",
            "en_reparacion",
            "finalizado",
            "cancelado",
        }
    ):
        await notificar_cliente_cambio_estado_tecnico(
            db=db,
            solicitud=solicitud,
            estado_anterior=estado_anterior,
            estado_nuevo=asignacion_tecnico.estado,
            observacion=asignacion_tecnico.observacion,
            tiempo_estimado_min=asignacion_tecnico.tiempo_estimado_min,
        )

    # ✅ esta notificación al taller la mantienes
    if asignacion_tecnico.estado == "finalizado":
        await notificar_taller_tecnico_finalizado(
            db=db,
            solicitud=solicitud,
        )

    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud.id,
        usuario_actual=usuario_actual,
        validar_propietario=False,
    )

def crear_servicio_realizado(
    db: Session,
    solicitud_id: int,
    payload: SolicitudServicioRealizadoCreate,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    solicitud = _get_solicitud_del_taller(db, solicitud_id, usuario_actual)

    if solicitud.servicio_realizado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La solicitud ya tiene un servicio realizado registrado.",
        )

    servicio = SolicitudServicioRealizado(
        solicitud_id=solicitud.id,
        tecnico_id=payload.tecnico_id,
        descripcion_trabajo=payload.descripcion_trabajo.strip(),
        diagnostico=payload.diagnostico.strip() if payload.diagnostico else None,
        recomendaciones=payload.recomendaciones.strip() if payload.recomendaciones else None,
        observaciones=payload.observaciones.strip() if payload.observaciones else None,
        requiere_pago=payload.requiere_pago,
        costo_mano_obra=round(float(payload.costo_mano_obra), 2),
        total_materiales=0,
        total_referencial=0,
    )
    db.add(servicio)
    db.flush()

    _recalcular_totales_servicio_y_cobro(db, servicio)

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="SERVICIO_REALIZADO_REGISTRADO",
        observacion="Se registró el servicio realizado y se generó/actualizó el cobro automáticamente.",
        usuario_id=usuario_actual.id,
    )

    db.commit()

    return (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == servicio.id)
        .first()
    )


def obtener_servicio_realizado_por_solicitud(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    solicitud = _get_solicitud_del_taller(db, solicitud_id, usuario_actual)

    if not solicitud.servicio_realizado:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La solicitud aún no tiene servicio realizado.",
        )

    return solicitud.servicio_realizado


def actualizar_servicio_realizado(
    db: Session,
    solicitud_id: int,
    payload: SolicitudServicioRealizadoUpdate,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    solicitud = _get_solicitud_del_taller(db, solicitud_id, usuario_actual)

    servicio = solicitud.servicio_realizado
    if not servicio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La solicitud no tiene servicio realizado.",
        )

    if payload.tecnico_id is not None:
        servicio.tecnico_id = payload.tecnico_id

    if payload.descripcion_trabajo is not None:
        servicio.descripcion_trabajo = payload.descripcion_trabajo.strip()

    if payload.diagnostico is not None:
        servicio.diagnostico = payload.diagnostico.strip() if payload.diagnostico else None

    if payload.recomendaciones is not None:
        servicio.recomendaciones = payload.recomendaciones.strip() if payload.recomendaciones else None

    if payload.observaciones is not None:
        servicio.observaciones = payload.observaciones.strip() if payload.observaciones else None

    if payload.requiere_pago is not None:
        servicio.requiere_pago = payload.requiere_pago

    if payload.costo_mano_obra is not None:
        servicio.costo_mano_obra = round(float(payload.costo_mano_obra), 2)

    _recalcular_totales_servicio_y_cobro(db, servicio)

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="SERVICIO_REALIZADO_ACTUALIZADO",
        observacion="Se actualizó el servicio realizado y se recalculó el cobro.",
        usuario_id=usuario_actual.id,
    )

    db.commit()

    return (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == servicio.id)
        .first()
    )


def agregar_material_a_servicio(
    db: Session,
    servicio_id: int,
    payload: SolicitudMaterialUtilizadoCreate,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    servicio = _get_servicio_por_id_del_taller(db, servicio_id, usuario_actual)

    material = SolicitudMaterialUtilizado(
        servicio_id=servicio.id,
        nombre_material=payload.nombre_material.strip(),
        descripcion=payload.descripcion.strip() if payload.descripcion else None,
        cantidad=payload.cantidad,
        unidad=payload.unidad.strip() if payload.unidad else None,
        precio_unitario=round(float(payload.precio_unitario), 2),
        subtotal=round(float(payload.cantidad) * float(payload.precio_unitario), 2),
    )
    db.add(material)
    db.flush()

    _recalcular_totales_servicio_y_cobro(db, servicio)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == servicio.solicitud_id)
        .first()
    )

    if solicitud:
        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="MATERIAL_AGREGADO_SERVICIO",
            observacion=f"Se agregó el material '{material.nombre_material}' al servicio.",
            usuario_id=usuario_actual.id,
        )

    db.commit()

    return (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == servicio.id)
        .first()
    )


def listar_materiales_de_servicio(
    db: Session,
    servicio_id: int,
    usuario_actual: Usuario,
):
    servicio = _get_servicio_por_id_del_taller(db, servicio_id, usuario_actual)

    return (
        db.query(SolicitudMaterialUtilizado)
        .filter(SolicitudMaterialUtilizado.servicio_id == servicio.id)
        .order_by(SolicitudMaterialUtilizado.fecha_registro.asc())
        .all()
    )


def actualizar_material_de_servicio(
    db: Session,
    material_id: int,
    payload: SolicitudMaterialUtilizadoUpdate,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    material = _get_material_por_id_del_taller(db, material_id, usuario_actual)

    if payload.nombre_material is not None:
        material.nombre_material = payload.nombre_material.strip()

    if payload.descripcion is not None:
        material.descripcion = payload.descripcion.strip() if payload.descripcion else None

    if payload.cantidad is not None:
        material.cantidad = payload.cantidad

    if payload.unidad is not None:
        material.unidad = payload.unidad.strip() if payload.unidad else None

    if payload.precio_unitario is not None:
        material.precio_unitario = round(float(payload.precio_unitario), 2)

    material.subtotal = round(float(material.cantidad) * float(material.precio_unitario), 2)

    servicio = (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == material.servicio_id)
        .first()
    )

    _recalcular_totales_servicio_y_cobro(db, servicio)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == servicio.solicitud_id)
        .first()
    )

    if solicitud:
        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="MATERIAL_ACTUALIZADO_SERVICIO",
            observacion=f"Se actualizó el material '{material.nombre_material}'.",
            usuario_id=usuario_actual.id,
        )

    db.commit()

    return (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == servicio.id)
        .first()
    )


def eliminar_material_de_servicio(
    db: Session,
    material_id: int,
    usuario_actual: Usuario,
) -> SolicitudServicioRealizado:
    material = _get_material_por_id_del_taller(db, material_id, usuario_actual)

    nombre_material = material.nombre_material
    servicio_id = material.servicio_id

    db.delete(material)
    db.flush()

    servicio = (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == servicio_id)
        .first()
    )

    _recalcular_totales_servicio_y_cobro(db, servicio)

    solicitud = (
        _build_base_solicitud_query(db)
        .filter(SolicitudEmergencia.id == servicio.solicitud_id)
        .first()
    )

    if solicitud:
        _crear_evento_historial(
            db=db,
            solicitud=solicitud,
            accion="MATERIAL_ELIMINADO_SERVICIO",
            observacion=f"Se eliminó el material '{nombre_material}' del servicio.",
            usuario_id=usuario_actual.id,
        )

    db.commit()

    return (
        db.query(SolicitudServicioRealizado)
        .options(
            joinedload(SolicitudServicioRealizado.materiales),
            joinedload(SolicitudServicioRealizado.cobro),
        )
        .filter(SolicitudServicioRealizado.id == servicio.id)
        .first()
    )


def obtener_cobro_por_solicitud(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
) -> SolicitudCobro:
    solicitud = _get_solicitud_del_taller(db, solicitud_id, usuario_actual)

    if not solicitud.cobro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La solicitud aún no tiene cobro generado.",
        )

    return solicitud.cobro

async def registrar_pago_cobro(
    db: Session,
    solicitud_id: int,
    metodo_pago_id: int,
    referencia_pago: Optional[str],
    observacion: Optional[str],
    comprobante: Optional[UploadFile],
    usuario_actual: Usuario,
) -> SolicitudCobro:
    solicitud = (
        db.query(SolicitudEmergencia)
        .options(
            joinedload(SolicitudEmergencia.cliente),
            joinedload(SolicitudEmergencia.servicio_realizado).joinedload(
                SolicitudServicioRealizado.materiales
            ),
        )
        .filter(SolicitudEmergencia.id == solicitud_id)
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Solicitud no encontrada.",
        )

    cobro = (
        db.query(SolicitudCobro)
        .filter(SolicitudCobro.solicitud_id == solicitud_id)
        .first()
    )

    if not cobro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No existe cobro generado para esta solicitud.",
        )

    if cobro.estado_pago == "pagado":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El cobro ya fue registrado como pagado.",
        )

    metodo = (
        db.query(MetodoPago)
        .filter(
            MetodoPago.id == metodo_pago_id,
            MetodoPago.activo == True,
        )
        .first()
    )

    if not metodo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Método de pago no válido o inactivo.",
        )

    comprobante_url = None
    comprobante_public_id = None
    comprobante_filename = None
    comprobante_mime = None

    if comprobante is not None:
        upload_result = await upload_file_to_cloudinary(
            file=comprobante,
            folder=f"solicitudes/{solicitud_id}/pagos",
            resource_type="image",
        )
        comprobante_url = upload_result.get("secure_url")
        comprobante_public_id = upload_result.get("public_id")
        comprobante_filename = comprobante.filename
        comprobante_mime = comprobante.content_type

    estado_anterior = cobro.estado_pago

    # =========================
    # ASEGURAR DATOS DE COBRO Y COMISIÓN
    # =========================
    if cobro.subtotal is None:
        cobro.subtotal = 0

    if cobro.descuento is None:
        cobro.descuento = 0

    if cobro.recargo is None:
        cobro.recargo = 0

    if not cobro.moneda:
        cobro.moneda = "BOB"

    if cobro.porcentaje_comision is None:
        cobro.porcentaje_comision = 10.0

    cobro.total = round(
        float(cobro.subtotal) - float(cobro.descuento or 0) + float(cobro.recargo or 0),
        2,
    )

    porcentaje = float(cobro.porcentaje_comision or 0)

    cobro.comision_plataforma = round(
        float(cobro.total) * (porcentaje / 100),
        2,
    )

    cobro.monto_taller = round(
        float(cobro.total) - float(cobro.comision_plataforma),
        2,
    )

    # =========================
    # ACTUALIZAR COBRO COMO PAGADO
    # =========================
    cobro.metodo_pago_id = metodo.id
    cobro.metodo_pago = metodo.codigo
    cobro.referencia_pago = referencia_pago.strip() if referencia_pago else None

    if comprobante_url:
        cobro.comprobante_url = comprobante_url

    cobro.estado_pago = "pagado"
    cobro.fecha_pago = datetime.utcnow()

    # =========================
    # TRANSACCIÓN PRINCIPAL DEL PAGO
    # =========================
    transaccion_pago = PagoTransaccion(
        cobro_id=cobro.id,
        metodo_pago_id=metodo.id,
        usuario_id=usuario_actual.id,
        proveedor=metodo.proveedor,
        tipo="pago",
        monto=cobro.total,
        moneda=cobro.moneda,
        estado="exitoso",
        referencia_externa=referencia_pago.strip() if referencia_pago else None,
        mensaje_respuesta="Pago registrado manualmente desde el sistema.",
        confirmada=True,
        fecha_confirmacion=datetime.utcnow(),
    )
    db.add(transaccion_pago)

    # =========================
    # TRANSACCIÓN DE COMISIÓN PLATAFORMA
    # =========================
    transaccion_comision = PagoTransaccion(
        cobro_id=cobro.id,
        metodo_pago_id=metodo.id,
        usuario_id=usuario_actual.id,
        proveedor=metodo.proveedor,
        tipo="comision_plataforma",
        monto=cobro.comision_plataforma,
        moneda=cobro.moneda,
        estado="exitoso",
        referencia_externa=referencia_pago.strip() if referencia_pago else None,
        mensaje_respuesta="Comisión de plataforma calculada automáticamente.",
        confirmada=True,
        fecha_confirmacion=datetime.utcnow(),
    )
    db.add(transaccion_comision)

    # =========================
    # TRANSACCIÓN DE MONTO PARA TALLER
    # =========================
    transaccion_taller = PagoTransaccion(
        cobro_id=cobro.id,
        metodo_pago_id=metodo.id,
        usuario_id=usuario_actual.id,
        proveedor=metodo.proveedor,
        tipo="monto_taller",
        monto=cobro.monto_taller,
        moneda=cobro.moneda,
        estado="exitoso",
        referencia_externa=referencia_pago.strip() if referencia_pago else None,
        mensaje_respuesta="Monto neto correspondiente al taller.",
        confirmada=True,
        fecha_confirmacion=datetime.utcnow(),
    )
    db.add(transaccion_taller)

    # =========================
    # HISTORIAL
    # =========================
    historial = PagoHistorial(
        cobro_id=cobro.id,
        usuario_id=usuario_actual.id,
        estado_anterior=estado_anterior,
        estado_nuevo="pagado",
        accion="PAGO_REGISTRADO",
        observacion=observacion.strip() if observacion else None,
        referencia_externa=referencia_pago.strip() if referencia_pago else None,
    )
    db.add(historial)

    # =========================
    # COMPROBANTE DEL CLIENTE
    # =========================
    if comprobante_url:
        pago_comprobante_cliente = PagoComprobante(
            cobro_id=cobro.id,
            usuario_id=usuario_actual.id,
            tipo="comprobante_cliente",
            url_archivo=comprobante_url,
            public_id=comprobante_public_id,
            nombre_archivo=comprobante_filename,
            mime_type=comprobante_mime,
            descripcion="Comprobante adjuntado por el usuario al registrar el pago.",
        )
        db.add(pago_comprobante_cliente)

    db.commit()
    db.refresh(cobro)

    try:
        servicio = getattr(solicitud, "servicio_realizado", None)
        materiales = getattr(servicio, "materiales", []) if servicio else []

        pdf_buffer = generar_pdf_comprobante_pago(
            solicitud=solicitud,
            cobro=cobro,
            servicio=servicio,
            materiales=materiales,
            usuario=usuario_actual,
        )

        upload_pdf = await upload_bytes_to_cloudinary(
            file_bytes=pdf_buffer.getvalue(),
            filename=f"factura_pago_solicitud_{solicitud_id}.pdf",
            folder=f"solicitudes/{solicitud_id}/facturas",
            resource_type="raw",
        )

        pdf_url = upload_pdf.get("secure_url")
        pdf_public_id = upload_pdf.get("public_id")

        if pdf_url:
            pago_comprobante_pdf = PagoComprobante(
                cobro_id=cobro.id,
                usuario_id=usuario_actual.id,
                tipo="factura_pdf",
                url_archivo=pdf_url,
                public_id=pdf_public_id,
                nombre_archivo=f"factura_pago_solicitud_{solicitud_id}.pdf",
                mime_type="application/pdf",
                descripcion="Factura o comprobante PDF generado automáticamente por el sistema.",
            )
            db.add(pago_comprobante_pdf)
            db.commit()

            cliente = getattr(solicitud, "cliente", None)
            cliente_email = getattr(cliente, "email", None)
            cliente_nombre = (
                getattr(cliente, "nombre", None)
                or getattr(cliente, "nombres", None)
                or getattr(cliente, "username", None)
                or "Cliente"
            )

            if cliente_email:
                try:
                    pdf_bytes = pdf_buffer.getvalue()
                    EmailService.enviar_factura_pago(
                        destinatario_email=cliente_email,
                        destinatario_nombre=cliente_nombre,
                        solicitud_id=solicitud.id,
                        total=float(cobro.total),
                        moneda=cobro.moneda or "BOB",
                        metodo_pago=cobro.metodo_pago or "No especificado",
                        pdf_bytes=pdf_bytes,
                        referencia_pago=cobro.referencia_pago,
                    )
                except Exception as email_error:
                    print(
                        f"Error enviando factura por correo para cobro #{cobro.id}: {str(email_error)}"
                    )

    except Exception as e:
        print(f"Error generando o subiendo PDF del cobro #{cobro.id}: {str(e)}")

    db.refresh(cobro)
    return cobro
def _get_tecnico_by_user(db: Session, usuario_actual: Usuario):
    tecnico = (
        db.query(Tecnico)
        .filter(Tecnico.usuario_id == usuario_actual.id)
        .first()
    )

    if not tecnico:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró un técnico asociado al usuario autenticado.",
        )

    return tecnico


def listar_mis_asignaciones_tecnico(
    db: Session,
    usuario_actual: Usuario,
):
    tecnico = _get_tecnico_by_user(db, usuario_actual)

    return (
        _build_base_solicitud_query(db)
        .join(
            SolicitudAsignacionTecnico,
            SolicitudAsignacionTecnico.solicitud_id == SolicitudEmergencia.id,
        )
        .filter(
            SolicitudAsignacionTecnico.tecnico_id == tecnico.id,
            SolicitudAsignacionTecnico.activo == True,
            SolicitudEmergencia.activo == True,
        )
        .order_by(
            SolicitudAsignacionTecnico.fecha_asignacion.desc(),
            SolicitudEmergencia.fecha_reporte.desc(),
        )
        .all()
    )


def obtener_asignacion_tecnico_por_solicitud(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
) -> SolicitudEmergencia:
    tecnico = _get_tecnico_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .join(
            SolicitudAsignacionTecnico,
            SolicitudAsignacionTecnico.solicitud_id == SolicitudEmergencia.id,
        )
        .filter(
            SolicitudEmergencia.id == solicitud_id,
            SolicitudAsignacionTecnico.tecnico_id == tecnico.id,
            SolicitudAsignacionTecnico.activo == True,
        )
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontró una asignación para este técnico.",
        )

    return solicitud


async def actualizar_estado_mi_asignacion_tecnico(
    db: Session,
    solicitud_id: int,
    usuario_actual: Usuario,
    estado: Optional[str] = None,
    observacion: Optional[str] = None,
    tiempo_estimado_min: Optional[int] = None,
) -> SolicitudEmergencia:
    tecnico = _get_tecnico_by_user(db, usuario_actual)

    solicitud = (
        _build_base_solicitud_query(db)
        .join(
            SolicitudAsignacionTecnico,
            SolicitudAsignacionTecnico.solicitud_id == SolicitudEmergencia.id,
        )
        .filter(
            SolicitudEmergencia.id == solicitud_id,
            SolicitudAsignacionTecnico.tecnico_id == tecnico.id,
            SolicitudAsignacionTecnico.activo == True,
        )
        .first()
    )

    if not solicitud:
        raise HTTPException(
            status_code=404,
            detail="Solicitud no encontrada o no pertenece a este técnico.",
        )

    asignacion_tecnico = solicitud.asignacion_tecnico
    if not asignacion_tecnico:
        raise HTTPException(
            status_code=404,
            detail="La solicitud no tiene asignación técnica.",
        )

    now = datetime.utcnow()

    if estado is not None:
        if estado not in ESTADOS_ASIGNACION_TECNICO_VALIDOS:
            raise HTTPException(
                status_code=400,
                detail=f"Estado no válido. Permitidos: {', '.join(sorted(ESTADOS_ASIGNACION_TECNICO_VALIDOS))}",
            )

        asignacion_tecnico.estado = estado

        if estado == "en_camino":
            asignacion_tecnico.fecha_salida = asignacion_tecnico.fecha_salida or now
        elif estado == "llego_al_cliente":
            asignacion_tecnico.fecha_llegada = asignacion_tecnico.fecha_llegada or now
        elif estado == "en_diagnostico":
            asignacion_tecnico.fecha_inicio_diagnostico = asignacion_tecnico.fecha_inicio_diagnostico or now
        elif estado == "en_reparacion":
            asignacion_tecnico.fecha_inicio_reparacion = asignacion_tecnico.fecha_inicio_reparacion or now
            solicitud.estado = "en_proceso"
        elif estado in {"finalizado", "cancelado"}:
            asignacion_tecnico.fecha_fin = asignacion_tecnico.fecha_fin or now

    if observacion is not None:
        asignacion_tecnico.observacion = observacion

    if tiempo_estimado_min is not None:
        asignacion_tecnico.tiempo_estimado_min = tiempo_estimado_min

    if asignacion_tecnico.estado == "finalizado":
        solicitud.estado = "atendido"
        solicitud.estado_asignacion = "cerrada"
        solicitud.fecha_cierre = now

    if asignacion_tecnico.estado == "cancelado":
        solicitud.estado = "cancelado"
        solicitud.estado_asignacion = "cerrada"
        solicitud.fecha_cierre = now

    _crear_evento_historial(
        db=db,
        solicitud=solicitud,
        accion="ACTUALIZAR_ESTADO_TECNICO",
        observacion=observacion or f"El técnico actualizó su estado a '{asignacion_tecnico.estado}'.",
        usuario_id=usuario_actual.id,
    )

    db.commit()
    db.refresh(solicitud)

    return solicitud