"""Renderizador del vídeo vertical 9:16 (45,0 s, 1080×1920, 30 fps) para Reox Lab.

Utiliza Matplotlib (backend Agg) con LineCollection para trazado ágil de las
cuerdas string art, Pillow + Pygments para rasterizar todo el archivo fuente
triangulo.py y recortar el logotipo v2, y FFmpeg para codificar H.264/AAC en
tubería directa sin archivos intermedios de fotogramas.

Fases del vídeo (45,0 s totales):
    0,0–12,0 s: panel de código completo (triangulo.py) desplazándose al 100 %.
   12,0–14,0 s: triángulo grande equilátero, puntos medios, 4 triángulos de
                lado L/2, centroide G y división «Y» central con sus medidas.
   14,0–38,0 s: dibujo en orden de los 6 abanicos string art (4,0 s cada uno),
                mostrando puntos de división n = 20, regla t/n → (t+1)/n y el
                hueco negro interior resultante en cada sección.
   38,0–42,0 s: mandala completo con todos los números medidos en pantalla.
   42,0–45,0 s: resumen medido y tarjeta de suscripción exclusiva (@reoxlab).
"""

from __future__ import annotations

from functools import lru_cache
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from typing import Dict, List, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
import matplotlib.patheffects as pe
from matplotlib.patches import Arc, FancyBboxPatch, Polygon
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token

from audio import generar_musica_cc0
from triangulo import (
    COLOR_CONTORNO_PRINCIPAL,
    COLOR_FONDO,
    COLOR_Y_CENTRAL,
    DURACION_ABANICOS_S,
    DURACION_CODIGO_S,
    DURACION_COMPLETO_S,
    DURACION_DIVISION_S,
    DURACION_VIDEO_S,
    FPS_VIDEO,
    N_DIVISIONES,
    SeccionMandala,
    medir_mandala,
)


BASE = Path(__file__).resolve().parent
RUTA_LOGO = BASE / "assets/logo-v2.png"
RUTA_VIDEO = BASE / "video/triangulo-mandala-9x16-v100.mp4"
RUTA_CODIGO = BASE / "triangulo.py"
FUENTE_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

ANCHO = 1080
ALTO = 1920
FPS = FPS_VIDEO
TOTAL_FOTOGRAMAS = int(round(DURACION_VIDEO_S * FPS))

# Paleta institucional Reox Lab y fondo negro puro del mandala.
FONDO_GENERAL = "#050609"
FONDO_MANDALA = COLOR_FONDO
FONDO_PANEL = "#0B1120"
BORDE_ORO = "#CCA757"
ORO_BRILLANTE = "#FFD166"
BORDE_PANEL = "#2A3650"
CREMA_TITULO = "#F5ECD7"
GRIS_TEXTO = "#CBD5E1"
BLANCO_PURO = "#FFFFFF"
CIAN_ACENTO = "#00C8E8"


def formatear_numero(valor: float, decimales: int = 3) -> str:
    """Formatea un número real en estilo español (coma decimal y espacio en miles).

    Parámetros:
        valor: Valor numérico a formatear.
        decimales: Cantidad de cifras decimales tras la coma.

    Devuelve:
        Cadena formateada con coma decimal.
    """
    txt = f"{valor:,.{decimales}f}"
    return txt.replace(",", " ").replace(".", ",")


@lru_cache(maxsize=1)
def cargar_logo(tamano: int = 148) -> np.ndarray:
    """Carga assets/logo-v2.png y aplica una máscara suave de esquinas redondeadas.

    Parámetros:
        tamano: Dimensión cuadrada en píxeles de salida.

    Devuelve:
        Arreglo RGBA uint8 listo para insertar en Matplotlib.
    """
    img = (
        Image.open(RUTA_LOGO)
        .convert("RGBA")
        .resize((tamano, tamano), Image.Resampling.LANCZOS)
    )
    mascara = Image.new("L", img.size, 0)
    dib = ImageDraw.Draw(mascara)
    radio = max(12, int(round(tamano * 0.16)))
    dib.rounded_rectangle((0, 0, tamano - 1, tamano - 1), radius=radio, fill=255)
    img.putalpha(mascara)
    return np.asarray(img)


def _color_token(tipo: object) -> str:
    """Asigna colores de alto contraste para resaltado sintáctico de Python."""
    if tipo in Token.Comment:
        return "#6E7F9B"
    if tipo in Token.Keyword:
        return "#F472B6"
    if tipo in Token.Name.Function or tipo in Token.Name.Class:
        return "#FFD166"
    if tipo in Token.Name.Builtin:
        return "#74D4FF"
    if tipo in Token.Literal.String:
        return "#A7F3D0"
    if tipo in Token.Literal.Number:
        return "#FDBA74"
    if tipo in Token.Operator:
        return "#93C5FD"
    return "#E2E8F0"


