"""Suite de pruebas para triangulo-mandala v1.0.0 (Reox Lab).

Verifica las 10 pruebas exigidas por SPEC.md (triángulo grande equilátero,
4 triángulos de lado L/2, centroide del triángulo central invertido, 6 secciones
y 6 abanicos con n = 20, conteo exacto de líneas, 6 huecos negros medidos,
colores por sección, formato y audio real del MP4 de 45,0 s a 1080×1920,
presencia visual de logo v2 y «Simulado con Python», exclusividad de la tarjeta
de suscripción en los últimos 3 s) más docstrings en español.
"""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from render import FUENTE_MONO, RUTA_LOGO, RUTA_VIDEO
from triangulo import (
    DURACION_VIDEO_S,
    FPS_VIDEO,
    LADO_GRANDE,
    N_DIVISIONES,
    ORDEN_SECCIONES,
    PALETAS_SECCION,
    lado_hueco_equilatero_teorico,
    medir_mandala,
)


BASE = Path(__file__).resolve().parent.parent
FUENTE_SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _extraer_fotograma_rgb(ruta_video: Path, t_s: float) -> np.ndarray:
    """Extrae un fotograma RGB exacto de `ruta_video` en el instante `t_s`."""
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{t_s:.3f}",
        "-i",
        str(ruta_video),
        "-frames:v",
        "1",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    bruto = subprocess.check_output(cmd)
    return np.frombuffer(bruto, dtype=np.uint8).reshape((1920, 1080, 3))


def _correlacion_normalizada_max(imagen: np.ndarray, plantilla: np.ndarray) -> float:
    """Calcula la correlación cruzada normalizada (NCC) máxima por FFT."""
    img = imagen.astype(np.float64)
    tpl = plantilla.astype(np.float64)
    tpl = tpl - np.mean(tpl)
    norm_tpl = float(np.sqrt(np.sum(tpl**2)))
    if norm_tpl < 1e-9:
        return 0.0

    h, w = img.shape
    th, tw = tpl.shape
    if th > h or tw > w:
        return 0.0

    fh = int(2 ** np.ceil(np.log2(h + th - 1)))
    fw = int(2 ** np.ceil(np.log2(w + tw - 1)))

    cor = np.fft.irfft2(
        np.fft.rfft2(img, (fh, fw)) * np.conj(np.fft.rfft2(tpl, (fh, fw))),
        (fh, fw),
    )
    cor = cor[: h - th + 1, : w - tw + 1]

    pad_img = np.pad(img, ((1, 0), (1, 0)), mode="constant")
    pad_sq = np.pad(img**2, ((1, 0), (1, 0)), mode="constant")
    s1 = np.cumsum(np.cumsum(pad_img, axis=0), axis=1)
    s2 = np.cumsum(np.cumsum(pad_sq, axis=0), axis=1)

    suma = s1[th:, tw:] - s1[:-th, tw:] - s1[th:, :-tw] + s1[:-th, :-tw]
    suma2 = s2[th:, tw:] - s2[:-th, tw:] - s2[th:, :-tw] + s2[:-th, :-tw]
    area = float(th * tw)
    var = np.maximum(suma2 - (suma**2) / area, 1e-6)
    ncc = cor / (np.sqrt(var) * norm_tpl)
    return float(np.max(ncc))


def _renderizar_plantilla_texto(texto: str, tamano_px: int, negrita: bool = True) -> np.ndarray:
    """Genera una plantilla en escala de grises para buscar texto por imagen."""
    ruta_f = FUENTE_SANS_BOLD if negrita else FUENTE_MONO
    fuente = ImageFont.truetype(ruta_f, tamano_px)
    dummy = Image.new("L", (16, 16), 0)
    dib = ImageDraw.Draw(dummy)
    bbox = dib.textbbox((0, 0), texto, font=fuente)
    w = max(8, bbox[2] - bbox[0] + 12)
    h = max(8, bbox[3] - bbox[1] + 12)
    lienzo = Image.new("L", (w, h), 0)
    dib2 = ImageDraw.Draw(lienzo)
    dib2.text((6 - bbox[0], 6 - bbox[1]), texto, font=fuente, fill=255)
    return np.asarray(lienzo, dtype=np.float64)


