# Texto de publicación sugerido · triangulo-mandala (Reox Lab)

Un triángulo equilátero grande dividido por sus puntos medios en cuatro triángulos de lado mitad $L/2$, el invertido central partido en «Y» desde su centroide hasta sus tres vértices, y cada una de las seis regiones tejida con cuerdas rectas (*string art*) que forman un hueco triangular negro en su centro.

La regla de construcción de cada abanico en Python (`n = 20` divisiones por lado):

$$\text{Cuerda } t \in \{0,\dots,n-2\}: \quad P + \frac{t}{n}(Q - P) \;\longrightarrow\; Q + \frac{t+1}{n}(R - Q)$$

repetida cíclicamente en los tres pares de lados ($PQ \to QR \to RP$).

En nuestra simulación medida en Python (`L = 1`, `n = 20`):
- **Triángulo grande y 4 subtriángulos**: lados exactos $L = 1$ y $L/2 = 0{,}5$, ángulos de **$60^\circ$** en todos ellos (tolerancia $< 10^{-9}$).
- **Puntos medios y centroide**: $M_{AB} = (0{,}25;\, 0{,}433013)$, $M_{AC} = (0{,}75;\, 0{,}433013)$, $M_{BC} = (0{,}5;\, 0)$ y centroide central $G = (0{,}5;\, 0{,}288675)$.
- **Conteo exacto de líneas**: **$57$** cuerdas por abanico ($3\,(n-1) = 3 \times 19$, o $60$ contando los $3$ lados de su sección), totalizando **$342$** cuerdas en los $6$ abanicos más **$9$** segmentos estructurales ($351$ segmentos totales).
- **Los 6 huecos negros medidos**:
  - En las **$3$ secciones exteriores equiláteras** (superior, abajo-izquierda y abajo-derecha), las esquinas de la envolvente parabólica forman un **triángulo equilátero** ($60^\circ\text{–}60^\circ\text{–}60^\circ$) de lado exacto $L_{\text{hueco}} = \dfrac{L\,(n - 2)}{6\,n} = \dfrac{3}{20}\,L = \mathbf{0{,}150000\,L}$ (que tiende a $L/6$ cuando $n \to \infty$).
  - En las **$3$ secciones centrales** ($30^\circ\text{–}30^\circ\text{–}120^\circ$), por invariancia afín de las razones $t/n \to (t+1)/n$, cada hueco hereda la forma de su sección escalada por $(n-2)/(3n) = 3/10$: lados $0{,}086603\,L$, $0{,}086603\,L$ y $0{,}150000\,L$ con ángulos $30^\circ\text{–}30^\circ\text{–}120^\circ$.

Simulado íntegramente en Python (`triangulo.py` + `render.py` con Matplotlib/Pillow/FFmpeg) y música propia sintetizada en Python bajo dominio público (CC0 1.0).

Inspirado en Codematrixvishal («Triangle Mandala»): https://www.facebook.com/reel/3145776042259738/

Reox Lab · @reoxlab

#ReoxLab #Python #Matematicas #Geometria #StringArt #Mandala #CienciaSinHumo