@lru_cache(maxsize=1)
def prerenderizar_codigo() -> Tuple[np.ndarray, int]:
    """Rasteriza todo triangulo.py con resaltado de sintaxis y números de línea.

    Devuelve:
        Tupla (imagen_rgb_uint8, total_de_lineas) para desplazamiento continuo.
    """
    codigo = RUTA_CODIGO.read_text(encoding="utf-8")
    lineas = codigo.splitlines()
    n_lineas = len(lineas)

    fuente = ImageFont.truetype(FUENTE_MONO, 15)
    fuente_num = ImageFont.truetype(FUENTE_MONO, 14)
    alto_linea = 23
    margen_sup = 24
    margen_inf = 32
    ancho_img = 976
    alto_img = margen_sup + n_lineas * alto_linea + margen_inf

    img = Image.new("RGB", (ancho_img, alto_img), (11, 17, 32))
    dib = ImageDraw.Draw(img)
    lexer = PythonLexer()

    for idx, linea in enumerate(lineas):
        y = margen_sup + idx * alto_linea
        if idx % 2 == 0:
            dib.rectangle((0, y - 2, ancho_img, y + alto_linea - 3), fill=(14, 22, 41))
        dib.text((14, y + 2), f"{idx + 1:3d}", font=fuente_num, fill="#4B5B78")

        x = 68
        for ttype, texto in lex(linea, lexer):
            limpio = texto.replace("\n", "")
            if not limpio:
                continue
            dib.text((x, y), limpio, font=fuente, fill=_color_token(ttype))
            bbox = dib.textbbox((x, y), limpio, font=fuente)
            x = bbox[2]
            if x > ancho_img - 16:
                break

    return np.asarray(img, dtype=np.uint8), n_lineas


def _dibujar_cabecera_y_pie(ax_ui: object, logo_arr: np.ndarray) -> None:
    """Dibuja la cabecera fija con logo v2 y el pie «Simulado con Python»."""
    pastilla = FancyBboxPatch(
        (0.036, 0.878),
        0.928,
        0.095,
        boxstyle="round,pad=0.0,rounding_size=0.022",
        facecolor="#0A101E",
        edgecolor=BORDE_ORO,
        linewidth=2.4,
        zorder=20,
    )
    ax_ui.add_patch(pastilla)

    oi = OffsetImage(logo_arr, zoom=0.78)
    ab = AnnotationBbox(
        oi,
        (0.104, 0.926),
        frameon=False,
        xycoords=ax_ui.transAxes,
        zorder=25,
    )
    ax_ui.add_artist(ab)

    ax_ui.text(
        0.562,
        0.944,
        "Triángulo Mandala · String Art",
        color=CREMA_TITULO,
        fontsize=22.5,
        fontfamily="serif",
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )
    ax_ui.text(
        0.562,
        0.903,
        "6 secciones · 6 abanicos · n = 20",
        color="#DFC482",
        fontsize=20.0,
        fontfamily="serif",
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )

    ax_ui.text(
        0.50,
        0.026,
        "Simulado con Python",
        color=GRIS_TEXTO,
        fontsize=20,
        fontweight="bold",
        va="center",
        ha="center",
        zorder=25,
    )


def _dibujar_fase_codigo(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    t_video: float,
    img_codigo: np.ndarray,
    total_lineas: int,
) -> None:
    """Renderiza el panel con desplazamiento por todo triangulo.py (0–12 s)."""
    tarjeta = FancyBboxPatch(
        (0.036, 0.058),
        0.928,
        0.802,
        boxstyle="round,pad=0.0,rounding_size=0.020",
        facecolor=FONDO_PANEL,
        edgecolor=BORDE_PANEL,
        linewidth=2.0,
        zorder=2,
    )
    ax_bg.add_patch(tarjeta)

    cab = FancyBboxPatch(
        (0.036, 0.810),
        0.928,
        0.050,
        boxstyle="round,pad=0.0,rounding_size=0.015",
        facecolor="#131D36",
        edgecolor=BORDE_PANEL,
        linewidth=1.5,
        zorder=7,
    )
    ax_ui.add_patch(cab)

    progreso = float(np.clip((t_video - 0.35) / 11.25, 0.0, 1.0))
    ax_ui.text(
        0.062,
        0.835,
        f"triangulo.py · Código Python real ({total_lineas} líneas)",
        color=ORO_BRILLANTE,
        fontsize=15.5,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.940,
        0.835,
        f"{int(round(progreso * 100)):3d} %",
        color=GRIS_TEXTO,
        fontsize=14,
        fontweight="bold",
        va="center",
        ha="right",
        zorder=10,
    )

    ax_cod = fig.add_axes([0.048, 0.070, 0.904, 0.732], zorder=5)
    ax_cod.set_facecolor(FONDO_PANEL)
    ax_cod.axis("off")

    alto_img, ancho_img, _ = img_codigo.shape
    alto_ventana = int(round(0.732 * ALTO * 0.94))
    y_max_scroll = max(0, alto_img - alto_ventana)
    y0 = int(round(progreso * y_max_scroll))
    recorte = img_codigo[y0 : y0 + alto_ventana, :ancho_img]
    ax_cod.imshow(recorte, aspect="auto", interpolation="bilinear")