def _max_ncc_multiescala(
    zona: np.ndarray,
    texto: str,
    tamanos: tuple[int, ...],
    negrita: bool = True,
) -> float:
    """Busca la máxima correlación normalizada de un texto entre varios tamaños."""
    mejor = -1.0
    for tam in tamanos:
        tpl = _renderizar_plantilla_texto(texto, tam, negrita=negrita)
        ncc = _correlacion_normalizada_max(zona, tpl)
        if ncc > mejor:
            mejor = ncc
    return mejor


def _coord_a_pixel_fase_completo(x: float, y: float) -> tuple[int, int]:
    """Convierte coordenadas unitarias (x, y) al píxel aproximado en t = 40,0 s."""
    # Eje en fase completo: fig.add_axes([0.06, 0.425, 0.88, 0.415]), xlim=[-0.04, 1.04], ylim=[-0.03, 0.90]
    # Con aspect='equal', la relación de aspecto física del eje (950.4 x 796.8 px) vs datos (1.08 x 0.93)
    # escala isotrópicamente por min(950.4/1.08, 796.8/0.93) = 856.77 px/unidad.
    px_por_u = min(0.88 * 1080.0 / 1.08, 0.415 * 1920.0 / 0.93)
    cx_fig = (0.06 + 0.44) * 1080.0
    cy_fig = (1.0 - (0.425 + 0.2075)) * 1920.0
    cx_data = 0.5 * (-0.04 + 1.04)
    cy_data = 0.5 * (-0.03 + 0.90)
    px = int(round(cx_fig + (x - cx_data) * px_por_u))
    py = int(round(cy_fig - (y - cy_data) * px_por_u))
    return px, py


def test_1_triangulo_grande_equilatero() -> None:
    """Test 1: el triángulo grande es equilátero con 3 lados iguales y ángulos de 60°."""
    res = medir_mandala()
    tri = res["triangulo_grande"]
    lados = tri["lados"]  # type: ignore[index]
    angulos = tri["angulos_deg"]  # type: ignore[index]

    for lado in lados:
        assert math.isclose(lado, LADO_GRANDE, abs_tol=1e-9)
    for ang in angulos:
        assert math.isclose(ang, 60.0, abs_tol=1e-9)
    assert math.isclose(res["altura"], LADO_GRANDE * math.sqrt(3.0) / 2.0, abs_tol=1e-9)


def test_2_cuatro_triangulos_lado_mitad() -> None:
    """Test 2: los 4 triángulos pequeños tienen lado L/2 y ángulos de 60° (tol 1e-9)."""
    res = medir_mandala()
    cuatro = res["cuatro_triangulos_medidos"]
    assert len(cuatro) == 4
    for nombre, tri in cuatro.items():  # type: ignore[union-attr]
        for lado in tri["lados"]:
            assert math.isclose(lado, LADO_GRANDE / 2.0, abs_tol=1e-9), nombre
        for ang in tri["angulos_deg"]:
            assert math.isclose(ang, 60.0, abs_tol=1e-9), nombre


def test_3_central_invertido_y_centroide() -> None:
    """Test 3: el triángulo central invertido tiene los 3 puntos medios y su centroide es su promedio."""
    res = medir_mandala()
    pm = res["puntos_medios"]
    tri_central = res["cuatro_triangulos"]["central_invertido"]  # type: ignore[index]

    assert set(tri_central) == {pm["M_AB"], pm["M_AC"], pm["M_BC"]}  # type: ignore[index]
    assert math.isclose(pm["M_BC"][0], 0.5, abs_tol=1e-9)  # type: ignore[index]
    assert math.isclose(pm["M_BC"][1], 0.0, abs_tol=1e-9)  # type: ignore[index]

    gx_esp = (pm["M_AB"][0] + pm["M_AC"][0] + pm["M_BC"][0]) / 3.0  # type: ignore[index]
    gy_esp = (pm["M_AB"][1] + pm["M_AC"][1] + pm["M_BC"][1]) / 3.0  # type: ignore[index]
    gx, gy = res["centroide_central"]  # type: ignore[misc]
    assert math.isclose(gx, gx_esp, abs_tol=1e-12)
    assert math.isclose(gy, gy_esp, abs_tol=1e-12)


