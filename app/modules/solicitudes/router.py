from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.usuarios.model import Usuario
from app.modules.solicitudes.schema import (
    SolicitudResponse,
    SolicitudListResponse,
    SolicitudUpdateEstado,
    SolicitudResponderPayload,
    SolicitudMetricaResponse,
    SolicitudAsignarTecnicoPayload,
    SolicitudActualizarAsignacionTecnicoPayload,
    SolicitudServicioRealizadoCreate,
    SolicitudServicioRealizadoUpdate,
    SolicitudServicioRealizadoResponse,
    SolicitudMaterialUtilizadoCreate,
    SolicitudMaterialUtilizadoUpdate,
    SolicitudMaterialUtilizadoResponse,
    SolicitudCobroResponse,
)
from app.modules.solicitudes.service import (
    listar_mis_asignaciones_tecnico,
    obtener_asignacion_tecnico_por_solicitud,
    actualizar_estado_mi_asignacion_tecnico,
)
from app.modules.solicitudes.service import (
    crear_solicitud,
    listar_mis_solicitudes,
    listar_solicitudes_recibidas_taller,
    listar_solicitudes_asignadas_taller,
    obtener_solicitud_por_id,
    obtener_solicitud_recibida_por_taller,
    actualizar_estado_solicitud,
    aceptar_solicitud_taller,
    rechazar_solicitud_taller,
    obtener_metricas_solicitud,
    asignar_tecnico_a_solicitud,
    actualizar_asignacion_tecnico_solicitud,
    crear_servicio_realizado,
    obtener_servicio_realizado_por_solicitud,
    actualizar_servicio_realizado,
    agregar_material_a_servicio,
    listar_materiales_de_servicio,
    actualizar_material_de_servicio,
    eliminar_material_de_servicio,
    obtener_cobro_por_solicitud,
)
from typing import Optional

from fastapi import APIRouter, Depends, Form, File, UploadFile, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.usuarios.model import Usuario
from app.modules.solicitudes.schema import SolicitudCobroResponse
from app.modules.solicitudes.service import registrar_pago_cobro

router = APIRouter(prefix="/solicitudes", tags=["Solicitudes"])