def _crear_eje_mandala(fig: Figure, ax_bg: object, y_min_eje: float = -0.34, y_max_eje: float = 1.00) -> object:
    """Crea el marco negro puro 9:16 y el eje cartesiano isótropo del mandala."""
    marco = FancyBboxPatch(
        (0.036, 0.058),
        0.928,
        0.802,
        boxstyle="round,pad=0.0,rounding_size=0.018",
        facecolor=FONDO_MANDALA,
        edgecolor="#242B38",
        linewidth=1.8,
        zorder=2,
    )
    ax_bg.add_patch(marco)

    ax = fig.add_axes([0.042, 0.066, 0.916, 0.786], zorder=5)
    ax.set_facecolor(FONDO_MANDALA)
    ax.set_xlim(-0.07, 1.07)
    ax.set_ylim(y_min_eje, y_max_eje)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    return ax


def _dibujar_estructura_base(
    ax: object,
    resumen: Dict[str, object],
    mostrar_medios: bool = True,
    mostrar_y: bool = True,
    grosor_principal: float = 2.4,
    grosor_y: float = 1.8,
) -> None:
    """Dibuja el triángulo grande blanco, las divisiones medias y la «Y» gris claro."""
    v = resumen["vertices"]  # type: ignore[assignment]
    pm = resumen["puntos_medios"]  # type: ignore[assignment]
    g = resumen["centroide_central"]  # type: ignore[assignment]

    a, b, c = v["A"], v["B"], v["C"]
    ax.plot(
        [a[0], b[0], c[0], a[0]],
        [a[1], b[1], c[1], a[1]],
        color=COLOR_CONTORNO_PRINCIPAL,
        linewidth=grosor_principal,
        solid_joinstyle="round",
        zorder=15,
    )

    if mostrar_medios:
        m_ab, m_ac, m_bc = pm["M_AB"], pm["M_AC"], pm["M_BC"]
        ax.plot(
            [m_ab[0], m_ac[0], m_bc[0], m_ab[0]],
            [m_ab[1], m_ac[1], m_bc[1], m_ab[1]],
            color=COLOR_CONTORNO_PRINCIPAL,
            linewidth=grosor_principal * 0.88,
            solid_joinstyle="round",
            zorder=15,
        )

    if mostrar_y:
        m_ab, m_ac, m_bc = pm["M_AB"], pm["M_AC"], pm["M_BC"]
        for pt in (m_ab, m_ac, m_bc):
            ax.plot(
                [g[0], pt[0]],
                [g[1], pt[1]],
                color=COLOR_Y_CENTRAL,
                linewidth=grosor_y,
                zorder=14,
            )


def _dibujar_cuerdas_seccion(
    ax: object,
    seccion: SeccionMandala,
    num_cuerdas: int,
    grosor: float = 1.9,
    alpha: float = 0.94,
    zorder: int = 8,
) -> None:
    """Traza hasta `num_cuerdas` de una sección usando LineCollection con su degradado."""
    k = max(0, min(num_cuerdas, len(seccion.cuerdas)))
    if k == 0:
        return
    sub = seccion.cuerdas[:k]
    segmentos = [[c.p1, c.p2] for c in sub]
    colores = [(*c.color_rgb, alpha) for c in sub]
    lc = LineCollection(segmentos, colors=colores, linewidths=grosor, capstyle="round", zorder=zorder)
    ax.add_collection(lc)


def _dibujar_tarjeta_inferior(
    ax_ui: object,
    titulo: str,
    linea1: str,
    linea2: str,
    color_acento: str = ORO_BRILLANTE,
) -> None:
    """Dibuja una tarjeta informativa compacta en la parte inferior del lienzo negro."""
    caja = FancyBboxPatch(
        (0.062, 0.082),
        0.876,
        0.132,
        boxstyle="round,pad=0.0,rounding_size=0.016",
        facecolor="#0B1120",
        edgecolor=color_acento,
        linewidth=1.8,
        zorder=18,
    )
    ax_ui.add_patch(caja)
    ax_ui.text(
        0.50,
        0.186,
        titulo,
        color=color_acento,
        fontsize=17.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=20,
    )
    ax_ui.text(
        0.50,
        0.145,
        linea1,
        color=BLANCO_PURO,
        fontsize=15.0,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=20,
    )
    ax_ui.text(
        0.50,
        0.106,
        linea2,
        color=GRIS_TEXTO,
        fontsize=13.5,
        ha="center",
        va="center",
        zorder=20,
    )