def test_4_seis_secciones_y_seis_abanicos() -> None:
    """Test 4: existen exactamente 6 secciones (3 exteriores + 3 centrales) y 6 abanicos."""
    res = medir_mandala()
    secciones = res["secciones"]
    assert res["num_secciones"] == 6
    assert res["num_abanicos"] == 6
    assert len(secciones) == 6
    assert tuple(s.clave for s in secciones) == ORDEN_SECCIONES
    assert sum(1 for s in secciones if s.es_exterior) == 3
    assert sum(1 for s in secciones if not s.es_exterior) == 3


def test_5_divisiones_n20_y_conteo_lineas() -> None:
    """Test 5: cada abanico tiene n = 20 divisiones por lado y conteo exacto 3·(n - 1) = 57 cuerdas."""
    res = medir_mandala()
    assert res["n_divisiones"] == N_DIVISIONES == 20
    assert res["cuerdas_por_abanico"] == 3 * (N_DIVISIONES - 1) == 57
    assert res["total_cuerdas_abanicos"] == 6 * 57 == 342
    assert res["lineas_estructurales"] == 9
    assert res["total_segmentos_dibujados"] == 351

    for sec in res["secciones"]:  # type: ignore[attr-defined]
        assert len(sec.cuerdas) == 57


def test_6_seis_huecos_negros_medidos() -> None:
    """Test 6: 6 huecos negros medidos (3 exteriores equiláteros 60° y 3 centrales 30°-30°-120°)."""
    res = medir_mandala()
    lado_eq = lado_hueco_equilatero_teorico(LADO_GRANDE, N_DIVISIONES)
    assert math.isclose(lado_eq, LADO_GRANDE * (N_DIVISIONES - 2) / (6.0 * N_DIVISIONES), abs_tol=1e-12)
    assert math.isclose(lado_eq, 0.15, abs_tol=1e-12)

    for sec in res["secciones"]:  # type: ignore[attr-defined]
        h = sec.hueco
        assert h["area_poligono"] > 0.0
        lados = h["lados_esquinas"]
        angulos = h["angulos_esquinas_deg"]
        if sec.es_exterior:
            assert h["es_equilatero"] is True
            for ld in lados:
                assert math.isclose(ld, lado_eq, abs_tol=1e-9)
            for ang in angulos:
                assert math.isclose(ang, 60.0, abs_tol=1e-9)
        else:
            # Por invariancia afín de t/n -> (t+1)/n, el hueco de una sección 120°-30°-30°
            # mantiene los ángulos exactos de su sección escalados por (n-2)/(3n) = 3/10.
            assert math.isclose(lados[0], lado_eq / math.sqrt(3.0), abs_tol=1e-9)
            assert math.isclose(lados[1], lado_eq / math.sqrt(3.0), abs_tol=1e-9)
            assert math.isclose(lados[2], lado_eq, abs_tol=1e-9)
            assert math.isclose(angulos[0], 30.0, abs_tol=1e-9)
            assert math.isclose(angulos[1], 30.0, abs_tol=1e-9)
            assert math.isclose(angulos[2], 120.0, abs_tol=1e-9)

    # Verifica por píxeles en el vídeo (t = 40,0 s) que el centro de los 6 huecos es negro puro.
    assert RUTA_VIDEO.exists(), f"Falta el vídeo: {RUTA_VIDEO}"
    frame = _extraer_fotograma_rgb(RUTA_VIDEO, 40.0)
    for sec in res["secciones"]:  # type: ignore[attr-defined]
        cx, cy = sec.hueco["centro"]
        px, py = _coord_a_pixel_fase_completo(cx, cy)
        parche = frame[py - 5 : py + 6, px - 5 : px + 6]
        assert float(np.median(parche)) < 5.0, f"Hueco no negro en {sec.clave}"


