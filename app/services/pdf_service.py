from io import BytesIO
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas


# =========================
# COLORES DEL PDF
# =========================
PRIMARY = colors.HexColor("#1E1E2F")      # oscuro elegante
SECONDARY = colors.HexColor("#2D3142")    # gris oscuro
ACCENT = colors.HexColor("#00C853")       # verde éxito
LIGHT_BG = colors.HexColor("#F5F6FA")     # fondo suave
CARD_BG = colors.HexColor("#FAFAFC")      # tarjetas
BORDER = colors.HexColor("#D9DCE3")       # borde
TEXT_DARK = colors.HexColor("#111827")    # texto principal
TEXT_MUTED = colors.HexColor("#6B7280")   # texto secundario
TABLE_HEADER = colors.HexColor("#E9ECF3") # cabecera tabla
ROW_ALT = colors.HexColor("#F8FAFC")      # fila alterna


# =========================
# HELPERS
# =========================
def _money(value) -> str:
    try:
        return f"Bs {float(value):.2f}"
    except Exception:
        return "Bs 0.00"


def _safe_text(value, fallback="-") -> str:
    if value is None:
        return fallback
    value = str(value).strip()
    return value if value else fallback


def _draw_wrapped_text(
    p,
    text,
    x,
    y,
    max_width,
    line_height=14,
    font_name="Helvetica",
    font_size=10,
    color=TEXT_DARK,
):
    if not text:
        return y

    p.setFillColor(color)
    p.setFont(font_name, font_size)
    lines = simpleSplit(str(text), font_name, font_size, max_width)

    for line in lines:
        p.drawString(x, y, line)
        y -= line_height

    return y


def _draw_label_value(
    p,
    x_label,
    x_value,
    y,
    label,
    value,
    label_font="Helvetica-Bold",
    value_font="Helvetica",
    label_size=9,
    value_size=10,
):
    p.setFillColor(TEXT_MUTED)
    p.setFont(label_font, label_size)
    p.drawString(x_label, y, f"{label}")

    p.setFillColor(TEXT_DARK)
    p.setFont(value_font, value_size)
    p.drawString(x_value, y, _safe_text(value))


def _check_page_break(p, y, height, min_y=90):
    if y < min_y:
        p.showPage()
        return height - 40
    return y


def _draw_page_header(p, width, height, solicitud_id=None):
    # Fondo header
    p.setFillColor(PRIMARY)
    p.rect(0, height - 95, width, 95, fill=1, stroke=0)

    # Título sistema
    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 21)
    p.drawString(35, height - 42, "VialAssist")

    # Subtítulo
    p.setFont("Helvetica", 10)
    p.drawString(35, height - 60, "Comprobante técnico de pago y servicio")

    # Fecha
    p.setFont("Helvetica", 9)
    p.drawRightString(width - 35, height - 42, datetime.utcnow().strftime("%d/%m/%Y %H:%M"))

    # Identificador solicitud
    if solicitud_id is not None:
        p.setFont("Helvetica-Bold", 10)
        p.setFillColor(colors.white)
        p.drawRightString(width - 35, height - 62, f"Solicitud #{solicitud_id}")

    return height - 115


def _draw_card(p, x, y_top, w, h, radius=10, fill_color=CARD_BG, stroke_color=BORDER):
    p.setFillColor(fill_color)
    p.setStrokeColor(stroke_color)
    p.roundRect(x, y_top - h, w, h, radius, fill=1, stroke=1)


def _draw_section_title(p, title, x, y):
    p.setFillColor(SECONDARY)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(x, y, title)

    p.setStrokeColor(BORDER)
    p.setLineWidth(1)
    p.line(x, y - 6, 555, y - 6)
    return y - 20


def _draw_footer(p, width, solicitud_id=None):
    p.setStrokeColor(BORDER)
    p.line(35, 42, width - 35, 42)

    p.setFillColor(TEXT_MUTED)
    p.setFont("Helvetica", 8)
    p.drawString(
        35,
        28,
        "Este documento resume el servicio realizado, materiales utilizados y el pago registrado."
    )
    p.drawRightString(
        width - 35,
        28,
        f"VialAssist | Solicitud #{solicitud_id if solicitud_id is not None else '-'}"
    )


