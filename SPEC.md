# SPEC — triangulo-mandala v1.0.0 (Reox Lab)

## Objetivo

Replicar en Python el «Triangle Mandala» de Codematrixvishal (reel de
Facebook 3145776042259738, 6 dic 2026, 19 s) y mejorarlo con la
matemática en pantalla: un triángulo equilátero grande dividido en 4
triángulos de lado mitad, el central subdividido en 3, y cada una de
las 6 secciones llenada con un abanico de cuerdas (string art) que
deja un hueco triangular negro en su centro.

## Lo que muestra el original (verificado 2026-12-07 13:48–13:55 CST)

- Reel vertical 9:16, fondo negro, en bucle, 19 s. Título «Triangle
  Mandala» arriba, en serif, multicolor por letra.
- Desde el primer fotograma ya está dibujado el triángulo grande,
  equilátero, de contorno blanco, vértice arriba y base abajo.
  Está dividido uniendo los puntos medios de los lados: quedan 4
  triángulos equiláteros congruentes de lado mitad — 3 verticales en
  los vértices (arriba, abajo-izquierda, abajo-derecha) y 1 invertido
  en el centro. El invertido central está dividido por una «Y»
  desde su centroide hasta sus 3 vértices. Son 6 regiones en total.
- Cada sección se llena con un abanico de líneas rectas tipo string
  art que, al unir puntos desplazados de lado a lado, deja un pequeño
  triángulo negro en el centro de cada sección, con el borde del
  color de su abanico. Son 6 abanicos y 6 huecos triangulares negros.
- Orden de dibujo: superior (cian/azul) → abajo-izquierda
  (amarillo-naranja) → abajo-derecha (verde-turquesa-cian) → parte
  superior del triángulo central invertido (rosa/magenta y cian) →
  dos partes inferiores del centro (amarillo-verde-naranja y
  azul-rosa-naranja). Las dos primeras secciones ya están completas
  a los 0:04; los tiempos de las tres últimas fases son aproximados
  (~0:11–0:19), inferidos por el orden del bucle.
- Colores por sección (aproximaciones visuales, no valores publicados
  por el autor): superior cian/turquesa #00C8E8 a azul; abajo-izquierda
  amarillo #FFD400 a naranja #FF7A00 y rojo-naranja; abajo-derecha
  verde a turquesa/cian; centro-arriba rosa/magenta y cian;
  centro-abajo-izquierda amarillo, verde y naranja;
  centro-abajo-derecha azul, rosa y naranja. Contornos blancos para
  el triángulo grande y las divisiones principales, gris claro para
  la «Y» central; fondo negro puro; líneas de color de grosor fino
  (~2 px en pantalla).
- En pantalla SOLO aparece «Triangle Mandala»: ninguna fórmula,
  número, eje ni etiqueta en ningún fotograma. El pie tampoco trae
  cifras: solo la descripción en inglés y 5 hashtags.
- Audio no identificable: Facebook no muestra título ni artista y
  el creador no subió transcripción. No inventar ninguna canción.
- Interacciones al verificarlo: 50 reacciones, 0 comentarios,
  3 compartidos, 4,8 mil reproducciones.

## Qué debe construir (nuestra versión)

Vídeo de 45,0 s, 1080×1920, 30 fps, con audio (música propia CC0 1.0,
nunca la del original). Panel con el código Python COMPLETO con
desplazamiento por todo el archivo fuente real al inicio. Logo v2 de
circuito dorado visible en la cabecera. «Simulado con Python» abajo
en todos los fotogramas. Tarjeta de suscripción solo al final
(«Ciencia y tecnología sin humo» + @reoxlab). Todo en español y
sistema métrico. Toda función comentada en español. La simulación
llena el cuadro 9:16.

### Geometría (medida, no dibujada a ojo)

- Triángulo grande equilátero de lado L, altura L·√3/2, ángulos de
  60°. En coordenadas unitarias: A=(0,5; 0,866) arriba, B=(0; 0)
  abajo-izquierda, C=(1; 0) abajo-derecha. Contorno blanco.
- Puntos medios: M_AB, M_AC y M_BC (este último es (0,5; 0)). Al
  unirlos se forman los 4 triángulos de lado L/2. El invertido
  central tiene por vértices esos 3 puntos medios; su centroide es
  el promedio de ellos y las líneas centroide→vértice lo dividen
  en las 3 regiones centrales.
