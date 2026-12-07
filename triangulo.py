"""Simulación geométrica y mediciones exactas del Triángulo Mandala (Reox Lab).

Construye un triángulo equilátero de lado L, lo subdivide mediante sus puntos
medios en cuatro triángulos equiláteros congruentes de lado L/2, divide el
triángulo central invertido mediante una «Y» desde su centroide hasta sus tres
vértices y llena las seis secciones resultantes con abanicos string art de n=20
divisiones por lado (t/n → (t+1)/n cíclico), midiendo cada hueco negro interior.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Dict, List, Tuple

import numpy as np


LADO_GRANDE: float = 1.0
N_DIVISIONES: int = 20
FPS_VIDEO: int = 30

# Duraciones exactas de las 5 fases del vídeo (45,0 s totales a 30 fps).
DURACION_CODIGO_S: float = 12.0
DURACION_DIVISION_S: float = 2.0
DURACION_ABANICOS_S: float = 24.0
DURACION_COMPLETO_S: float = 4.0
DURACION_FINAL_S: float = 3.0
DURACION_VIDEO_S: float = (
    DURACION_CODIGO_S
    + DURACION_DIVISION_S
    + DURACION_ABANICOS_S
    + DURACION_COMPLETO_S
    + DURACION_FINAL_S
)

# Orden de dibujo fiel al reel original de Codematrixvishal.
ORDEN_SECCIONES: Tuple[str, ...] = (
    "superior",
    "abajo_izquierda",
    "abajo_derecha",
    "centro_arriba",
    "centro_abajo_izquierda",
    "centro_abajo_derecha",
)

NOMBRES_SECCION: Dict[str, str] = {
    "superior": "1. Superior (exterior)",
    "abajo_izquierda": "2. Abajo-izquierda (exterior)",
    "abajo_derecha": "3. Abajo-derecha (exterior)",
    "centro_arriba": "4. Centro-arriba (invertido)",
    "centro_abajo_izquierda": "5. Centro-abajo-izquierda",
    "centro_abajo_derecha": "6. Centro-abajo-derecha",
}

# Paletas por sección replicando los degradados del original.
PALETAS_SECCION: Dict[str, Tuple[str, ...]] = {
    "superior": ("#00C8E8", "#0EA5E9", "#2563EB"),
    "abajo_izquierda": ("#FFD400", "#FF7A00", "#FF3D00"),
    "abajo_derecha": ("#22C55E", "#14B8A6", "#00C8E8"),
    "centro_arriba": ("#EC4899", "#D946EF", "#00C8E8"),
    "centro_abajo_izquierda": ("#FFD400", "#22C55E", "#FF7A00"),
    "centro_abajo_derecha": ("#3B82F6", "#EC4899", "#FF7A00"),
}

COLOR_CONTORNO_PRINCIPAL: str = "#FFFFFF"
COLOR_Y_CENTRAL: str = "#CBD5E1"
COLOR_FONDO: str = "#000000"


@dataclass(frozen=True)
class Cuerda:
    """Representa un segmento individual dentro de un abanico string art."""

    brazo: int
    t: int
    p1: Tuple[float, float]
    p2: Tuple[float, float]
    u: float
    color_rgb: Tuple[float, float, float]
    color_hex: str


@dataclass(frozen=True)
class SeccionMandala:
    """Describe una de las seis regiones triangulares del mandala y su abanico."""

    clave: str
    nombre: str
    es_exterior: bool
    vertices: Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]
    paleta: Tuple[str, ...]
    cuerdas: Tuple[Cuerda, ...]
    hueco: Dict[str, object]


def _hex_a_rgb01(color_hex: str) -> Tuple[float, float, float]:
    """Convierte un color hexadecimal '#RRGGBB' en tupla RGB normalizada [0, 1]."""
    limpio = color_hex.lstrip("#")
    r = int(limpio[0:2], 16) / 255.0
    g = int(limpio[2:4], 16) / 255.0
    b = int(limpio[4:6], 16) / 255.0
    return (r, g, b)


def _rgb01_a_hex(rgb: Tuple[float, float, float]) -> str:
    """Convierte una tupla RGB normalizada [0, 1] a cadena hexadecimal '#RRGGBB'."""
    r = int(round(np.clip(rgb[0], 0.0, 1.0) * 255.0))
    g = int(round(np.clip(rgb[1], 0.0, 1.0) * 255.0))
    b = int(round(np.clip(rgb[2], 0.0, 1.0) * 255.0))
    return f"#{r:02X}{g:02X}{b:02X}"


def interpolar_color(
    paleta: Tuple[str, ...],
    u: float,
) -> Tuple[Tuple[float, float, float], str]:
    """Interpola linealmente en la paleta de paradas para u ∈ [0, 1].

    Parámetros:
        paleta: Tupla ordenada de colores hexadecimales del abanico.
        u: Parámetro normalizado de avance a lo largo del abanico.

    Devuelve:
        Par ((r, g, b), '#RRGGBB') correspondiente al parámetro u.
    """
    if len(paleta) == 1:
        rgb = _hex_a_rgb01(paleta[0])
        return rgb, paleta[0].upper()

    u_acotado = float(np.clip(u, 0.0, 1.0))
    pos = u_acotado * (len(paleta) - 1)
    idx = min(int(math.floor(pos)), len(paleta) - 2)
    frac = pos - idx

    c0 = _hex_a_rgb01(paleta[idx])
    c1 = _hex_a_rgb01(paleta[idx + 1])
    rgb = (
        c0[0] + frac * (c1[0] - c0[0]),
        c0[1] + frac * (c1[1] - c0[1]),
        c0[2] + frac * (c1[2] - c0[2]),
    )
    return rgb, _rgb01_a_hex(rgb)


def medir_triangulo(
    p: Tuple[float, float],
    q: Tuple[float, float],
    r: Tuple[float, float],
) -> Dict[str, object]:
    """Mide los tres lados, los tres ángulos internos (en grados) y el área de PQR.

    Parámetros:
        p, q, r: Coordenadas cartesianas (x, y) de los tres vértices.

    Devuelve:
        Diccionario con longitudes de lados, ángulos en grados, perímetro y área.
    """
    pts = [
        np.asarray(p, dtype=np.float64),
        np.asarray(q, dtype=np.float64),
        np.asarray(r, dtype=np.float64),
    ]
    lados = [
        float(np.linalg.norm(pts[(i + 1) % 3] - pts[i]))
        for i in range(3)
    ]
    angulos: List[float] = []
    for i in range(3):
        v1 = pts[(i - 1) % 3] - pts[i]
        v2 = pts[(i + 1) % 3] - pts[i]
        cos_a = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
        angulos.append(math.degrees(math.acos(float(np.clip(cos_a, -1.0, 1.0)))))

    area = 0.5 * abs(
        (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1])
        - (pts[2][0] - pts[0][0]) * (pts[1][1] - pts[0][1])
    )
    return {
        "lados": lados,
        "angulos_deg": angulos,
        "perimetro": sum(lados),
        "area": float(area),
    }


def _producto_cruz_2d(a: np.ndarray, b: np.ndarray) -> float:
    """Calcula el producto vectorial escalar 2D (a_x·b_y - a_y·b_x)."""
    return float(a[0] * b[1] - a[1] * b[0])


def _recortar_poligono_semiplano(
    poligono: List[np.ndarray],
    a: np.ndarray,
    b: np.ndarray,
    punto_interior: np.ndarray,
) -> List[np.ndarray]:
    """Recorta el polígono conservando el semiplano de la cuerda hacia el centroide."""
    if not poligono:
        return []
    ref = _producto_cruz_2d(b - a, punto_interior - a)
    signo = 1.0 if ref >= 0.0 else -1.0

    salida: List[np.ndarray] = []
    m = len(poligono)
    for i in range(m):
        p1 = poligono[i]
        p2 = poligono[(i + 1) % m]
        d1 = signo * _producto_cruz_2d(b - a, p1 - a)
        d2 = signo * _producto_cruz_2d(b - a, p2 - a)
        if d1 >= -1e-12:
            salida.append(p1)
            if d2 < -1e-12:
                frac = d1 / (d1 - d2)
                salida.append(p1 + frac * (p2 - p1))
        elif d2 >= -1e-12:
            frac = d1 / (d1 - d2)
            salida.append(p1 + frac * (p2 - p1))
    return salida


def construir_geometria_base(lado: float = LADO_GRANDE) -> Dict[str, object]:
    """Construye los vértices del triángulo equilátero grande, puntos medios y centroide.

    Usa coordenadas exactas: B=(0, 0), C=(L, 0), A=(L/2, L·√3/2), garantizando
    ángulos de 60° y cuatro subtriángulos congruentes de lado L/2.

    Parámetros:
        lado: Longitud L del lado del triángulo equilátero grande.

    Devuelve:
        Diccionario con vértices, puntos medios, los 4 triángulos de lado L/2,
        el centroide central G y la definición de las 6 secciones.
    """
    altura = lado * math.sqrt(3.0) / 2.0
    a = (0.5 * lado, altura)
    b = (0.0, 0.0)
    c = (lado, 0.0)

    m_ab = (0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1]))
    m_ac = (0.5 * (a[0] + c[0]), 0.5 * (a[1] + c[1]))
    m_bc = (0.5 * (b[0] + c[0]), 0.5 * (b[1] + c[1]))

    # Centroide del triángulo central invertido: promedio de los 3 puntos medios.
    centroide = (
        (m_ab[0] + m_bc[0] + m_ac[0]) / 3.0,
        (m_ab[1] + m_bc[1] + m_ac[1]) / 3.0,
    )

    cuatro_triangulos = {
        "superior": (a, m_ab, m_ac),
        "abajo_izquierda": (m_ab, b, m_bc),
        "abajo_derecha": (m_ac, m_bc, c),
        "central_invertido": (m_ab, m_bc, m_ac),
    }

    secciones_vertices = {
        "superior": ((a, m_ab, m_ac), True),
        "abajo_izquierda": ((m_ab, b, m_bc), True),
        "abajo_derecha": ((m_ac, m_bc, c), True),
        "centro_arriba": ((centroide, m_ac, m_ab), False),
        "centro_abajo_izquierda": ((centroide, m_ab, m_bc), False),
        "centro_abajo_derecha": ((centroide, m_bc, m_ac), False),
    }

    return {
        "lado": lado,
        "altura": altura,
        "vertices": {"A": a, "B": b, "C": c},
        "puntos_medios": {"M_AB": m_ab, "M_AC": m_ac, "M_BC": m_bc},
        "centroide": centroide,
        "cuatro_triangulos": cuatro_triangulos,
        "secciones_vertices": secciones_vertices,
    }


def construir_abanico(
    p: Tuple[float, float],
    q: Tuple[float, float],
    r: Tuple[float, float],
    paleta: Tuple[str, ...],
    n: int = N_DIVISIONES,
) -> List[Cuerda]:
    """Genera las cuerdas del abanico string art para un triángulo (P, Q, R).

    Divide cada lado en n partes iguales y, para t = 0 .. n-2, une la fracción
    t/n del lado PQ con (t+1)/n del lado QR, repitiendo cíclicamente QR→RP y RP→PQ.
    El degradado de color avanza con t a lo largo del abanico.

    Parámetros:
        p, q, r: Vértices del triángulo de la sección.
        paleta: Colores del degradado de la sección.
        n: Número de divisiones por lado (por defecto 20).

    Devuelve:
        Lista ordenada de 3·(n - 1) objetos Cuerda.
    """
    pv = np.asarray(p, dtype=np.float64)
    qv = np.asarray(q, dtype=np.float64)
    rv = np.asarray(r, dtype=np.float64)
    brazos = ((pv, qv, rv), (qv, rv, pv), (rv, pv, qv))

    cuerdas: List[Cuerda] = []
    denom_u = max(1, n - 2)
    for idx_brazo, (u_pt, v_pt, w_pt) in enumerate(brazos):
        for t in range(n - 1):
            a_pt = u_pt + (t / float(n)) * (v_pt - u_pt)
            b_pt = v_pt + ((t + 1) / float(n)) * (w_pt - v_pt)
            u_norm = t / float(denom_u)
            rgb, c_hex = interpolar_color(paleta, u_norm)
            cuerdas.append(
                Cuerda(
                    brazo=idx_brazo,
                    t=t,
                    p1=(float(a_pt[0]), float(a_pt[1])),
                    p2=(float(b_pt[0]), float(b_pt[1])),
                    u=u_norm,
                    color_rgb=rgb,
                    color_hex=c_hex,
                )
            )
    return cuerdas


def calcular_hueco_negro(
    p: Tuple[float, float],
    q: Tuple[float, float],
    r: Tuple[float, float],
    n: int = N_DIVISIONES,
) -> Dict[str, object]:
    """Calcula exactamente la región interior sin cruzar (hueco negro) de una sección.

    Recorta el triángulo (P, Q, R) por los 3·(n - 1) semiplanos interiores de
    las cuerdas del abanico, obtiene el polígono envolvente exacto y extrae sus
    tres esquinas principales para medir lados y ángulos.

    Parámetros:
        p, q, r: Vértices del triángulo de la sección.
        n: Número de divisiones por lado.

    Devuelve:
        Diccionario con el polígono interior, las 3 esquinas, sus 3 lados,
        sus 3 ángulos en grados, el área del hueco y si es equilátero.
    """
    pv = np.asarray(p, dtype=np.float64)
    qv = np.asarray(q, dtype=np.float64)
    rv = np.asarray(r, dtype=np.float64)
    centroide = (pv + qv + rv) / 3.0

    poligono = [pv.copy(), qv.copy(), rv.copy()]
    for u_pt, v_pt, w_pt in ((pv, qv, rv), (qv, rv, pv), (rv, pv, qv)):
        for t in range(n - 1):
            a_pt = u_pt + (t / float(n)) * (v_pt - u_pt)
            b_pt = v_pt + ((t + 1) / float(n)) * (w_pt - v_pt)
            poligono = _recortar_poligono_semiplano(poligono, a_pt, b_pt, centroide)

    limpio: List[np.ndarray] = []
    for pt in poligono:
        if not limpio or float(np.linalg.norm(pt - limpio[-1])) > 1e-9:
            limpio.append(pt)
    if len(limpio) > 1 and float(np.linalg.norm(limpio[0] - limpio[-1])) < 1e-9:
        limpio.pop()

    pts = np.asarray(limpio, dtype=np.float64)
    k = len(pts)

    # Identifica las 3 esquinas más agudas de la envolvente parabólica.
    angulos_vertices: List[Tuple[float, int]] = []
    for i in range(k):
        v1 = pts[(i - 1) % k] - pts[i]
        v2 = pts[(i + 1) % k] - pts[i]
        cos_a = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))
        ang = math.degrees(math.acos(float(np.clip(cos_a, -1.0, 1.0))))
        angulos_vertices.append((ang, i))

    # Las 3 esquinas coinciden en los brazos exteriores o en los vértices más agudos;
    # en triángulos 120-30-30 dos esquinas tienen ángulo ~76° y la tercera ~151°.
    # Ordenamos por índice de vértice manteniendo la orientación cíclica del hueco.
    angulos_vertices.sort(key=lambda item: item[0])
    indices_esquinas = sorted(idx for _, idx in angulos_vertices[:3])
    esquinas = [(float(pts[idx][0]), float(pts[idx][1])) for idx in indices_esquinas]

    medida_esquinas = medir_triangulo(esquinas[0], esquinas[1], esquinas[2])
    lados_ord = sorted(medida_esquinas["lados"])  # type: ignore[arg-type]
    angulos_ord = sorted(medida_esquinas["angulos_deg"])  # type: ignore[arg-type]

    # Área exacta del polígono envolvente de k lados mediante fórmula de Gauss.
    xs = pts[:, 0]
    ys = pts[:, 1]
    area_pol = 0.5 * abs(float(np.sum(xs * np.roll(ys, -1) - np.roll(xs, -1) * ys)))

    es_equilatero = (
        max(lados_ord) - min(lados_ord) < 1e-9
        and all(abs(ang - 60.0) < 1e-9 for ang in angulos_ord)
    )

    return {
        "vertices_poligono": [(float(pt[0]), float(pt[1])) for pt in pts],
        "num_vertices_poligono": k,
        "esquinas": esquinas,
        "lados_esquinas": lados_ord,
        "angulos_esquinas_deg": angulos_ord,
        "area_poligono": area_pol,
        "area_triangulo_esquinas": float(medida_esquinas["area"]),
        "centro": (float(np.mean(xs)), float(np.mean(ys))),
        "es_equilatero": es_equilatero,
    }


def lado_hueco_equilatero_teorico(
    lado: float = LADO_GRANDE,
    n: int = N_DIVISIONES,
) -> float:
    """Devuelve el lado exacto del triángulo de esquinas del hueco exterior.

    Para n ≡ 2 (mód 3) —como n = 20— la intersección de las cuerdas extremas da
    exactamente L_hueco = (L / 2) · (n - 2) / (3 · n) = L · (n - 2) / (6 · n).
    Con L = 1 y n = 20 resulta L_hueco = 3·L / 20 = 0,15.
    """
    if n % 3 == 2:
        return lado * (n - 2) / (6.0 * n)
    geom = construir_geometria_base(lado=lado)
    tri_sup = geom["cuatro_triangulos"]["superior"]  # type: ignore[index]
    hueco = calcular_hueco_negro(*tri_sup, n=n)
    return float(hueco["lados_esquinas"][0])  # type: ignore[index]


def medir_mandala(lado: float = LADO_GRANDE, n: int = N_DIVISIONES) -> Dict[str, object]:
    """Ejecuta la construcción completa y devuelve todas las métricas verificadas.

    Parámetros:
        lado: Lado L del triángulo equilátero principal.
        n: Divisiones por lado de cada sección (por defecto 20).

    Devuelve:
        Diccionario completo con geometría, secciones, abanicos, conteo exacto
        de líneas y mediciones de los seis huecos negros.
    """
    base = construir_geometria_base(lado=lado)
    verts = base["vertices"]  # type: ignore[assignment]
    tri_grande = medir_triangulo(verts["A"], verts["B"], verts["C"])

    cuatro_medidos = {
        nombre: medir_triangulo(*tri)
        for nombre, tri in base["cuatro_triangulos"].items()  # type: ignore[union-attr]
    }

    secciones: List[SeccionMandala] = []
    sec_defs = base["secciones_vertices"]  # type: ignore[assignment]
    for clave in ORDEN_SECCIONES:
        tri_pts, es_ext = sec_defs[clave]
        paleta = PALETAS_SECCION[clave]
        cuerdas = construir_abanico(*tri_pts, paleta=paleta, n=n)
        hueco = calcular_hueco_negro(*tri_pts, n=n)
        secciones.append(
            SeccionMandala(
                clave=clave,
                nombre=NOMBRES_SECCION[clave],
                es_exterior=es_ext,
                vertices=tri_pts,
                paleta=paleta,
                cuerdas=tuple(cuerdas),
                hueco=hueco,
            )
        )

    cuerdas_por_abanico = 3 * (n - 1)
    total_cuerdas_abanicos = len(secciones) * cuerdas_por_abanico
    # 3 contorno grande + 3 triángulo medio + 3 de la «Y» central
    lineas_estructurales = 9

    return {
        "lado": lado,
        "n_divisiones": n,
        "altura": base["altura"],
        "vertices": verts,
        "triangulo_grande": tri_grande,
        "puntos_medios": base["puntos_medios"],
        "centroide_central": base["centroide"],
        "cuatro_triangulos": base["cuatro_triangulos"],
        "cuatro_triangulos_medidos": cuatro_medidos,
        "secciones": secciones,
        "num_secciones": len(secciones),
        "num_abanicos": len(secciones),
        "cuerdas_por_abanico": cuerdas_por_abanico,
        "segmentos_por_seccion_con_lados": cuerdas_por_abanico + 3,
        "total_cuerdas_abanicos": total_cuerdas_abanicos,
        "lineas_estructurales": lineas_estructurales,
        "total_segmentos_dibujados": total_cuerdas_abanicos + lineas_estructurales,
        "lado_hueco_equilatero_teorico": lado_hueco_equilatero_teorico(lado=lado, n=n),
        "escala_afin_hueco": (n - 2) / (3.0 * n),
    }


if __name__ == "__main__":
    res = medir_mandala()
    print("=== Triángulo Mandala v1.0.0 · Mediciones en Python ===")
    print(f"Triángulo grande lados: {res['triangulo_grande']['lados']}")
    print(f"Triángulo grande ángulos: {res['triangulo_grande']['angulos_deg']}")
    print(f"Puntos medios: {res['puntos_medios']}")
    print(f"Centroide central: {res['centroide_central']}")
    print(f"Secciones / abanicos: {res['num_secciones']} / {res['num_abanicos']}")
    print(
        f"Líneas: {res['cuerdas_por_abanico']} cuerdas/abanico "
        f"({res['segmentos_por_seccion_con_lados']} con sus 3 lados), "
        f"{res['total_cuerdas_abanicos']} + {res['lineas_estructurales']} = "
        f"{res['total_segmentos_dibujados']} totales"
    )
    lado_teorico = res["lado_hueco_equilatero_teorico"]
    print(f"Lado teórico hueco equilátero (n={res['n_divisiones']}): {lado_teorico:.6f}")
    for sec in res["secciones"]:  # type: ignore[attr-defined]
        h = sec.hueco
        print(
            f"  - {sec.clave}: equilátero={h['es_equilatero']}, "
            f"lados={[round(x, 6) for x in h['lados_esquinas']]}, "
            f"ángulos={[round(x, 4) for x in h['angulos_esquinas_deg']]}"
        )
