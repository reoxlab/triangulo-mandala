"""Síntesis de música instrumental propia bajo dominio público CC0 1.0.

Genera algorítmicamente en Python una pieza estéreo de 45,0 s sincronizada con
las cinco fases de «Triángulo Mandala» (colchones armónicos, arpegios suaves en
el código, pulsos cristalinos por cada abanico con panorámica espacial y cadencia
final), sin muestras externas ni audio de terceros. Dedicada al dominio público
bajo CC0 1.0 Universal.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple
import wave

import numpy as np

from triangulo import (
    DURACION_ABANICOS_S,
    DURACION_CODIGO_S,
    DURACION_COMPLETO_S,
    DURACION_DIVISION_S,
    DURACION_VIDEO_S,
)


LICENCIA_AUDIO: str = "CC0 1.0 Universal (Dominio Público)"
OBRA_AUTOR: str = "Reox Lab · Síntesis aditiva algorítmica en Python (CC0 1.0)"


def nota_hz(semitonos_desde_la4: int) -> float:
    """Convierte un desplazamiento en semitonos respecto a La4 (440 Hz) a hercios.

    Parámetros:
        semitonos_desde_la4: Número entero de semitonos respecto a La4.

    Devuelve:
        Frecuencia en hercios bajo temperamento igual de 12 tonos.
    """
    return 440.0 * (2.0 ** (semitonos_desde_la4 / 12.0))


def _mezclar_campana(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    t0: float,
    freq: float,
    dur: float,
    amp: float,
    pan: float,
    sr: int,
) -> None:
    """Añade una nota cristalina aditiva con panorámica estéreo de potencia constante.

    Parámetros:
        buf_l: Búfer del canal izquierdo.
        buf_r: Búfer del canal derecho.
        t0: Instante de inicio en segundos.
        freq: Frecuencia fundamental en Hz.
        dur: Duración efectiva de decaimiento en segundos.
        amp: Amplitud pico normalizada.
        pan: Balance estéreo en [-1,0, +1,0].
        sr: Frecuencia de muestreo en Hz.
    """
    i0 = int(round(t0 * sr))
    n = int(round(dur * sr))
    if i0 < 0 or i0 >= len(buf_l) or n <= 0:
        return
    i1 = min(i0 + n, len(buf_l))
    t = np.arange(i1 - i0, dtype=np.float64) / sr
    ataque = np.minimum(t / 0.010, 1.0)
    caida = np.exp(-t * (4.2 / max(dur, 0.18)))
    onda = (
        0.64 * np.sin(2.0 * np.pi * freq * t)
        + 0.24 * np.sin(2.0 * np.pi * 2.0 * freq * t) * np.exp(-t * 3.0)
        + 0.12 * np.sin(2.0 * np.pi * 3.0 * freq * t) * np.exp(-t * 5.2)
    )
    senal = amp * ataque * caida * onda
    pan_acotado = float(np.clip(pan, -1.0, 1.0))
    gan_l = math_sqrt(0.5 * (1.0 - pan_acotado))
    gan_r = math_sqrt(0.5 * (1.0 + pan_acotado))
    buf_l[i0:i1] += senal * gan_l
    buf_r[i0:i1] += senal * gan_r


def math_sqrt(valor: float) -> float:
    """Calcula la raíz cuadrada real de un flotante no negativo."""
    return float(np.sqrt(max(0.0, valor)))


def _mezclar_pulso_grave(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    t0: float,
    freq_ini: float,
    freq_fin: float,
    dur: float,
    amp: float,
    sr: int,
) -> None:
    """Sintetiza un pulso percusivo grave centrado para marcar cambios de sección.

    Parámetros:
        buf_l: Búfer del canal izquierdo.
        buf_r: Búfer del canal derecho.
        t0: Instante de inicio en segundos.
        freq_ini: Frecuencia inicial del barrido en Hz.
        freq_fin: Frecuencia base final en Hz.
        dur: Duración del pulso en segundos.
        amp: Amplitud pico del pulso.
        sr: Frecuencia de muestreo en Hz.
    """
    i0 = int(round(t0 * sr))
    n = int(round(dur * sr))
    if i0 < 0 or i0 >= len(buf_l) or n <= 0:
        return
    i1 = min(i0 + n, len(buf_l))
    t = np.arange(i1 - i0, dtype=np.float64) / sr
    freq_t = freq_fin + (freq_ini - freq_fin) * np.exp(-t * 22.0)
    fase = 2.0 * np.pi * np.cumsum(freq_t) / sr
    env = np.minimum(t / 0.006, 1.0) * np.exp(-t * (6.0 / max(dur, 0.15)))
    pulso = amp * env * (0.85 * np.sin(fase) + 0.15 * np.sin(2.0 * fase))
    buf_l[i0:i1] += pulso * 0.7071
    buf_r[i0:i1] += pulso * 0.7071


def _mezclar_colchon(
    buf_l: np.ndarray,
    buf_r: np.ndarray,
    t_ini: float,
    t_fin: float,
    freqs: List[float],
    amp: float,
    sr: int,
) -> None:
    """Superpone un colchón armónico estéreo suave con envolvente gradual.

    Parámetros:
        buf_l: Búfer del canal izquierdo.
        buf_r: Búfer del canal derecho.
        t_ini: Instante inicial en segundos.
        t_fin: Instante final en segundos.
        freqs: Lista de frecuencias del acorde en Hz.
        amp: Amplitud base del colchón.
        sr: Frecuencia de muestreo en Hz.
    """
    i0 = max(0, int(round(t_ini * sr)))
    i1 = min(len(buf_l), int(round(t_fin * sr)))
    if i1 <= i0:
        return
    t = np.arange(i1 - i0, dtype=np.float64) / sr
    dur = (i1 - i0) / float(sr)
    ramp_in = min(0.70, dur * 0.25)
    ramp_out = min(0.90, dur * 0.30)

    env = np.ones_like(t)
    if ramp_in > 0.0:
        env *= np.minimum(t / ramp_in, 1.0)
    if ramp_out > 0.0:
        env *= np.minimum((dur - t) / ramp_out, 1.0)

    lfo = 1.0 + 0.06 * np.sin(2.0 * np.pi * 0.35 * t)
    n_voces = max(1, len(freqs))
    for k, f in enumerate(freqs):
        pan = -0.36 + 0.72 * (k / max(1, n_voces - 1)) if n_voces > 1 else 0.0
        gan_l = math_sqrt(0.5 * (1.0 - pan))
        gan_r = math_sqrt(0.5 * (1.0 + pan))
        voz = (
            0.72 * np.sin(2.0 * np.pi * f * t)
            + 0.20 * np.sin(2.0 * np.pi * 2.0 * f * t + 0.4 * k)
            + 0.08 * np.sin(2.0 * np.pi * 0.5 * f * t)
        )
        senal = (amp / n_voces) * env * lfo * voz
        buf_l[i0:i1] += senal * gan_l
        buf_r[i0:i1] += senal * gan_r


def generar_musica_cc0(ruta_wav: Path, duracion_s: float = DURACION_VIDEO_S, sr: int = 44100) -> Path:
    """Genera el archivo WAV estéreo CC0 1.0 de 45,0 s para el vídeo del mandala.

    Parámetros:
        ruta_wav: Ruta destino del archivo WAV PCM de 16 bits.
        duracion_s: Duración total en segundos (45,0 s por defecto).
        sr: Frecuencia de muestreo en Hz (44 100 Hz por defecto).

    Devuelve:
        Ruta del archivo WAV generado en disco.
    """
    total_muestras = int(round(duracion_s * sr))
    buf_l = np.zeros(total_muestras, dtype=np.float64)
    buf_r = np.zeros(total_muestras, dtype=np.float64)

    # Progresión armónica en Re menor / Fa mayor / Do mayor / Sol mayor (ambiente luminoso).
    t_div = DURACION_CODIGO_S
    t_abanicos = t_div + DURACION_DIVISION_S
    t_comp = t_abanicos + DURACION_ABANICOS_S
    t_fin = t_comp + DURACION_COMPLETO_S

    acordes: Tuple[Tuple[float, float, List[int], float], ...] = (
        (0.0, 6.2, [-19, -12, -7, -2, 2], 0.22),
        (5.8, 12.2, [-17, -10, -5, 0, 4], 0.23),
        (11.8, 14.3, [-15, -8, -3, 2, 7], 0.25),
        (14.0, 22.2, [-19, -12, -7, -2, 2], 0.25),
        (21.8, 30.2, [-17, -10, -5, 0, 5], 0.26),
        (29.8, 38.2, [-14, -7, -2, 3, 7], 0.27),
        (37.8, 42.2, [-12, -5, 0, 4, 7], 0.30),
        (41.8, duracion_s, [-19, -12, -5, 0, 2], 0.26),
    )
    for t0, t1, notas, amp in acordes:
        _mezclar_colchon(buf_l, buf_r, t0, t1, [nota_hz(n) for n in notas], amp, sr)

    # 0–12 s: arpegio suave y constante durante el desplazamiento de triangulo.py.
    escala_cod = [-7, -5, -2, 0, 2, 5, 7, 10]
    for paso in range(24):
        t_nota = 0.30 + paso * 0.48
        semi = escala_cod[paso % len(escala_cod)]
        pan = -0.35 + 0.70 * ((paso % 4) / 3.0)
        _mezclar_campana(buf_l, buf_r, t_nota, nota_hz(semi), 0.75, 0.085, pan, sr)

    # 12–14 s: tríada ascendente marcando el triángulo grande, puntos medios y «Y» central.
    _mezclar_pulso_grave(buf_l, buf_r, t_div, 115.0, 55.0, 0.35, 0.22, sr)
    for idx, semi in enumerate((-5, 0, 7)):
        _mezclar_campana(buf_l, buf_r, t_div + 0.25 + idx * 0.50, nota_hz(semi), 1.1, 0.14, 0.0, sr)

    # 14–38 s: 6 abanicos (4,0 s cada uno) con arpegios geométricos y cierre en su hueco negro.
    pan_seccion = (0.0, -0.55, 0.55, 0.0, -0.35, 0.35)
    base_seccion = (-7, -5, -2, 0, 2, 5)
    motivo = (0, 4, 7, 12, 7, 14, 16)
    for sec_idx in range(6):
        t_sec = t_abanicos + sec_idx * 4.0
        pan = pan_seccion[sec_idx]
        raiz = base_seccion[sec_idx]
        _mezclar_pulso_grave(buf_l, buf_r, t_sec, 125.0, 58.0, 0.32, 0.20, sr)
        for k in range(10):
            t_arp = t_sec + 0.18 + k * 0.31
            semi = raiz + motivo[k % len(motivo)]
            _mezclar_campana(
                buf_l,
                buf_r,
                t_arp,
                nota_hz(semi),
                0.65,
                0.095,
                pan * 0.8 + 0.18 * math_sin(k),
                sr,
            )
        # Campana clara al completarse el hueco negro de la sección.
        _mezclar_campana(buf_l, buf_r, t_sec + 3.32, nota_hz(raiz + 12), 1.35, 0.14, pan, sr)

    # 38–42 s: mandala completo y números medidos.
    _mezclar_pulso_grave(buf_l, buf_r, t_comp, 130.0, 52.0, 0.45, 0.25, sr)
    for idx, semi in enumerate((0, 4, 7, 12, 16)):
        _mezclar_campana(buf_l, buf_r, t_comp + 0.15 + idx * 0.22, nota_hz(semi), 1.8, 0.12, -0.4 + 0.2 * idx, sr)

    # 42–45 s: cadencia conclusiva con desvanecimiento suave.
    _mezclar_campana(buf_l, buf_r, t_fin + 0.10, nota_hz(12), 2.2, 0.14, 0.0, sr)
    _mezclar_campana(buf_l, buf_r, t_fin + 0.45, nota_hz(14), 2.0, 0.11, 0.25, sr)

    # Normalización segura y desvanecimiento de cierre para evitar chasquidos.
    pico = float(max(np.max(np.abs(buf_l)), np.max(np.abs(buf_r)), 1e-6))
    escala = 0.82 / pico
    buf_l *= escala
    buf_r *= escala

    n_fade_in = min(int(0.08 * sr), total_muestras)
    n_fade_out = min(int(0.85 * sr), total_muestras)
    buf_l[:n_fade_in] *= np.linspace(0.0, 1.0, n_fade_in)
    buf_r[:n_fade_in] *= np.linspace(0.0, 1.0, n_fade_in)
    buf_l[-n_fade_out:] *= np.linspace(1.0, 0.0, n_fade_out)
    buf_r[-n_fade_out:] *= np.linspace(1.0, 0.0, n_fade_out)

    estereo = np.column_stack([buf_l, buf_r])
    pcm16 = np.clip(np.round(estereo * 32767.0), -32768, 32767).astype(np.int16)

    ruta_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(ruta_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    return ruta_wav


def math_sin(x: float) -> float:
    """Devuelve el seno real de un ángulo en radianes."""
    return float(np.sin(x))