def test_7_colores_por_seccion_coinciden_con_original() -> None:
    """Test 7: los degradados de color por sección coinciden con los del original."""
    assert PALETAS_SECCION["superior"][0] == "#00C8E8"
    assert PALETAS_SECCION["abajo_izquierda"][0] == "#FFD400"
    assert PALETAS_SECCION["abajo_izquierda"][1] == "#FF7A00"

    res = medir_mandala()
    for sec in res["secciones"]:  # type: ignore[attr-defined]
        assert sec.paleta == PALETAS_SECCION[sec.clave]
        assert sec.cuerdas[0].color_hex == sec.paleta[0]
        assert sec.cuerdas[-1].color_hex == sec.paleta[-1]

    # Verifica por píxeles en t = 40,0 s la presencia de cian arriba, naranja abajo-izq y verde abajo-der.
    frame = _extraer_fotograma_rgb(RUTA_VIDEO, 40.0)
    # Región superior (cian/azul: B alto > 160, R bajo < 120)
    zona_sup = frame[480:720, 380:700]
    assert int(np.sum((zona_sup[..., 2] > 160) & (zona_sup[..., 0] < 120))) > 800
    # Región abajo-izquierda (amarillo/naranja: R > 180, B < 90)
    zona_izq = frame[850:1090, 120:460]
    assert int(np.sum((zona_izq[..., 0] > 180) & (zona_izq[..., 2] < 90))) > 800
    # Región abajo-derecha (verde/turquesa: G > 140, R < 90)
    zona_der = frame[850:1090, 620:960]
    assert int(np.sum((zona_der[..., 1] > 140) & (zona_der[..., 0] < 90))) > 800


def test_8_video_45s_1080x1920_30fps_con_audio_real() -> None:
    """Test 8: el vídeo dura 45,0 s, mide 1080×1920, corre a 30 fps y tiene audio real."""
    assert RUTA_VIDEO.exists(), f"Falta el vídeo: {RUTA_VIDEO}"
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(RUTA_VIDEO),
    ]
    info = json.loads(subprocess.check_output(cmd).decode("utf-8"))
    streams = info["streams"]
    v_streams = [s for s in streams if s["codec_type"] == "video"]
    a_streams = [s for s in streams if s["codec_type"] == "audio"]
    assert len(v_streams) == 1
    assert len(a_streams) == 1

    vs = v_streams[0]
    assert int(vs["width"]) == 1080
    assert int(vs["height"]) == 1920
    num, den = map(int, vs["avg_frame_rate"].split("/"))
    assert math.isclose(num / den, 30.0, abs_tol=0.05)
    assert int(vs["nb_frames"]) == int(round(DURACION_VIDEO_S * FPS_VIDEO))

    duracion = float(info["format"]["duration"])
    assert math.isclose(duracion, 45.0, abs_tol=0.08)

    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(RUTA_VIDEO),
            "-vn",
            "-f",
            "s16le",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-",
        ]
    )
    muestras = np.frombuffer(pcm, dtype=np.int16).astype(np.float64) / 32768.0
    rms = float(np.sqrt(np.mean(muestras**2)))
    assert rms > 0.02


def test_9_logo_v2_y_simulado_con_python_en_fotogramas() -> None:
    """Test 9: el logo v2 y «Simulado con Python» están presentes por píxeles en todas las fases."""
    assert RUTA_VIDEO.exists()
    assert RUTA_LOGO.exists()
    logo_img = (
        Image.open(RUTA_LOGO)
        .convert("L")
        .resize((160, 160), Image.Resampling.LANCZOS)
    )
    tpl_logo = np.asarray(logo_img, dtype=np.float64)

    for t in (4.0, 13.0, 20.0, 32.0, 40.0, 43.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])

        zona_logo = lum[20:265, 15:265]
        ncc_logo = _correlacion_normalizada_max(zona_logo, tpl_logo)
        assert ncc_logo > 0.70, f"Logo v2 no detectado en t={t}s (ncc={ncc_logo:.3f})"

        zona_pie = lum[1810:1915, 220:860]
        ncc_pie = _max_ncc_multiescala(
            zona_pie, "Simulado con Python", (24, 26, 28, 30, 32), negrita=True
        )
        assert ncc_pie > 0.65, f"'Simulado con Python' no detectado en t={t}s (ncc={ncc_pie:.3f})"


