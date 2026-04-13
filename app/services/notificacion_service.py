import json
import math
from datetime import datetime
from typing import Any, List

from sqlalchemy.orm import Session

from app.modules.talleres.model import Taller
from app.modules.solicitudes.model import (
    SolicitudEmergencia,
    SolicitudCandidataTaller,
    SolicitudMetrica,
)
from app.modules.usuarios.model import Notificacion, UsuarioPushToken
from app.services.push_service import enviar_push


def calcular_distancia_km(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    """
    Calcula distancia entre dos coordenadas usando Haversine.
    """
    radio_tierra_km = 6371.0

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return radio_tierra_km * c


def obtener_limite_por_prioridad(prioridad: str | None) -> int:
    """
    Define cuántos talleres se notifican según prioridad.
    """
    prioridad_normalizada = (prioridad or "media").strip().lower()

    if prioridad_normalizada == "baja":
        return 5
    if prioridad_normalizada == "media":
        return 8
    if prioridad_normalizada == "alta":
        return 12
    if prioridad_normalizada == "critica":
        return 15

    return 8


def obtener_talleres_base(db: Session) -> List[Taller]:
    return (
        db.query(Taller)
        .filter(
            Taller.activo == True,
            Taller.disponible == True,
            Taller.estado_aprobacion == "aprobado",
        )
        .all()
    )


def obtener_talleres_candidatos(
    db: Session,
    solicitud: SolicitudEmergencia,
    km_extra: int = 0,
) -> List[dict[str, Any]]:
    """
    Obtiene talleres candidatos:
    - activos
    - disponibles
    - aprobados
    - con ubicación válida
    - dentro de su radio de cobertura (+ km_extra si aplica)
    - ordenados por cercanía
    """

    print("\n" + "=" * 80)
    print("🔎 INICIANDO EVALUACIÓN DE TALLERES CANDIDATOS")
    print(
        f"📍 Solicitud #{solicitud.id} | "
        f"lat={solicitud.latitud} lon={solicitud.longitud} | "
        f"prioridad={solicitud.prioridad} | km_extra={km_extra}"
    )

    talleres = obtener_talleres_base(db)
    print(f"📦 Talleres activos + disponibles + aprobados encontrados: {len(talleres)}")

    candidatos: List[dict[str, Any]] = []

    for taller in talleres:
        print("-" * 80)
        print(
            f"🏪 Taller ID={taller.id} | nombre={taller.nombre} | usuario_id={taller.usuario_id}"
        )
        print(
            f"   📌 Ubicación taller: lat={taller.latitud} lon={taller.longitud} | "
            f"radio_base={taller.radio_cobertura_km} km | km_extra={km_extra}"
        )

        if taller.latitud is None or taller.longitud is None:
            print("   ❌ DESCARTADO: el taller no tiene ubicación válida.")
            continue

        distancia_km = calcular_distancia_km(
            solicitud.latitud,
            solicitud.longitud,
            taller.latitud,
            taller.longitud,
        )

        distancia_km = round(distancia_km, 2)
        radio_base = taller.radio_cobertura_km or 0
        radio_permitido = radio_base + km_extra

        print(
            f"   📏 Distancia solicitud -> taller: {distancia_km} km | "
            f"radio_base={radio_base} km | radio_permitido={radio_permitido} km"
        )

        if distancia_km <= radio_permitido:
            fuera_radio_original = distancia_km > radio_base

            if fuera_radio_original:
                print("   ⚠️ CALIFICA SOLO POR BÚSQUEDA EXTENDIDA (+10 km).")
            else:
                print("   ✅ CALIFICA: está dentro de su cobertura normal.")

            candidatos.append(
                {
                    "taller": taller,
                    "distancia_km": distancia_km,
                    "fuera_radio_original": fuera_radio_original,
                    "radio_base": radio_base,
                    "radio_permitido": radio_permitido,
                }
            )
        else:
            print("   ❌ DESCARTADO: está fuera del radio permitido.")

    candidatos.sort(key=lambda item: item["distancia_km"])

    print("-" * 80)
    print(f"✅ Total de candidatos válidos: {len(candidatos)}")
    if candidatos:
        print("📋 Orden final por cercanía:")
        for idx, item in enumerate(candidatos, start=1):
            taller = item["taller"]
            print(
                f"   {idx}. Taller ID={taller.id} | nombre={taller.nombre} | "
                f"distancia={item['distancia_km']} km | "
                f"fuera_radio_original={item['fuera_radio_original']}"
            )
    print("=" * 80 + "\n")

    return candidatos


def _obtener_o_crear_metrica(
    db: Session,
    solicitud_id: int,
) -> SolicitudMetrica:
    metrica = (
        db.query(SolicitudMetrica)
        .filter(SolicitudMetrica.solicitud_id == solicitud_id)
        .first()
    )
    if not metrica:
        metrica = SolicitudMetrica(solicitud_id=solicitud_id)
        db.add(metrica)
        db.flush()
    return metrica


async def notificar_cliente_sin_talleres(
    db: Session,
    solicitud: SolicitudEmergencia,
) -> None:
    """
    Notifica al cliente que no se encontraron talleres por el momento.
    """
    titulo = "No encontramos talleres disponibles"
    mensaje = (
        "No encontramos talleres disponibles por el momento. "
        "Seguiremos buscando y te notificaremos cuando encontremos uno."
    )

    print("\n📣 NOTIFICANDO AL CLIENTE QUE NO HAY TALLERES DISPONIBLES...")

    notificacion = Notificacion(
        usuario_id=solicitud.cliente_id,
        solicitud_id=solicitud.id,
        titulo=titulo,
        mensaje=mensaje,
        tipo="sin_talleres",
        canal="web_push",
        data_json=json.dumps(
            {
                "tipo": "sin_talleres",
                "solicitud_id": solicitud.id,
                "url": "/mis-solicitudes",
            }
        ),
        leida=False,
        enviada=True,
    )
    db.add(notificacion)

    solicitud.estado_asignacion = "sin_taller"

    metrica = _obtener_o_crear_metrica(db, solicitud.id)
    metrica.cantidad_notificados = 0
    metrica.hubo_busqueda_expandida = True

    db.commit()

    tokens_db = (
        db.query(UsuarioPushToken)
        .filter(
            UsuarioPushToken.usuario_id == solicitud.cliente_id,
            UsuarioPushToken.activo == True,
        )
        .all()
    )

    token_list = [token.token for token in tokens_db if token.token]
    print(f"   🔑 Tokens cliente encontrados: {len(token_list)}")

    if not token_list:
        print("   ⚠️ El cliente no tiene tokens activos. Solo se guardó en BD.")
        return

    try:
        resultado = await enviar_push(
            tokens=token_list,
            title=titulo,
            body=mensaje,
            data={
                "tipo": "sin_talleres",
                "solicitud_id": str(solicitud.id),
                "url": "/mis-solicitudes",
            },
        )
        print(
            f"   ✅ Push cliente enviado. success={resultado.get('success')} "
            f"| failure={resultado.get('failure')}"
        )
    except Exception as e:
        print(f"   ❌ Error enviando push al cliente: {e}")


async def notificar_talleres_seleccionados(
    db: Session,
    solicitud: SolicitudEmergencia,
    seleccionados: List[dict[str, Any]],
    busqueda_expandida: bool,
) -> int:
    """
    Guarda notificaciones en BD, actualiza candidatas y envía push a los talleres seleccionados.
    """
    titulo = "Nueva solicitud de emergencia"
    total_tokens = 0
    now = datetime.utcnow()

    print("\n💾 GUARDANDO NOTIFICACIONES EN BD...")

    metrica = _obtener_o_crear_metrica(db, solicitud.id)
    metrica.cantidad_notificados = len(seleccionados)
    metrica.hubo_busqueda_expandida = busqueda_expandida

    if seleccionados and not metrica.fecha_primer_contacto:
        metrica.fecha_primer_contacto = now

    for item in seleccionados:
        taller: Taller = item["taller"]
        distancia_km = item["distancia_km"]
        fuera_radio_original = item["fuera_radio_original"]

        mensaje_base = (
            f"Se registró la solicitud #{solicitud.id}. "
            f"Prioridad: {solicitud.prioridad or 'media'}."
        )

        if fuera_radio_original:
            mensaje_base += " Solicitud fuera de tu radio habitual, enviada por búsqueda extendida."

        print(
            f"   ➕ Guardando notificación para taller ID={taller.id} "
            f"| usuario_id={taller.usuario_id} | distancia={distancia_km} km"
        )

        notificacion = Notificacion(
            usuario_id=taller.usuario_id,
            solicitud_id=solicitud.id,
            titulo=titulo,
            mensaje=f"{mensaje_base} Distancia aprox: {distancia_km} km.",
            tipo="solicitud",
            canal="web_push",
            data_json=json.dumps(
                {
                    "tipo": "solicitud",
                    "solicitud_id": solicitud.id,
                    "url": "/taller/dashboard",
                    "distancia_km": distancia_km,
                    "prioridad": solicitud.prioridad or "media",
                    "fuera_radio_original": fuera_radio_original,
                    "busqueda_expandida": busqueda_expandida,
                }
            ),
            leida=False,
            enviada=True,
        )
        db.add(notificacion)

        candidata = (
            db.query(SolicitudCandidataTaller)
            .filter(
                SolicitudCandidataTaller.solicitud_id == solicitud.id,
                SolicitudCandidataTaller.taller_id == taller.id,
            )
            .first()
        )
        if candidata:
            candidata.notificado = True
            candidata.fecha_notificacion = now
            candidata.estado = "notificado"

    if seleccionados:
        solicitud.estado_asignacion = "notificada"
    else:
        solicitud.estado_asignacion = "sin_taller"

    db.commit()
    print("✅ Notificaciones guardadas en BD y candidatas actualizadas.\n")

    print("📲 ENVIANDO PUSH A LOS TALLERES SELECCIONADOS...")
    for item in seleccionados:
        taller: Taller = item["taller"]
        distancia_km = item["distancia_km"]
        fuera_radio_original = item["fuera_radio_original"]

        print("-" * 80)
        print(
            f"🏪 Taller ID={taller.id} | nombre={taller.nombre} | usuario_id={taller.usuario_id}"
        )

        tokens_db = (
            db.query(UsuarioPushToken)
            .filter(
                UsuarioPushToken.usuario_id == taller.usuario_id,
                UsuarioPushToken.activo == True,
            )
            .all()
        )

        token_list = [token.token for token in tokens_db if token.token]
        print(f"   🔑 Tokens activos encontrados: {len(token_list)}")

        if not token_list:
            print("   ⚠️ No tiene tokens activos. No se enviará push.")
            continue

        total_tokens += len(token_list)

        if fuera_radio_original:
            body = (
                f"Solicitud #{solicitud.id} cercana a tu zona, "
                f"pero fuera de tu radio habitual. "
                f"Prioridad: {solicitud.prioridad or 'media'}."
            )
        else:
            body = (
                f"Solicitud #{solicitud.id} dentro de tu cobertura. "
                f"Prioridad: {solicitud.prioridad or 'media'}."
            )

        try:
            resultado = await enviar_push(
                tokens=token_list,
                title=titulo,
                body=body,
                data={
                    "tipo": "solicitud",
                    "solicitud_id": str(solicitud.id),
                    "url": "/taller/dashboard",
                    "distancia_km": str(distancia_km),
                    "prioridad": str(solicitud.prioridad or "media"),
                    "fuera_radio_original": str(fuera_radio_original).lower(),
                    "busqueda_expandida": str(busqueda_expandida).lower(),
                },
            )

            print(
                f"   ✅ Push enviado. success={resultado.get('success')} "
                f"| failure={resultado.get('failure')}"
            )
        except Exception as e:
            print(
                f"   ❌ Error enviando push al usuario del taller {taller.id}: {e}"
            )

    return total_tokens


async def notificar_talleres_nueva_solicitud(
    db: Session,
    solicitud: SolicitudEmergencia,
) -> dict[str, Any]:
    """
    1. Busca talleres dentro del radio normal.
    2. Si no hay, busca con +10 km.
    3. Si aun así no hay, notifica al cliente.
    """

    print("\n" + "#" * 80)
    print(f"🚨 INICIANDO NOTIFICACIÓN DE TALLERES PARA SOLICITUD #{solicitud.id}")

    limite = obtener_limite_por_prioridad(solicitud.prioridad)

    print(f"🎯 Prioridad detectada: {solicitud.prioridad or 'media'}")
    print(f"🔢 Límite por prioridad: {limite}")

    print("\n🟢 FASE 1: BÚSQUEDA DENTRO DEL RADIO NORMAL")
    candidatos_normales = obtener_talleres_candidatos(
        db=db,
        solicitud=solicitud,
        km_extra=0,
    )
    seleccionados = candidatos_normales[:limite]

    busqueda_expandida = False

    if not seleccionados:
        print("\n🟡 FASE 2: NO HUBO CANDIDATOS. ACTIVANDO BÚSQUEDA EXTENDIDA (+10 km)")
        candidatos_expandidos = obtener_talleres_candidatos(
            db=db,
            solicitud=solicitud,
            km_extra=10,
        )
        seleccionados = candidatos_expandidos[:limite]
        busqueda_expandida = True

    print(f"\n📨 Talleres seleccionados para notificar: {len(seleccionados)}")

    if not seleccionados:
        print("⚠️ No hay talleres seleccionados ni siquiera con búsqueda extendida.")
        await notificar_cliente_sin_talleres(
            db=db,
            solicitud=solicitud,
        )

        resumen = {
            "prioridad": solicitud.prioridad,
            "limite": limite,
            "notificados": 0,
            "tokens_enviados": 0,
            "busqueda_expandida": True,
            "message": "No se encontraron talleres. Se notificó al cliente.",
        }

        print("\n📊 RESUMEN FINAL DE NOTIFICACIÓN")
        print(resumen)
        print("#" * 80 + "\n")
        return resumen

    total_tokens = await notificar_talleres_seleccionados(
        db=db,
        solicitud=solicitud,
        seleccionados=seleccionados,
        busqueda_expandida=busqueda_expandida,
    )

    resumen = {
        "prioridad": solicitud.prioridad,
        "limite": limite,
        "notificados": len(seleccionados),
        "tokens_enviados": total_tokens,
        "busqueda_expandida": busqueda_expandida,
        "message": "Proceso de notificación completado correctamente.",
    }

    print("\n📊 RESUMEN FINAL DE NOTIFICACIÓN")
    print(resumen)
    print("#" * 80 + "\n")

    return resumen
async def notificar_taller_tecnico_finalizado(
    db: Session,
    solicitud: SolicitudEmergencia,
) -> None:
    print("\n" + "=" * 80)
    print("🔔 INICIANDO NOTIFICACIÓN: TÉCNICO FINALIZADO")

    if not solicitud.taller:
        print("❌ ERROR: La solicitud no tiene taller asignado.")
        print("=" * 80 + "\n")
        return

    if not solicitud.taller.usuario_id:
        print("❌ ERROR: El taller no tiene usuario_id.")
        print("=" * 80 + "\n")
        return

    print(f"📄 Solicitud ID: {solicitud.id}")
    print(f"🏪 Taller ID: {solicitud.taller.id}")
    print(f"👤 Usuario taller ID: {solicitud.taller.usuario_id}")

    titulo = "Técnico finalizó la atención"
    mensaje = (
        f"El técnico asignado a la solicitud #{solicitud.id} marcó su trabajo como finalizado. "
        "Debes registrar el servicio realizado, los materiales y el cobro."
    )

    data_payload = {
        "tipo": "tecnico_finalizado",
        "solicitud_id": str(solicitud.id),
        "url": "/taller/solicitudes-asignadas",
    }

    print("📝 Creando objeto Notificacion...")
    print(f"   📌 Título: {titulo}")
    print(f"   📌 Mensaje: {mensaje}")

    notificacion = Notificacion(
        usuario_id=solicitud.taller.usuario_id,
        solicitud_id=solicitud.id,
        titulo=titulo,
        mensaje=mensaje,
        tipo="tecnico_finalizado",
        canal="web_push",
        data_json=json.dumps(data_payload),
        leida=False,
        enviada=True,
    )

    db.add(notificacion)

    print("💾 Guardando en base de datos...")
    db.commit()
    print("✅ NOTIFICACIÓN GUARDADA CORRECTAMENTE EN BD")

    notis = (
        db.query(Notificacion)
        .filter(
            Notificacion.usuario_id == solicitud.taller.usuario_id,
            Notificacion.solicitud_id == solicitud.id,
            Notificacion.tipo == "tecnico_finalizado",
        )
        .all()
    )
    print(f"🔍 Verificación BD → Notificaciones encontradas: {len(notis)}")

    print("🔎 Buscando tokens push del taller...")
    tokens_db = (
        db.query(UsuarioPushToken)
        .filter(
            UsuarioPushToken.usuario_id == solicitud.taller.usuario_id,
            UsuarioPushToken.activo == True,
        )
        .all()
    )

    token_list = [token.token for token in tokens_db if token.token]
    print(f"🔑 Tokens activos encontrados: {len(token_list)}")

    if not token_list:
        print("⚠️ No hay tokens activos. Solo se guardó la notificación en BD.")
        print("🎉 FIN NOTIFICACIÓN TÉCNICO FINALIZADO")
        print("=" * 80 + "\n")
        return

    try:
        print("📲 Enviando push al taller...")
        resultado = await enviar_push(
            tokens=token_list,
            title=titulo,
            body=mensaje,
            data=data_payload,
        )
        print(
            f"✅ Push enviado correctamente. "
            f"success={resultado.get('success')} | failure={resultado.get('failure')}"
        )
    except Exception as e:
        print(f"❌ Error enviando push al taller: {e}")

    print("🎉 FIN NOTIFICACIÓN TÉCNICO FINALIZADO")
    print("=" * 80 + "\n")

async def notificar_cliente_solicitud_finalizada(
    db: Session,
    solicitud: SolicitudEmergencia,
) -> None:
    print("\n" + "=" * 80)
    print("🔔 INICIANDO NOTIFICACIÓN AL CLIENTE: SOLICITUD FINALIZADA")

    if not solicitud.cliente_id:
        print("❌ ERROR: La solicitud no tiene cliente_id.")
        print("=" * 80 + "\n")
        return

    titulo = "Tu solicitud fue finalizada"
    mensaje = (
        f"La atención de tu solicitud #{solicitud.id} finalizó correctamente. "
        "Ya puedes revisar el servicio realizado y el costo registrado."
    )

    data_payload = {
        "tipo": "solicitud_finalizada_cliente",
        "solicitud_id": str(solicitud.id),
        "url": "/mis-solicitudes",
    }

    notificacion = Notificacion(
        usuario_id=solicitud.cliente_id,
        solicitud_id=solicitud.id,
        titulo=titulo,
        mensaje=mensaje,
        tipo="solicitud_finalizada_cliente",
        canal="web_push",
        data_json=json.dumps(data_payload),
        leida=False,
        enviada=True,
    )

    db.add(notificacion)
    db.commit()

    tokens_db = (
        db.query(UsuarioPushToken)
        .filter(
            UsuarioPushToken.usuario_id == solicitud.cliente_id,
            UsuarioPushToken.activo == True,
        )
        .all()
    )

    token_list = [token.token for token in tokens_db if token.token]
    print(f"🔑 Tokens cliente encontrados: {len(token_list)}")

    if not token_list:
        print("⚠️ El cliente no tiene tokens activos. Solo se guardó en BD.")
        print("=" * 80 + "\n")
        return

    try:
        resultado = await enviar_push(
            tokens=token_list,
            title=titulo,
            body=mensaje,
            data=data_payload,
        )
        print(
            f"✅ Push cliente enviado correctamente. "
            f"success={resultado.get('success')} | failure={resultado.get('failure')}"
        )
    except Exception as e:
        print(f"❌ Error enviando push al cliente: {e}")

    print("🎉 FIN NOTIFICACIÓN AL CLIENTE")
    print("=" * 80 + "\n")

async def notificar_cliente_cambio_estado_tecnico(
    db: Session,
    solicitud: SolicitudEmergencia,
    estado_anterior: str | None,
    estado_nuevo: str | None,
    observacion: str | None = None,
    tiempo_estimado_min: int | None = None,
) -> None:
    print("\n" + "=" * 80)
    print("🔔 INICIANDO NOTIFICACIÓN AL CLIENTE: CAMBIO DE ESTADO TÉCNICO")

    if not solicitud.cliente_id:
        print("❌ ERROR: La solicitud no tiene cliente_id.")
        print("=" * 80 + "\n")
        return

    estado_anterior_norm = (estado_anterior or "").strip().lower()
    estado_nuevo_norm = (estado_nuevo or "").strip().lower()

    print(f"📄 Solicitud ID: {solicitud.id}")
    print(f"👤 Cliente ID: {solicitud.cliente_id}")
    print(f"🔁 Estado anterior: {estado_anterior_norm or 'None'}")
    print(f"🆕 Estado nuevo: {estado_nuevo_norm or 'None'}")

    if not estado_nuevo_norm:
        print("⚠️ No se notificará porque el nuevo estado está vacío.")
        print("=" * 80 + "\n")
        return

    if estado_anterior_norm == estado_nuevo_norm:
        print("⚠️ No se notificará porque el estado no cambió realmente.")
        print("=" * 80 + "\n")
        return

    estados_notificables = {
        "asignado",
        "en_camino",
        "llego_al_cliente",
        "en_diagnostico",
        "en_reparacion",
        "finalizado",
        "cancelado",
    }

    if estado_nuevo_norm not in estados_notificables:
        print(f"⚠️ Estado '{estado_nuevo_norm}' no es notificable al cliente.")
        print("=" * 80 + "\n")
        return

    titulo = ""
    mensaje = ""

    if estado_nuevo_norm == "asignado":
        titulo = "Tu solicitud fue asignada"
        mensaje = (
            f"Tu solicitud #{solicitud.id} ya fue asignada a un técnico. "
            "Pronto recibirás nuevas actualizaciones sobre la atención."
        )

    elif estado_nuevo_norm == "en_camino":
        titulo = "El técnico va en camino"
        mensaje = (
            f"El técnico asignado a tu solicitud #{solicitud.id} ya va en camino."
        )
        if tiempo_estimado_min:
            mensaje += f" Tiempo estimado de llegada: {tiempo_estimado_min} min."

    elif estado_nuevo_norm == "llego_al_cliente":
        titulo = "El técnico llegó a tu ubicación"
        mensaje = (
            f"El técnico asignado a tu solicitud #{solicitud.id} ya llegó al lugar."
        )

    elif estado_nuevo_norm == "en_diagnostico":
        titulo = "Diagnóstico en proceso"
        mensaje = (
            f"El técnico está realizando el diagnóstico de tu solicitud #{solicitud.id}."
        )

    elif estado_nuevo_norm == "en_reparacion":
        titulo = "Reparación en proceso"
        mensaje = (
            f"El técnico está realizando la reparación de tu solicitud #{solicitud.id}."
        )

    elif estado_nuevo_norm == "finalizado":
        titulo = "Atención finalizada"
        mensaje = (
            f"La atención técnica de tu solicitud #{solicitud.id} fue finalizada correctamente."
        )

    elif estado_nuevo_norm == "cancelado":
        titulo = "Atención cancelada"
        mensaje = (
            f"La atención de tu solicitud #{solicitud.id} fue cancelada."
        )

    if observacion and observacion.strip():
        mensaje += f" Observación: {observacion.strip()}"

    data_payload = {
        "tipo": "cambio_estado_tecnico_cliente",
        "solicitud_id": str(solicitud.id),
        "estado_anterior": estado_anterior_norm,
        "estado_nuevo": estado_nuevo_norm,
        "url": "/mis-solicitudes",
    }

    if tiempo_estimado_min is not None:
        data_payload["tiempo_estimado_min"] = str(tiempo_estimado_min)

    if observacion and observacion.strip():
        data_payload["observacion"] = observacion.strip()

    print("📝 Creando notificación en BD...")
    print(f"   📌 Título: {titulo}")
    print(f"   📌 Mensaje: {mensaje}")

    notificacion = Notificacion(
        usuario_id=solicitud.cliente_id,
        solicitud_id=solicitud.id,
        titulo=titulo,
        mensaje=mensaje,
        tipo="cambio_estado_tecnico_cliente",
        canal="web_push",
        data_json=json.dumps(data_payload),
        leida=False,
        enviada=True,
    )

    db.add(notificacion)
    db.commit()

    print("✅ Notificación guardada en BD.")

    tokens_db = (
        db.query(UsuarioPushToken)
        .filter(
            UsuarioPushToken.usuario_id == solicitud.cliente_id,
            UsuarioPushToken.activo == True,
        )
        .all()
    )

    token_list = [token.token for token in tokens_db if token.token]
    print(f"🔑 Tokens cliente encontrados: {len(token_list)}")

    if not token_list:
        print("⚠️ El cliente no tiene tokens activos. Solo se guardó en BD.")
        print("=" * 80 + "\n")
        return

    try:
        resultado = await enviar_push(
            tokens=token_list,
            title=titulo,
            body=mensaje,
            data=data_payload,
        )
        print(
            f"✅ Push cliente enviado correctamente. "
            f"success={resultado.get('success')} | failure={resultado.get('failure')}"
        )
    except Exception as e:
        print(f"❌ Error enviando push al cliente: {e}")

    print("🎉 FIN NOTIFICACIÓN AL CLIENTE POR CAMBIO DE ESTADO")
    print("=" * 80 + "\n")