@router.post(
    "/",
    response_model=SolicitudResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una solicitud de emergencia",
)
async def crear_solicitud_route(
    vehiculo_id: int = Form(...),
    titulo: Optional[str] = Form(None),
    descripcion: Optional[str] = Form(None),
    latitud: float = Form(...),
    longitud: float = Form(...),
    direccion_referencia: Optional[str] = Form(None),
    tipo_problema_reportado: Optional[str] = Form(None),
    nivel_urgencia_reportado: Optional[str] = Form(None),
    texto_adicional: Optional[str] = Form(None),
    imagenes: List[UploadFile] = File(default=[]),
    audios: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await crear_solicitud(
        db=db,
        cliente_actual=current_user,
        vehiculo_id=vehiculo_id,
        titulo=titulo,
        descripcion=descripcion,
        latitud=latitud,
        longitud=longitud,
        direccion_referencia=direccion_referencia,
        tipo_problema_reportado=tipo_problema_reportado,
        nivel_urgencia_reportado=nivel_urgencia_reportado,
        texto_adicional=texto_adicional,
        imagenes=imagenes,
        audios=audios,
    )


@router.get(
    "/mis-solicitudes",
    response_model=List[SolicitudListResponse],
    summary="Listar mis solicitudes del cliente",
)
def listar_mis_solicitudes_route(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return listar_mis_solicitudes(db=db, cliente_actual=current_user)


@router.get(
    "/taller/mis-recibidas",
    response_model=List[SolicitudListResponse],
    summary="Listar solicitudes recibidas por el taller",
)
def listar_solicitudes_recibidas_taller_route(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return listar_solicitudes_recibidas_taller(db=db, usuario_actual=current_user)

@router.get(
    "/taller/mis-asignadas",
    response_model=List[SolicitudListResponse],
    summary="Listar solicitudes asignadas al taller",
)

@router.get(
    "/taller/mis-asignadas",
    response_model=List[SolicitudListResponse],
    summary="Listar solicitudes asignadas al taller",
)
def listar_solicitudes_asignadas_taller_route(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return listar_solicitudes_asignadas_taller(
        db=db,
        usuario_actual=current_user,
    )

@router.get(
    "/taller/mis-recibidas/{solicitud_id}",
    response_model=SolicitudResponse,
    summary="Obtener detalle de una solicitud recibida por el taller",
)
def obtener_solicitud_recibida_taller_route(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_solicitud_recibida_por_taller(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
    )


@router.post(
    "/taller/mis-recibidas/{solicitud_id}/aceptar",
    response_model=SolicitudResponse,
    summary="Aceptar solicitud recibida por el taller",
)
def aceptar_solicitud_taller_route(
    solicitud_id: int,
    payload: SolicitudResponderPayload,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return aceptar_solicitud_taller(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
        observacion=payload.observacion,
    )


@router.post(
    "/taller/mis-recibidas/{solicitud_id}/rechazar",
    response_model=SolicitudResponse,
    summary="Rechazar solicitud recibida por el taller",
)
def rechazar_solicitud_taller_route(
    solicitud_id: int,
    payload: SolicitudResponderPayload,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return rechazar_solicitud_taller(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
        observacion=payload.observacion,
    )


@router.get(
    "/{solicitud_id}",
    response_model=SolicitudResponse,
    summary="Obtener detalle de una solicitud",
)
def obtener_solicitud_route(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_solicitud_por_id(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
    )


@router.get(
    "/{solicitud_id}/metricas",
    response_model=SolicitudMetricaResponse,
    summary="Obtener métricas de una solicitud",
)
def obtener_metricas_solicitud_route(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_metricas_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
    )

@router.patch(
    "/{solicitud_id}/estado",
    response_model=SolicitudResponse,
    summary="Actualizar estado de una solicitud",
)
async def actualizar_estado_solicitud_route(
    solicitud_id: int,
    payload: SolicitudUpdateEstado,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await actualizar_estado_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        payload=payload,
        usuario_actual=current_user,
    )

@router.post(
    "/taller/mis-asignadas/{solicitud_id}/asignar-tecnico",
    response_model=SolicitudResponse,
    summary="Asignar técnico a una solicitud del taller",
)
def asignar_tecnico_a_solicitud_route(
    solicitud_id: int,
    payload: SolicitudAsignarTecnicoPayload,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return asignar_tecnico_a_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        tecnico_id=payload.tecnico_id,
        usuario_actual=current_user,
        observacion=payload.observacion,
        tiempo_estimado_min=payload.tiempo_estimado_min,
    )

@router.patch(
    "/taller/mis-asignadas/{solicitud_id}/asignacion-tecnico",
    response_model=SolicitudResponse,
    summary="Actualizar datos de la asignación técnica de una solicitud",
)
async def actualizar_asignacion_tecnico_solicitud_route(
    solicitud_id: int,
    payload: SolicitudActualizarAsignacionTecnicoPayload,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await actualizar_asignacion_tecnico_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
        estado=payload.estado,
        observacion=payload.observacion,
        tiempo_estimado_min=payload.tiempo_estimado_min,
        activo=payload.activo,
    )

@router.post(
    "/taller/mis-asignadas/{solicitud_id}/servicio",
    response_model=SolicitudServicioRealizadoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar servicio realizado de una solicitud",
)
def crear_servicio_realizado_route(
    solicitud_id: int,
    payload: SolicitudServicioRealizadoCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return crear_servicio_realizado(
        db=db,
        solicitud_id=solicitud_id,
        payload=payload,
        usuario_actual=current_user,
    )


@router.get(
    "/taller/mis-asignadas/{solicitud_id}/servicio",
    response_model=SolicitudServicioRealizadoResponse,
    summary="Obtener servicio realizado de una solicitud",
)
def obtener_servicio_realizado_route(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_servicio_realizado_por_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
    )


@router.put(
    "/taller/mis-asignadas/{solicitud_id}/servicio",
    response_model=SolicitudServicioRealizadoResponse,
    summary="Actualizar servicio realizado de una solicitud",
)
def actualizar_servicio_realizado_route(
    solicitud_id: int,
    payload: SolicitudServicioRealizadoUpdate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return actualizar_servicio_realizado(
        db=db,
        solicitud_id=solicitud_id,
        payload=payload,
        usuario_actual=current_user,
    )


@router.post(
    "/taller/servicios/{servicio_id}/materiales",
    response_model=SolicitudServicioRealizadoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Agregar material a un servicio realizado",
)
def agregar_material_a_servicio_route(
    servicio_id: int,
    payload: SolicitudMaterialUtilizadoCreate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return agregar_material_a_servicio(
        db=db,
        servicio_id=servicio_id,
        payload=payload,
        usuario_actual=current_user,
    )


@router.get(
    "/taller/servicios/{servicio_id}/materiales",
    response_model=list[SolicitudMaterialUtilizadoResponse],
    summary="Listar materiales de un servicio realizado",
)
def listar_materiales_de_servicio_route(
    servicio_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return listar_materiales_de_servicio(
        db=db,
        servicio_id=servicio_id,
        usuario_actual=current_user,
    )


@router.put(
    "/taller/materiales/{material_id}",
    response_model=SolicitudServicioRealizadoResponse,
    summary="Actualizar un material de servicio",
)
def actualizar_material_de_servicio_route(
    material_id: int,
    payload: SolicitudMaterialUtilizadoUpdate,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return actualizar_material_de_servicio(
        db=db,
        material_id=material_id,
        payload=payload,
        usuario_actual=current_user,
    )


@router.delete(
    "/taller/materiales/{material_id}",
    response_model=SolicitudServicioRealizadoResponse,
    summary="Eliminar un material de servicio",
)
def eliminar_material_de_servicio_route(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return eliminar_material_de_servicio(
        db=db,
        material_id=material_id,
        usuario_actual=current_user,
    )


@router.get(
    "/taller/mis-asignadas/{solicitud_id}/cobro",
    response_model=SolicitudCobroResponse,
    summary="Obtener cobro automático de una solicitud",
)
def obtener_cobro_por_solicitud_route(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_cobro_por_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
    )


@router.post(
    "/{solicitud_id}/cobro/registrar-pago",
    response_model=SolicitudCobroResponse,
    status_code=status.HTTP_200_OK,
    summary="Registrar pago de una solicitud",
)
async def registrar_pago_cobro_route(
    solicitud_id: int,
    metodo_pago_id: int = Form(...),
    referencia_pago: Optional[str] = Form(None),
    observacion: Optional[str] = Form(None),
    comprobante: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await registrar_pago_cobro(
        db=db,
        solicitud_id=solicitud_id,
        metodo_pago_id=metodo_pago_id,
        referencia_pago=referencia_pago,
        observacion=observacion,
        comprobante=comprobante,
        usuario_actual=current_user,
    )

@router.get(
    "/tecnico/mis-asignaciones",
    response_model=List[SolicitudListResponse],
    summary="Listar asignaciones del técnico autenticado",
)
def listar_mis_asignaciones_tecnico_route(
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return listar_mis_asignaciones_tecnico(
        db=db,
        usuario_actual=current_user,
    )


@router.get(
    "/tecnico/mis-asignaciones/{solicitud_id}",
    response_model=SolicitudResponse,
    summary="Obtener detalle de una asignación del técnico",
)
def obtener_asignacion_tecnico_por_solicitud_route(
    solicitud_id: int,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return obtener_asignacion_tecnico_por_solicitud(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
    )


@router.patch(
    "/tecnico/mis-asignaciones/{solicitud_id}/estado",
    response_model=SolicitudResponse,
    summary="Actualizar estado de una asignación del técnico",
)
async def actualizar_estado_mi_asignacion_tecnico_route(
    solicitud_id: int,
    payload: SolicitudActualizarAsignacionTecnicoPayload,
    db: Session = Depends(get_db),
    current_user: Usuario = Depends(get_current_user),
):
    return await actualizar_estado_mi_asignacion_tecnico(
        db=db,
        solicitud_id=solicitud_id,
        usuario_actual=current_user,
        estado=payload.estado,
        observacion=payload.observacion,
        tiempo_estimado_min=payload.tiempo_estimado_min,
    )