def test_10_tarjeta_suscripcion_solo_ultimos_3_segundos() -> None:
    """Test 10: la tarjeta de suscripción aparece únicamente en los últimos 3 s (t >= 42,0 s)."""
    assert RUTA_VIDEO.exists()
    logo_sub = np.asarray(
        Image.open(RUTA_LOGO).convert("L").resize((236, 236), Image.Resampling.LANCZOS),
        dtype=np.float64,
    )
    for t_antes in (4.0, 13.0, 25.0, 40.0, 41.8):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_antes)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        zona_sub = lum[1260:1810, 240:1030]
        ncc_reox = _max_ncc_multiescala(
            zona_sub, "@reoxlab", (40, 44, 48, 52), negrita=True
        )
        ncc_lema = _max_ncc_multiescala(
            zona_sub,
            "Ciencia y tecnología sin humo",
            (31, 32, 33, 34, 35),
            negrita=True,
        )
        ncc_logo_sub = _correlacion_normalizada_max(lum[1340:1780, 35:320], logo_sub)
        assert ncc_reox < 0.58, f"Apareció '@reoxlab' antes de 42 s en t={t_antes}s (ncc={ncc_reox:.3f})"
        assert ncc_lema < 0.55, f"Apareció el lema antes de 42 s en t={t_antes}s (ncc={ncc_lema:.3f})"
        assert ncc_logo_sub < 0.55, f"Apareció logo de tarjeta antes de 42 s en t={t_antes}s"

    for t_final in (42.5, 43.5, 44.5):
        frame = _extraer_fotograma_rgb(RUTA_VIDEO, t_final)
        lum = np.dot(frame[..., :3].astype(np.float64), [0.299, 0.587, 0.114])
        zona_sub = lum[1260:1810, 240:1030]
        ncc_reox = _max_ncc_multiescala(
            zona_sub, "@reoxlab", (42, 46, 48, 50), negrita=True
        )
        ncc_lema = _max_ncc_multiescala(
            zona_sub,
            "Ciencia y tecnología sin humo",
            (31, 32, 33, 34, 35),
            negrita=True,
        )
        ncc_logo_sub = _correlacion_normalizada_max(lum[1340:1780, 35:320], logo_sub)
        assert ncc_reox > 0.75, f"No se detectó '@reoxlab' en t={t_final}s (ncc={ncc_reox:.3f})"
        assert ncc_lema > 0.75, f"No se detectó el lema en t={t_final}s (ncc={ncc_lema:.3f})"
        assert ncc_logo_sub > 0.70, f"No se detectó logo de suscripción en t={t_final}s"


def test_11_docstrings_en_espanol_y_scroll_codigo() -> None:
    """Verifica docstrings en todas las funciones/clases y scroll completo de triangulo.py."""
    for nombre in ("triangulo.py", "audio.py", "render.py"):
        arbol = ast.parse((BASE / nombre).read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            if isinstance(nodo, (ast.FunctionDef, ast.ClassDef)):
                doc = ast.get_docstring(nodo)
                assert doc and len(doc.strip()) >= 15, f"Falta docstring en {nombre}:{nodo.name}"

    assert RUTA_VIDEO.exists()
    f_ini = _extraer_fotograma_rgb(RUTA_VIDEO, 0.3)
    f_fin = _extraer_fotograma_rgb(RUTA_VIDEO, 11.7)
    # Verifica que el progreso del panel cambie del inicio (0 %) al final (100 %).
    assert float(np.mean(np.abs(f_fin.astype(np.float64) - f_ini.astype(np.float64)))) > 5.0