def _dibujar_fase_division(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    t_local: float,
    resumen: Dict[str, object],
) -> None:
    """Dibuja la fase 12–14 s: triángulo grande, puntos medios, 4 triángulos L/2 y «Y»."""
    ax = _crear_eje_mandala(fig, ax_bg, y_min_eje=-0.34, y_max_eje=1.00)
    v = resumen["vertices"]  # type: ignore[assignment]
    pm = resumen["puntos_medios"]  # type: ignore[assignment]
    g = resumen["centroide_central"]  # type: ignore[assignment]
    a, b, c = v["A"], v["B"], v["C"]
    m_ab, m_ac, m_bc = pm["M_AB"], pm["M_AC"], pm["M_BC"]

    mostrar_medios = t_local >= 0.65
    mostrar_y = t_local >= 1.35
    _dibujar_estructura_base(ax, resumen, mostrar_medios=mostrar_medios, mostrar_y=mostrar_y)

    # Altura L·√3/2 y ángulos de 60° en el triángulo grande.
    ax.plot([a[0], m_bc[0]], [a[1], m_bc[1]], color="#475569", linestyle="--", linewidth=1.3, zorder=6)
    ax.text(
        a[0] + 0.025,
        0.60,
        "h = L·√3/2\n≈ 0,866",
        color="#94A3B8",
        fontsize=12.5,
        fontweight="bold",
        ha="left",
        va="center",
        zorder=16,
    )

    # Arcos de 60° en los vértices B y C.
    ax.add_patch(Arc(b, 0.16, 0.16, angle=0.0, theta1=0.0, theta2=60.0, color=ORO_BRILLANTE, lw=2.0, zorder=16))
    ax.text(0.115, 0.045, "60°", color=ORO_BRILLANTE, fontsize=13.5, fontweight="bold", zorder=16)
    ax.add_patch(Arc(c, 0.16, 0.16, angle=0.0, theta1=120.0, theta2=180.0, color=ORO_BRILLANTE, lw=2.0, zorder=16))
    ax.text(0.885, 0.045, "60°", color=ORO_BRILLANTE, fontsize=13.5, fontweight="bold", ha="right", zorder=16)

    # Vértices principales con coordenadas unitarias.
    for pt, etq, dy, va in (
        (a, "A (0,5; 0,866)", 0.032, "bottom"),
        (b, "B (0; 0)", -0.030, "top"),
        (c, "C (1; 0)", -0.030, "top"),
    ):
        ax.scatter([pt[0]], [pt[1]], s=65, color=BLANCO_PURO, zorder=18)
        ax.text(pt[0], pt[1] + dy, etq, color=BLANCO_PURO, fontsize=12.5, fontweight="bold", ha="center", va=va, zorder=18)

    if not mostrar_medios:
        ax.text(0.50, -0.05, "L = 1", color=CIAN_ACENTO, fontsize=14.5, fontweight="bold", ha="center", va="top", zorder=16)
        _dibujar_tarjeta_inferior(
            ax_ui,
            "1. Triángulo equilátero base (lado L = 1)",
            "Ángulos exactos: 60° · 60° · 60°   |   Altura h = L·√3/2 ≈ 0,866",
            "Coordenadas unitarias: A = (0,5; 0,866), B = (0; 0), C = (1; 0)",
            CIAN_ACENTO,
        )
    elif not mostrar_y:
        for pt, etq, dx, ha in (
            (m_ab, "M_AB", -0.025, "right"),
            (m_ac, "M_AC", 0.025, "left"),
            (m_bc, "M_BC (0,5; 0)", 0.0, "center"),
        ):
            ax.scatter([pt[0]], [pt[1]], s=70, color=ORO_BRILLANTE, zorder=19)
            dy = -0.035 if pt == m_bc else 0.0
            va = "top" if pt == m_bc else "center"
            ax.text(pt[0] + dx, pt[1] + dy, etq, color=ORO_BRILLANTE, fontsize=12.5, fontweight="bold", ha=ha, va=va, zorder=19)
        ax.text(0.140, 0.25, "L/2", color=CIAN_ACENTO, fontsize=14, fontweight="bold", ha="right", zorder=16)
        ax.text(0.860, 0.25, "L/2", color=CIAN_ACENTO, fontsize=14, fontweight="bold", ha="left", zorder=16)
        _dibujar_tarjeta_inferior(
            ax_ui,
            "2. Puntos medios → 4 triángulos de lado L/2",
            "3 verticales en los vértices + 1 invertido central (todos 60°)",
            "M_AB = (0,25; 0,433) · M_AC = (0,75; 0,433) · M_BC = (0,5; 0)",
            ORO_BRILLANTE,
        )
    else:
        for pt in (m_ab, m_ac, m_bc):
            ax.scatter([pt[0]], [pt[1]], s=60, color=ORO_BRILLANTE, zorder=19)
        ax.scatter([g[0]], [g[1]], s=90, color="#EC4899", edgecolors=BLANCO_PURO, linewidths=1.2, zorder=20)
        ax.text(
            g[0],
            g[1] + 0.044,
            "G (0,5; 0,289)",
            color="#F9A8D4",
            fontsize=12.0,
            fontweight="bold",
            ha="center",
            va="bottom",
            zorder=20,
            path_effects=[pe.withStroke(linewidth=3.0, foreground=FONDO_MANDALA)],
        )
        _dibujar_tarjeta_inferior(
            ax_ui,
            "3. División «Y» del triángulo central invertido",
            "Centroide G = (M_AB + M_BC + M_AC)/3 → 6 secciones totales",
            "3 secciones exteriores (L/2, 60°) + 3 secciones centrales (30°-30°-120°)",
            "#EC4899",
        )


