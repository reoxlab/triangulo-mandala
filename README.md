# triangulo-mandala · Reox Lab (v1.0.0)

Simulación geométrica y renderizado en **Python** del «Triángulo Mandala»
(*string art* de 6 secciones) en formato vertical 9:16 (`45,0 s`, `1080 × 1920`,
`30 fps`) con audio propio CC0 1.0 y las mediciones matemáticas en pantalla.

Inspirado en Codematrixvishal («Triangle Mandala»):
https://www.facebook.com/reel/3145776042259738/

**Simulado con Python**

## Geometría medida y hallazgo clave de invariancia afín

1. **Triángulo grande y 4 subtriángulos de lado mitad ($L/2$)**:
   - Coordenadas unitarias ($L = 1$): $A = (0{,}5;\, \sqrt{3}/2) \approx (0{,}5;\, 0{,}866025)$, $B = (0;\, 0)$, $C = (1;\, 0)$.
   - Puntos medios: $M_{AB} = (0{,}25;\, 0{,}433013)$, $M_{AC} = (0{,}75;\, 0{,}433013)$, $M_{BC} = (0{,}5;\, 0)$.
   - Los 4 triángulos de lado mitad ($L/2 = 0{,}5$) cumplen exactamente ángulos de $60^\circ$ (tolerancia $< 10^{-9}$).
   - Centroide del triángulo central invertido: $G = (M_{AB} + M_{BC} + M_{AC}) / 3 = (0{,}5;\, \sqrt{3}/6) \approx (0{,}5;\, 0{,}288675)$. La «Y» en gris claro une $G$ con los 3 puntos medios formando las $6$ regiones.
2. **Construcción de los 6 abanicos ($n = 20$ divisiones por lado)**:
   - Cada sección $(P, Q, R)$ divide sus lados en $n = 20$ partes iguales y une, para $t = 0\dots n-2$, la fracción $t/n$ de $PQ$ con $(t+1)/n$ de $QR$ (cíclicamente $QR \to RP$ y $RP \to PQ$).
   - **Conteo exacto medido**: **$57$** cuerdas por abanico ($3\,(n - 1) = 57$, o $60$ incluyendo los $3$ lados de la sección), sumando **$342$** cuerdas en los $6$ abanicos más **$9$** segmentos estructurales ($3$ contorno grande + $3$ triángulo medio + $3$ «Y» central) = **$351$** segmentos totales.
3. **Los 6 huecos negros medidos (sin ajustar al objetivo)**:
   - En cada sección, el recorte exacto por los $57$ semiplanos produce una envolvente parabólica de $18$ vértices cuyas $3$ esquinas definen el triángulo interior del hueco:
     - **3 secciones exteriores** (`superior`, `abajo_izquierda`, `abajo_derecha`): el hueco tiene $3$ esquinas que forman un **triángulo equilátero** ($60^\circ\text{–}60^\circ\text{–}60^\circ$) de lado exacto $L_{\text{hueco}} = \dfrac{L\,(n - 2)}{6\,n} = \mathbf{0{,}150000\,L}$ (con área poligonal $\approx 0{,}015155\,L^2$).
     - **3 secciones centrales** (`centro_arriba`, `centro_abajo_izquierda`, `centro_abajo_derecha`): como cada región central es un triángulo isósceles $30^\circ\text{–}30^\circ\text{–}120^\circ$, la transformación afín que preserva las razones baricéntricas $t/n \to (t+1)/n$ produce un hueco **semejante a su sección** escalado por $\dfrac{n - 2}{3\,n} = \dfrac{3}{10} = 0{,}30$: lados medidos $\mathbf{0{,}086603\,L}$, $\mathbf{0{,}086603\,L}$ y $\mathbf{0{,}150000\,L}$ con ángulos **$30^\circ\text{–}30^\circ\text{–}120^\circ$** (área poligonal $\approx 0{,}005052\,L^2$).

## Arquitectura del proyecto

- [`triangulo.py`](triangulo.py) (`517` líneas): geometría exacta, abanicos *string art* con degradados de color por sección, recorte exacto de semiplanos para medir los 6 huecos negros y reporte de métricas.
- [`audio.py`](audio.py): síntesis aditiva estéreo propia en Python bajo licencia **CC0 1.0 Universal** (`44 100 Hz`, RMS `0,1251`), sincronizada con las 5 fases y panoramizada según la posición de cada sección.
- [`render.py`](render.py): renderizador Matplotlib (`Agg` + `LineCollection`) + Pillow + Pygments + FFmpeg hacia [`video/triangulo-mandala-9x16-v100.mp4`](video/triangulo-mandala-9x16-v100.mp4).
- [`tests/test_triangulo_mandala.py`](tests/test_triangulo_mandala.py): `11` pruebas con `pytest` verificando las 10 exigencias de [`SPEC.md`](SPEC.md), píxeles de color/huecos negros y docstrings en español.
- [`texto-publicacion.md`](texto-publicacion.md): borrador del texto de publicación en español con las mediciones verificadas y el enlace al reel original.

## Parámetros del vídeo final

- **Archivo**: `video/triangulo-mandala-9x16-v100.mp4` (`8 063 631` bytes, `7,7 MiB`)
- **Formato**: `1080 × 1920` (9:16), `30 fps`, `1 350` fotogramas, `45,000000 s`, H.264 + AAC estéreo `44 100 Hz` (`CC0 1.0`, RMS `0,1251`).
- **Fases**:
  - `0,0 – 12,0 s`: desplazamiento por todo `triangulo.py` (`517` líneas reales).
  - `12,0 – 14,0 s`: triángulo grande equilátero, puntos medios, 4 triángulos de lado $L/2$ y división «Y» desde $G$.
  - `14,0 – 38,0 s`: los 6 abanicos en orden (`4,0 s` cada uno) mostrando divisiones $n = 20$, regla $t/n \to (t+1)/n$ y hueco negro resultante.
  - `38,0 – 42,0 s`: mandala completo con números medidos en pantalla.
  - `42,0 – 45,0 s`: resultados medidos y tarjeta de suscripción exclusiva (`@reoxlab` · «Ciencia y tecnología sin humo»).

## Reproducción y verificación

```bash
python3 triangulo.py
MPLCONFIGDIR=/tmp/mandala-mpl python3 render.py
MPLCONFIGDIR=/tmp/mandala-mpl python3 -m pytest -v
```

- **Resultado de pytest**: `11/11` pruebas aprobadas (`8,73 s`).
- **MD5 de `video/triangulo-mandala-9x16-v100.mp4`**: `6e04ab0dec80a0461e933866e14904e0`.