- Cada sección es un triángulo con vértices (P, Q, R). El abanico
  se construye dividiendo cada lado en n = 20 partes iguales y
  uniendo, para t = 0..n−2, el punto en la fracción t/n del lado
  PQ con el punto en la fracción (t+1)/n del lado QR, y así
  cíclicamente (QR→RP, RP→PQ). El hueco negro central es el
  triángulo interior que queda sin cerrar. El degradado de color
  avanza con t a lo largo del abanico.
- Colores por sección (los del original): superior cian #00C8E8 →
  azul; abajo-izquierda amarillo #FFD400 → naranja #FF7A00 →
  rojo-naranja; abajo-derecha verde → turquesa → cian;
  centro-arriba rosa/magenta → cian; centro-abajo-izquierda
  amarillo → verde → naranja; centro-abajo-derecha azul → rosa →
  naranja. Contornos blancos, «Y» gris claro, fondo negro.

### Fases del vídeo

- 0–12 s: panel de código completo (`triangulo.py`), con
  desplazamiento por todo el archivo fuente real.
- 12–14 s: triángulo grande, puntos medios y los 4 triángulos de
  lado L/2, con las medidas en pantalla (L, L/2, 60°).
- 14–38 s: los 6 abanicos se dibujan en orden (superior,
  abajo-izquierda, abajo-derecha, centro-arriba,
  centro-abajo-izquierda, centro-abajo-derecha), mostrando en cada
  uno la regla de construcción (puntos de división y el
  desplazamiento t → t+1) y su hueco negro resultante.
- 38–42 s: mandala completo con los números medidos en pantalla.
- 42–45 s: resultados medidos y tarjeta de suscripción.

### Números medidos que el vídeo debe comprobar

- 4 triángulos pequeños de lado exactamente L/2, ángulos de 60° en
  todos ellos (tolerancia 1e-9).
- 6 secciones (3 exteriores + 3 centrales) y 6 abanicos.
- 6 huecos triangulares negros, uno por sección; el hueco de cada
  sección es un triángulo equilátero (medir sus 3 lados y sus 3
  ángulos, y reportar el lado del hueco en función de L y n).
- n = 20 divisiones por lado en cada sección.
- Conteo de líneas dibujadas por abanico: reportar el número exacto
  medido (3·(n−1) segmentos por abanico más los 3 lados del
  triángulo de la sección, o el conteo que dé la construcción
  implementada, sin ajustar al objetivo).
- Coordenadas medidas de los puntos medios y del centroide del
  triángulo central invertido.
- Crédito en pantalla y en el texto: inspirado en Codematrixvishal,
  con el enlace al reel original.

## Tests (pytest, en verde)

1. El triángulo grande es equilátero: 3 lados iguales y 3 ángulos
   de 60° (tolerancia 1e-9).
2. Los 4 triángulos pequeños tienen lado L/2 y ángulos de 60°.
3. El triángulo central invertido tiene por vértices los 3 puntos
   medios y su centroide es el promedio de ellos.
4. Hay exactamente 6 secciones y 6 abanicos.
5. Cada abanico tiene n = 20 divisiones por lado y el conteo de
   líneas medido coincide con la construcción implementada.
6. Hay exactamente 6 huecos negros, cada uno un triángulo
   equilátero (lados y ángulos medidos).
7. Los colores de cada abanico coinciden con los del original por
   sección.
8. El vídeo es 45,0 s, 1080×1920, con audio real.
9. El logo v2 y «Simulado con Python» están presentes por píxeles
   en los fotogramas de verificación.
10. La tarjeta de suscripción aparece solo en los últimos 3 s.

## Entrega

- Vídeo en `video/triangulo-mandala-9x16-v100.mp4`.
- `README.md`, `texto-publicacion.md`, `requirements.txt`.
- Commit en `dev` y push a `origin/dev`; informe con HEAD, tests,
  md5 del vídeo y números medidos.
- Repo Gitea: https://git.reoxlab.com/fpena/triangulo-mandala
  (privado, rama `dev`). Origen: Codematrixvishal,
  https://www.facebook.com/reel/3145776042259738/