def _dibujar_puntos_division(ax: object, seccion: SeccionMandala, n: int) -> None:
    """Dibuja los n = 20 puntos de división en los tres lados de la sección activa."""
    p, q, r = seccion.vertices
    pv = np.asarray(p, dtype=np.float64)
    qv = np.asarray(q, dtype=np.float64)
    rv = np.asarray(r, dtype=np.float64)
    xs: List[float] = []
    ys: List[float] = []
    for u_pt, v_pt in ((pv, qv), (qv, rv), (rv, pv)):
        for k in range(1, n):
            pt = u_pt + (k / float(n)) * (v_pt - u_pt)
            xs.append(float(pt[0]))
            ys.append(float(pt[1]))
    ax.scatter(xs, ys, s=16, color=BLANCO_PURO, alpha=0.80, zorder=17)


def _dibujar_fase_abanicos(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    t_local: float,
    resumen: Dict[str, object],
) -> None:
    """Dibuja en orden los 6 abanicos (14–38 s, 4,0 s cada uno) con regla t → t+1."""
    ax = _crear_eje_mandala(fig, ax_bg, y_min_eje=-0.34, y_max_eje=1.00)
    secciones: List[SeccionMandala] = resumen["secciones"]  # type: ignore[assignment]

    idx_activo = min(5, int(t_local // 4.0))
    t_slot = t_local - idx_activo * 4.0

    # Dibuja las secciones anteriores completas.
    for i in range(idx_activo):
        _dibujar_cuerdas_seccion(ax, secciones[i], len(secciones[i].cuerdas), grosor=1.9, alpha=0.92, zorder=8)

    sec_act = secciones[idx_activo]
    total_cuerdas = len(sec_act.cuerdas)
    # Durante 3,2 s se dibujan las 57 cuerdas; en los últimos 0,8 s se resalta el hueco.
    progreso_cuerdas = float(np.clip(t_slot / 3.20, 0.0, 1.0))
    n_mostrar = int(math.ceil(progreso_cuerdas * total_cuerdas))
    if t_slot >= 3.20:
        n_mostrar = total_cuerdas

    _dibujar_puntos_division(ax, sec_act, N_DIVISIONES)
    _dibujar_cuerdas_seccion(ax, sec_act, n_mostrar, grosor=2.1, alpha=0.96, zorder=10)
    _dibujar_estructura_base(ax, resumen, mostrar_medios=True, mostrar_y=True)

    # Resaltar la cuerda activa y la regla t/n → (t+1)/n mientras se traza.
    color_acento = sec_act.paleta[0]
    if 0 < n_mostrar < total_cuerdas:
        c_act = sec_act.cuerdas[n_mostrar - 1]
        ax.plot([c_act.p1[0], c_act.p2[0]], [c_act.p1[1], c_act.p2[1]], color=BLANCO_PURO, linewidth=3.0, zorder=20)
        ax.scatter([c_act.p1[0], c_act.p2[0]], [c_act.p1[1], c_act.p2[1]], s=65, color=ORO_BRILLANTE, edgecolors=BLANCO_PURO, linewidths=1.0, zorder=21)
        nombres_brazos = ("PQ → QR", "QR → RP", "RP → PQ")
        _dibujar_tarjeta_inferior(
            ax_ui,
            f"{sec_act.nombre} · n = {N_DIVISIONES}",
            f"Regla: t/20 en lado 1 → (t+1)/20 en lado 2 ({nombres_brazos[c_act.brazo]})",
            f"t = {c_act.t} → {c_act.t + 1}   |   Cuerda {n_mostrar} de {total_cuerdas}   |   Degradado {sec_act.paleta[0]} → {sec_act.paleta[-1]}",
            color_acento,
        )
    else:
        hueco = sec_act.hueco
        poly_pts = np.asarray(hueco["vertices_poligono"], dtype=np.float64)  # type: ignore[arg-type]
        ax.add_patch(Polygon(poly_pts, closed=True, facecolor="#000000", edgecolor=ORO_BRILLANTE, linewidth=1.8, linestyle="--", zorder=19))
        lados_h = hueco["lados_esquinas"]  # type: ignore[assignment]
        angs_h = hueco["angulos_esquinas_deg"]  # type: ignore[assignment]
        if hueco["es_equilatero"]:
            desc_h = (
                f"Hueco negro equilátero: 3 lados = {formatear_numero(lados_h[0], 3)}·L "
                f"= L(n−2)/(6n) · 60°-60°-60°"
            )
        else:
            desc_h = (
                f"Hueco negro (escala 3/10): lados {formatear_numero(lados_h[0], 3)}; "
                f"{formatear_numero(lados_h[1], 3)}; {formatear_numero(lados_h[2], 3)} · "
                f"{round(angs_h[0])}°-{round(angs_h[1])}°-{round(angs_h[2])}°"
            )
        _dibujar_tarjeta_inferior(
            ax_ui,
            f"{sec_act.nombre} completado ({total_cuerdas} cuerdas)",
            desc_h,
            "El hueco central queda sin cruzar por ninguna cuerda",
            ORO_BRILLANTE,
        )


def _dibujar_mandala_completo(ax: object, resumen: Dict[str, object], grosor_cuerda: float = 1.9) -> None:
    """Dibuja las 6 secciones completas del mandala con sus 6 huecos negros y contornos."""
    secciones: List[SeccionMandala] = resumen["secciones"]  # type: ignore[assignment]
    for sec in secciones:
        _dibujar_cuerdas_seccion(ax, sec, len(sec.cuerdas), grosor=grosor_cuerda, alpha=0.95, zorder=8)
    _dibujar_estructura_base(ax, resumen, mostrar_medios=True, mostrar_y=True)


def _dibujar_fase_completo(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    resumen: Dict[str, object],
) -> None:
    """Dibuja la fase 38–42 s: mandala completo arriba y números medidos abajo."""
    marco = FancyBboxPatch(
        (0.036, 0.058),
        0.928,
        0.802,
        boxstyle="round,pad=0.0,rounding_size=0.018",
        facecolor=FONDO_MANDALA,
        edgecolor=BORDE_PANEL,
        linewidth=1.8,
        zorder=2,
    )
    ax_bg.add_patch(marco)

    ax = fig.add_axes([0.06, 0.425, 0.88, 0.415], zorder=5)
    ax.set_facecolor(FONDO_MANDALA)
    ax.set_xlim(-0.04, 1.04)
    ax.set_ylim(-0.03, 0.90)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")
    _dibujar_mandala_completo(ax, resumen, grosor_cuerda=1.65)

    # Panel de métricas verificadas en la mitad inferior (0,07 – 0,415).
    ax_ui.text(
        0.50,
        0.402,
        "Mandala completo · Números medidos en Python",
        color=ORO_BRILLANTE,
        fontsize=19.5,
        fontfamily="serif",
        fontweight="bold",
        ha="center",
        va="center",
        zorder=15,
    )

    pm = resumen["puntos_medios"]  # type: ignore[assignment]
    g = resumen["centroide_central"]  # type: ignore[assignment]
    lado_h = float(resumen["lado_hueco_equilatero_teorico"])  # type: ignore[arg-type]

    filas = (
        (
            "GEOMETRÍA BASE",
            "4 triángulos de lado L/2 = 0,5 · ángulos 60° (tol < 1e-9)",
            BLANCO_PURO,
        ),
        (
            "ABANICOS Y LÍNEAS (n = 20)",
            f"6 secciones · 6 abanicos · {resumen['cuerdas_por_abanico']} cuerdas/abanico ({resumen['total_cuerdas_abanicos']} + 9 = {resumen['total_segmentos_dibujados']})",
            CIAN_ACENTO,
        ),
        (
            "6 HUECOS NEGROS MEDIDOS",
            f"3 ext. equiláteros {formatear_numero(lado_h, 2)}·L = L(n−2)/(6n) (60°) · 3 cent. 30°-30°-120°",
            ORO_BRILLANTE,
        ),
        (
            "PUNTOS MEDIOS Y CENTROIDE",
            f"M_BC = (0,5; 0) · M_AB = (0,25; {formatear_numero(pm['M_AB'][1], 3)}) · G = (0,5; {formatear_numero(g[1], 3)})",
            "#A7F3D0",
        ),
    )

    y_caja = 0.312
    for etq, txt, col in filas:
        caja = FancyBboxPatch(
            (0.062, y_caja),
            0.876,
            0.064,
            boxstyle="round,pad=0.0,rounding_size=0.012",
            facecolor="#0B1120",
            edgecolor=BORDE_PANEL,
            linewidth=1.3,
            zorder=12,
        )
        ax_ui.add_patch(caja)
        ax_ui.text(0.082, y_caja + 0.044, etq, color="#94A3B8", fontsize=11.0, fontweight="bold", ha="left", va="center", zorder=14)
        ax_ui.text(0.082, y_caja + 0.019, txt, color=col, fontsize=13.5, fontweight="bold", ha="left", va="center", zorder=14)
        y_caja -= 0.077


def _dibujar_tarjeta_final(
    ax_bg: object,
    ax_ui: object,
    fig: Figure,
    resumen: Dict[str, object],
    logo_arr: np.ndarray,
) -> None:
    """Dibuja la fase 42–45 s: resultados medidos y tarjeta exclusiva de suscripción."""
    tarjeta = FancyBboxPatch(
        (0.036, 0.328),
        0.928,
        0.532,
        boxstyle="round,pad=0.0,rounding_size=0.020",
        facecolor=FONDO_PANEL,
        edgecolor=BORDE_ORO,
        linewidth=2.0,
        zorder=2,
    )
    ax_bg.add_patch(tarjeta)

    # Mini mandala nítido en la esquina superior derecha de la tarjeta de resultados.
    ax_mini = fig.add_axes([0.645, 0.662, 0.285, 0.185], zorder=8)
    ax_mini.set_facecolor(FONDO_MANDALA)
    ax_mini.set_xlim(-0.04, 1.04)
    ax_mini.set_ylim(-0.03, 0.90)
    ax_mini.set_aspect("equal", adjustable="box")
    ax_mini.axis("off")
    _dibujar_mandala_completo(ax_mini, resumen, grosor_cuerda=1.1)

    ax_ui.text(
        0.072,
        0.818,
        "Resultados medidos",
        color=ORO_BRILLANTE,
        fontsize=24.0,
        fontfamily="serif",
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.072,
        0.774,
        "en triangulo.py (L = 1, n = 20)",
        color=CREMA_TITULO,
        fontsize=16.5,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )

    g = resumen["centroide_central"]  # type: ignore[assignment]
    lado_h = float(resumen["lado_hueco_equilatero_teorico"])  # type: ignore[arg-type]

    items = (
        ("4 TRIÁNGULOS DE LADO MITAD", "Lado = L/2 = 0,500 · Ángulos = 60,000°", BLANCO_PURO),
        (
            "6 SECCIONES Y ABANICOS",
            f"{resumen['cuerdas_por_abanico']} cuerdas/abanico · {resumen['total_cuerdas_abanicos']} cuerdas + 9 líneas = {resumen['total_segmentos_dibujados']}",
            CIAN_ACENTO,
        ),
        (
            "HUECO EXTERIOR (EQUILÁTERO)",
            f"Lado = L(n−2)/(6n) = {formatear_numero(lado_h, 3)}·L · Ángulos 60°-60°-60°",
            ORO_BRILLANTE,
        ),
        (
            "HUECOS CENTRALES (ESCALA 3/10)",
            "Por invariancia afín: lados 0,087; 0,087; 0,150 · 30°-30°-120°",
            "#F9A8D4",
        ),
        (
            "PUNTOS MEDIOS Y CENTROIDE",
            f"M_BC = (0,5; 0) · G = (0,5; {formatear_numero(g[1], 3)}) · Crédito: Codematrixvishal",
            "#A7F3D0",
        ),
    )

    y_it = 0.668
    for etq, txt, col in items:
        width_box = 0.545 if y_it > 0.60 else 0.856
        caja = FancyBboxPatch(
            (0.068, y_it),
            width_box,
            0.068,
            boxstyle="round,pad=0.0,rounding_size=0.012",
            facecolor="#0E172B",
            edgecolor=BORDE_PANEL,
            linewidth=1.2,
            zorder=8,
        )
        ax_ui.add_patch(caja)
        ax_ui.text(0.086, y_it + 0.047, etq, color="#94A3B8", fontsize=11.2, fontweight="bold", va="center", ha="left", zorder=9)
        ax_ui.text(0.086, y_it + 0.019, txt, color=col, fontsize=13.6, fontweight="bold", va="center", ha="left", zorder=9)
        y_it -= 0.081

    # Tarjeta de suscripción exclusiva de los últimos 3 s (t >= 42,0 s).
    card_sub = FancyBboxPatch(
        (0.036, 0.064),
        0.928,
        0.244,
        boxstyle="round,pad=0.0,rounding_size=0.024",
        facecolor="#111A33",
        edgecolor=ORO_BRILLANTE,
        linewidth=2.8,
        zorder=6,
    )
    ax_ui.add_patch(card_sub)

    oi_sub = OffsetImage(logo_arr, zoom=1.15)
    ab_sub = AnnotationBbox(
        oi_sub,
        (0.162, 0.186),
        frameon=False,
        xycoords=ax_ui.transAxes,
        zorder=10,
    )
    ax_ui.add_artist(ab_sub)

    ax_ui.text(
        0.295,
        0.238,
        "@reoxlab",
        color=ORO_BRILLANTE,
        fontsize=34,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.295,
        0.171,
        "Ciencia y tecnología sin humo",
        color=BLANCO_PURO,
        fontsize=24,
        fontweight="bold",
        va="center",
        ha="left",
        zorder=10,
    )
    ax_ui.text(
        0.295,
        0.110,
        "Inspirado en Codematrixvishal · Audio CC0 1.0",
        color=GRIS_TEXTO,
        fontsize=15.0,
        va="center",
        ha="left",
        zorder=10,
    )


def dibujar_fotograma(
    fig: Figure,
    cuadro: int,
    resumen: Dict[str, object],
    img_codigo: np.ndarray,
    total_lineas: int,
    logo_arr: np.ndarray,
) -> None:
    """Dibuja un fotograma completo de 1080×1920 según el índice temporal.

    Parámetros:
        fig: Figura Matplotlib de destino.
        cuadro: Índice de fotograma en [0, TOTAL_FOTOGRAMAS).
        resumen: Diccionario devuelto por triangulo.medir_mandala().
        img_codigo: Imagen rasterizada de todo el archivo triangulo.py.
        total_lineas: Cantidad de líneas de triangulo.py.
        logo_arr: Arreglo RGBA del logotipo v2 de Reox Lab.
    """
    t_video = cuadro / float(FPS)
    t_div = DURACION_CODIGO_S
    t_aba = t_div + DURACION_DIVISION_S
    t_comp = t_aba + DURACION_ABANICOS_S
    t_fin = t_comp + DURACION_COMPLETO_S

    fig.clf()
    fig.patch.set_facecolor(FONDO_GENERAL)

    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=1)
    ax_bg.set_facecolor(FONDO_GENERAL)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    ax_ui = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=25)
    ax_ui.patch.set_alpha(0.0)
    ax_ui.set_xlim(0.0, 1.0)
    ax_ui.set_ylim(0.0, 1.0)
    ax_ui.axis("off")

    if t_video < t_div:
        _dibujar_fase_codigo(ax_bg, ax_ui, fig, t_video, img_codigo, total_lineas)
    elif t_video < t_aba:
        _dibujar_fase_division(ax_bg, ax_ui, fig, t_video - t_div, resumen)
    elif t_video < t_comp:
        _dibujar_fase_abanicos(ax_bg, ax_ui, fig, t_video - t_aba, resumen)
    elif t_video < t_fin:
        _dibujar_fase_completo(ax_bg, ax_ui, fig, resumen)
    else:
        _dibujar_tarjeta_final(ax_bg, ax_ui, fig, resumen, logo_arr)

    _dibujar_cabecera_y_pie(ax_ui, logo_arr)