# =========================
# PDF PRINCIPAL
# =========================
def generar_pdf_comprobante_pago(
    solicitud,
    cobro,
    servicio=None,
    materiales=None,
    usuario=None,
) -> BytesIO:
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    servicio = servicio or getattr(solicitud, "servicio_realizado", None)
    materiales = (
        materiales
        if materiales is not None
        else getattr(servicio, "materiales", []) if servicio else []
    )

    # =========================
    # HEADER
    # =========================
    y = _draw_page_header(
        p,
        width,
        height,
        solicitud_id=getattr(solicitud, "id", None),
    )

    # =========================
    # CARD RESUMEN SUPERIOR
    # =========================
    card_h = 118
    _draw_card(p, 30, y, width - 60, card_h)

    _draw_label_value(p, 45, 150, y - 20, "Solicitud", f"#{getattr(solicitud, 'id', '-')}")
    _draw_label_value(p, 310, 405, y - 20, "Cobro", f"#{getattr(cobro, 'id', '-')}")

    _draw_label_value(p, 45, 150, y - 42, "Estado de pago", getattr(cobro, "estado_pago", None))
    _draw_label_value(p, 310, 405, y - 42, "Moneda", getattr(cobro, "moneda", "BOB"))

    _draw_label_value(p, 45, 150, y - 64, "Método", getattr(cobro, "metodo_pago", None))
    _draw_label_value(
        p,
        310,
        405,
        y - 64,
        "Referencia",
        getattr(cobro, "referencia_pago", None) or "Sin referencia",
    )

    fecha_pago = getattr(cobro, "fecha_pago", None)
    fecha_pago_txt = fecha_pago.strftime("%d/%m/%Y %H:%M") if fecha_pago else "No registrada"
    _draw_label_value(p, 45, 150, y - 86, "Fecha de pago", fecha_pago_txt)

    nombre_usuario = "-"
    if usuario:
        nombre_usuario = (
            getattr(usuario, "nombre", None)
            or getattr(usuario, "nombres", None)
            or getattr(usuario, "email", None)
            or "Usuario no identificado"
        )
    _draw_label_value(p, 310, 405, y - 86, "Registrado por", nombre_usuario)

    y -= (card_h + 24)

    # =========================
    # DATOS DE LA SOLICITUD
    # =========================
    y = _draw_section_title(p, "1. Datos de la solicitud", 35, y)

    _draw_card(p, 35, y + 6, width - 70, 110, radius=8, fill_color=LIGHT_BG)

    _draw_label_value(p, 50, 175, y - 15, "Título", getattr(solicitud, "titulo", None) or "Sin título")
    _draw_label_value(
        p,
        50,
        175,
        y - 35,
        "Problema reportado",
        getattr(solicitud, "tipo_problema_reportado", None) or "No especificado",
    )
    _draw_label_value(
        p,
        50,
        175,
        y - 55,
        "Urgencia",
        getattr(solicitud, "nivel_urgencia_reportado", None) or "No especificada",
    )
    _draw_label_value(
        p,
        50,
        175,
        y - 75,
        "Dirección referencia",
        getattr(solicitud, "direccion_referencia", None) or "No registrada",
    )

    y -= 126

    descripcion = getattr(solicitud, "descripcion", None) or "Sin descripción."
    p.setFillColor(SECONDARY)
    p.setFont("Helvetica-Bold", 10)
    p.drawString(40, y, "Descripción del incidente")
    y -= 15
    y = _draw_wrapped_text(
        p,
        descripcion,
        40,
        y,
        500,
        line_height=14,
        font_name="Helvetica",
        font_size=10,
        color=TEXT_DARK,
    )
    y -= 14

    y = _check_page_break(p, y, height)

    # =========================
    # SERVICIO REALIZADO
    # =========================
    if servicio:
        y = _draw_section_title(p, "2. Servicio realizado", 35, y)

        p.setFillColor(TEXT_DARK)
        p.setFont("Helvetica-Bold", 10)
        p.drawString(40, y, "Trabajo realizado")
        y -= 14
        y = _draw_wrapped_text(
            p,
            getattr(servicio, "descripcion_trabajo", None) or "-",
            40,
            y,
            500,
            line_height=14,
            font_name="Helvetica",
            font_size=10,
        )
        y -= 8

        diagnostico = getattr(servicio, "diagnostico", None)
        if diagnostico:
            p.setFillColor(SECONDARY)
            p.setFont("Helvetica-Bold", 10)
            p.drawString(40, y, "Diagnóstico")
            y -= 14
            y = _draw_wrapped_text(p, diagnostico, 40, y, 500)
            y -= 8

        recomendaciones = getattr(servicio, "recomendaciones", None)
        if recomendaciones:
            p.setFillColor(SECONDARY)
            p.setFont("Helvetica-Bold", 10)
            p.drawString(40, y, "Recomendaciones")
            y -= 14
            y = _draw_wrapped_text(p, recomendaciones, 40, y, 500)
            y -= 8

        observaciones = getattr(servicio, "observaciones", None)
        if observaciones:
            p.setFillColor(SECONDARY)
            p.setFont("Helvetica-Bold", 10)
            p.drawString(40, y, "Observaciones")
            y -= 14
            y = _draw_wrapped_text(p, observaciones, 40, y, 500)
            y -= 8

        y = _check_page_break(p, y, height)

    # =========================
    # MATERIALES
    # =========================
    total_materiales_calc = 0.0

    if materiales:
        y = _draw_section_title(p, "3. Materiales utilizados", 35, y)

        # Header de tabla
        p.setFillColor(TABLE_HEADER)
        p.roundRect(35, y - 18, 525, 20, 4, fill=1, stroke=0)

        p.setFillColor(SECONDARY)
        p.setFont("Helvetica-Bold", 9)
        p.drawString(42, y - 5, "Material")
        p.drawString(255, y - 5, "Cantidad")
        p.drawString(332, y - 5, "P. Unit.")
        p.drawString(450, y - 5, "Subtotal")
        y -= 28

        for index, mat in enumerate(materiales):
            y = _check_page_break(p, y, height)

            nombre = getattr(mat, "nombre_material", "") or "-"
            cantidad = getattr(mat, "cantidad", 0) or 0
            precio = getattr(mat, "precio_unitario", 0) or 0
            subtotal = getattr(mat, "subtotal", None)

            if subtotal is None:
                subtotal = float(cantidad) * float(precio)

            total_materiales_calc += float(subtotal)

            if index % 2 == 0:
                p.setFillColor(ROW_ALT)
                p.rect(35, y - 11, 525, 16, fill=1, stroke=0)

            p.setFillColor(TEXT_DARK)
            p.setFont("Helvetica", 9)
            p.drawString(42, y, str(nombre)[:36])
            p.drawString(265, y, str(cantidad))
            p.drawString(332, y, _money(precio))
            p.drawString(450, y, _money(subtotal))
            y -= 17

        y -= 12

    y = _check_page_break(p, y, height)

    # =========================
    # RESUMEN ECONÓMICO
    # =========================
    y = _draw_section_title(p, "4. Resumen económico", 35, y)

    mano_obra = getattr(servicio, "costo_mano_obra", 0) if servicio else 0
    subtotal = getattr(cobro, "subtotal", 0)
    descuento = getattr(cobro, "descuento", 0)
    recargo = getattr(cobro, "recargo", 0)
    total = getattr(cobro, "total", 0)

    _draw_card(p, 295, y + 8, 265, 122, radius=8, fill_color=LIGHT_BG)

    total_materiales_final = (
        total_materiales_calc
        or (getattr(servicio, "total_materiales", 0) if servicio else 0)
    )

    _draw_label_value(p, 310, 445, y - 10, "Mano de obra", _money(mano_obra))
    _draw_label_value(p, 310, 445, y - 30, "Materiales", _money(total_materiales_final))
    _draw_label_value(p, 310, 445, y - 50, "Subtotal", _money(subtotal))
    _draw_label_value(p, 310, 445, y - 70, "Descuento", _money(descuento))
    _draw_label_value(p, 310, 445, y - 90, "Recargo", _money(recargo))

    # Caja total destacada
    total_box_y = y - 130
    p.setFillColor(ACCENT)
    p.roundRect(295, total_box_y, 265, 32, 8, fill=1, stroke=0)

    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 13)
    p.drawString(310, total_box_y + 11, "TOTAL")

    p.setFont("Helvetica-Bold", 14)
    p.drawRightString(545, total_box_y + 11, _money(total))

    # =========================
    # FOOTER
    # =========================
    _draw_footer(p, width, solicitud_id=getattr(solicitud, "id", None))

    p.save()
    buffer.seek(0)
    return buffer