def renderizar_fotograma_aislado(t_video: float, ruta_png: Path) -> None:
    """Renderiza un único fotograma PNG en `t_video` s para inspección visual."""
    resumen = medir_mandala()
    img_codigo, total_lineas = prerenderizar_codigo()
    logo_arr = cargar_logo()

    cuadro = int(np.clip(round(t_video * FPS), 0, TOTAL_FOTOGRAMAS - 1))
    fig = Figure(figsize=(ANCHO / 100.0, ALTO / 100.0), dpi=100)
    canvas = FigureCanvasAgg(fig)
    dibujar_fotograma(fig, cuadro, resumen, img_codigo, total_lineas, logo_arr)
    canvas.draw()
    rgba = np.asarray(canvas.buffer_rgba())
    ruta_png.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba).save(ruta_png)


def renderizar_video(ruta_salida: Path = RUTA_VIDEO) -> Path:
    """Renderiza los 1 350 fotogramas y multiplexa el MP4 H.264/AAC con audio CC0 1.0.

    Parámetros:
        ruta_salida: Ruta destino del archivo MP4 final.

    Devuelve:
        Ruta del vídeo generado.
    """
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_tmp = ruta_salida.with_suffix(".part.mp4")

    resumen = medir_mandala()
    img_codigo, total_lineas = prerenderizar_codigo()
    logo_arr = cargar_logo()

    fig = Figure(figsize=(ANCHO / 100.0, ALTO / 100.0), dpi=100)
    canvas = FigureCanvasAgg(fig)

    with TemporaryDirectory() as tmpdir:
        ruta_wav = Path(tmpdir) / "musica_cc0.wav"
        generar_musica_cc0(ruta_wav, duracion_s=DURACION_VIDEO_S)

        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            f"{ANCHO}x{ALTO}",
            "-r",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            str(ruta_wav),
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(ruta_tmp),
        ]

        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            for cuadro in range(TOTAL_FOTOGRAMAS):
                dibujar_fotograma(fig, cuadro, resumen, img_codigo, total_lineas, logo_arr)
                canvas.draw()
                rgba = np.asarray(canvas.buffer_rgba())
                proc.stdin.write(rgba.tobytes())
        finally:
            proc.stdin.close()

        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg finalizó con código de error {ret}")

    ruta_tmp.replace(ruta_salida)
    return ruta_salida


if __name__ == "__main__":
    salida = renderizar_video()
    print(f"Vídeo renderizado correctamente en: {salida}")
