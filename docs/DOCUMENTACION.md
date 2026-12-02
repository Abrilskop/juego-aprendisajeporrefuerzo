# Batalla de las Gemas — Documentación técnica

Juego de estrategia por turnos en Python/tkinter donde **una persona compite contra dos inteligencias artificiales que aprenden por refuerzo**: KIRA (Q-learning) y ZED (SARSA). Nació como un ejercicio de grilla 4×4 para un curso de Aprendizaje por Refuerzo y creció hasta ser una campaña de 5 niveles.

---

## 1. Resumen

| Tema | Detalle |
|---|---|
| Lenguaje / librerías | Python 3.13, solo biblioteca estándar (tkinter, json, winsound, ctypes). Cero dependencias externas |
| Plataforma | Windows (el audio usa `winsound` y MCI; sin Windows el juego corre en silencio) |
| Partes | (1) Grilla 4×4 manual · (2) Agente Q-learning tabular · (3) Duelo contra 1 IA · (4) **Batalla de las Gemas**: tú vs 2 IA en 5 niveles |
| Algoritmos de RL | Q-learning tabular, Q-learning con aproximación lineal, SARSA con aproximación lineal, *reward shaping* por potencial |
| Dificultad | No es un número mágico: es **cuánto entrenó la IA** (5, 400 o 2000 partidas) |

### Cómo ejecutarlo

```powershell
cd d:\juego-aprendisajeporrefuerzo
python batalla.py          # el juego principal (campaña, dojo, música)
python entrenar.py         # un agente aprende una grilla NxM en vivo
python duelo.py            # tú contra una IA de tabla Q
python juego.py            # la grilla 4x4 manual original
python entrenar_cerebros.py  # reentrena Kira y Zed (genera arena/cerebros.json)
python generar_audio.py      # regenera música y efectos
```

Controles de la Batalla: flechas o WASD mueven · Mayús+flecha o J salta · Espacio gira · E espera · P pausa · M silencia · clic sobre una casilla también mueve.

---

## 2. Objetivo y alcance

1. **Didáctico:** mostrar, con código legible, cómo un agente pasa de no saber nada a jugar bien usando solo recompensas.
2. **Jugable:** que el aprendizaje se *vea*: el panel "Qué pasó" y el recuadro de la mente de la IA explican cada decisión; el *Dojo* muestra el entrenamiento en vivo.
3. **Honesto:** las afirmaciones sobre qué algoritmo es mejor se basan en mediciones, no en la teoría esperada (ver §9).

---

## 3. Estructura del proyecto

```
juego-aprendisajeporrefuerzo/
├─ entorno.py          Reglas de la grilla clásica (sin gráficos)
├─ agente.py           AgenteQ: Q-learning con tabla
├─ juego.py            Grilla 4x4 manual (tkinter)
├─ dibujos.py          Dibujos compartidos: selva, cristal, personaje
├─ entrenar.py         Pantalla de entrenamiento en vivo de la grilla
├─ duelo.py            Tú contra una IA de tabla Q
├─ batalla.py          Punto de entrada de la Batalla de las Gemas
├─ entrenar_cerebros.py  Entrena a Kira y Zed sin ventana
├─ generar_audio.py    Genera los .wav
├─ arena/
│  ├─ mundo.py         Reglas de la Batalla (sin gráficos)
│  ├─ ia.py            Aprendizaje por refuerzo de la Batalla
│  ├─ graficos.py      Dibujo de fichas, objetos, efectos y temas
│  ├─ app.py           Interfaz: menú, partida, dojo
│  ├─ sonido.py        Reproducción de audio
│  ├─ audio_gen.py     Síntesis de música y efectos
│  └─ cerebros.json    Pesos aprendidos (Fácil/Normal/Difícil)
└─ docs/               Esta documentación y la presentación
```

**Principio de diseño central: reglas separadas de la pantalla.** `entorno.py` y `arena/mundo.py` no importan tkinter. Por eso la IA puede entrenarse "a ciegas" a miles de partidas por minuto y la misma lógica sirve para el juego, los tests y el entrenamiento.

| Archivo | Líneas aprox. | Responsabilidad |
|---|---|---|
| `entorno.py` | 150 | `EntornoGrilla`: `paso()`, `reiniciar()`, BFS de validación |
| `agente.py` | 145 | `AgenteQ`, ε-greedy, `ruta_aprendida()` |
| `arena/mundo.py` | 350 | `Mundo`, `Competidor`, generación del mapa, turnos y combate |
| `arena/ia.py` | 320 | `Vista`, `AgenteArena`, `Maniqui`, `Entrenamiento` |
| `arena/graficos.py` | 260 | Figuras vectoriales con Canvas |
| `arena/app.py` | 1130 | `Menu`, `Partida`, `Dojo`, `Aplicacion` |
| `arena/audio_gen.py` | 270 | Osciladores, percusión y secuenciador |

---

## 4. Parte 1 y 2 — La grilla clásica y el agente tabular

### 4.1 El entorno (MDP)

* Grilla 4×4, inicio (1,1), meta (4,4). Obstáculos ocultos en (2,2) y (3,3).
* Recompensas en monedas: **−1 por paso, −50 obstáculo, +100 meta**. Se empieza con 50 monedas; el contador **nunca baja de 0** y se reinicia en cada fase.
* Es un proceso de decisión de Markov: estado = casilla, acciones = 4 direcciones, recompensas como arriba, episodio termina en meta, caída o sin monedas.

### 4.2 Q-learning tabular (`agente.py`)

La tabla `Q[estado][acción]` guarda cuánto se espera ganar. Tras cada paso:

```
Q(s,a) ← Q(s,a) + α · [ r + γ · max_a' Q(s',a') − Q(s,a) ]
```

Esa es la línea 83-89 de `agente.py`. Parámetros: α = 0.5, γ = 0.99, ε baja linealmente de 0.40 a 0.02 durante el 80 % del entrenamiento.

Decisiones de implementación con su porqué:

| Decisión | Razón |
|---|---|
| Valores iniciales en 0 ("optimismo") | Cada paso resta, así que 0 es mejor que lo real: empuja a probar acciones nuevas |
| En meta o caída no se suma γ·max Q(s') | Son estados terminales: no hay futuro |
| Quedarse sin monedas sí suma futuro | Solo corta el episodio; la casilla sigue teniendo valor |
| `ruta_aprendida()` exige valores positivos a lo largo de la ruta | Un valor positivo solo aparece si la recompensa de la meta *llegó* hasta esa jugada; así no se celebra una llegada por suerte |
| Episodios sugeridos `max(500, 50·columnas·filas)` | Escala con el tamaño del mapa |

**Verificación:** contra un BFS (camino más corto exacto), el agente halló la ruta óptima en **100/100** corridas 4×4 y en **30/30** mapas aleatorios de hasta 10×10.

### 4.3 Pantallas

* `entrenar.py`: pide el tamaño de la grilla, entrena mostrando tablero en vivo, mapa del "cerebro" (mejor acción por casilla), registro, gráfica de recompensa y animación de la mejor ruta.
* `duelo.py`: tú juegas la grilla mientras una IA entrena; gana quien llegue con más monedas.

---

## 5. Parte 3 — La Batalla de las Gemas: reglas

Tres competidores (TÚ, KIRA, ZED) en un mapa cuadrado aleatorio, por turnos. Hay que **tomar una llave (+15) y llevarla al cristal central (+100)**, lo que termina el nivel. Gana la campaña quien sume más monedas en 5 niveles.

### 5.1 Niveles

| # | Nombre | Tamaño | Rocas | Trampas | Frutas | Cajas | Máscaras | Llaves | Rondas |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Playa Naranja | 7×7 | 4 | 4 | 8 | 3 | 1 | 2 | 40 |
| 2 | Selva Perdida | 9×9 | 9 | 8 | 11 | 4 | 2 | 2 | 50 |
| 3 | Templo Antiguo | 9×9 | 14 | 11 | 11 | 6 | 2 | 2 | 55 |
| 4 | Cueva Volcánica | 11×11 | 18 | 17 | 15 | 7 | 3 | 2 | 65 |
| 5 | Fortaleza Final | 11×11 | 22 | 22 | 16 | 8 | 3 | 1 | 75 |

### 5.2 Economía de monedas

| Acción / evento | Monedas |
|---|---|
| Mover | −1 |
| Saltar (2 casillas, pasa sobre rocas y trampas) | −3 |
| Girar (ataque) | −2 |
| Esperar | −1 |
| Fruta | +10 |
| Caja | +20 |
| Llave | +15 |
| Cristal | +100 |
| Trampa | −50, pierdes la llave y vuelves a tu salida |
| Golpe con giro | robas hasta 15 a la víctima, que pierde un turno |

* **Máscara:** absorbe una trampa o un golpe.
* **Recarga:** giro y salto necesitan 3 turnos propios para volver a usarse.
* **Robo de llave:** si golpeas a quien la lleva, es tuya. Si ya tienes una, la del rival vuelve al mapa.
* **Trampas ocultas** hasta que alguien cae: entonces se *revelan* para todos.
* Cada 6 rondas brotan 2 frutas nuevas. Si se agotan las rondas, gana quien tenga más monedas.
* Desempate: `clasificacion()` ordena por monedas y da ventaja a quien capturó el cristal.

### 5.3 Equidad y validez del mapa

* Los tres arrancan en esquinas **a la misma distancia del cristal**.
* No se colocan rocas ni trampas pegadas a las salidas.
* `_generar()` repite el sorteo hasta que **todos puedan llegar al cristal sin pisar trampa** (comprobado con BFS). El orden del primer turno rota entre partidas.

---

## 6. La inteligencia artificial de la Batalla (`arena/ia.py`)

### 6.1 Por qué no basta una tabla

Con 3 jugadores, mapas aleatorios de hasta 11×11, objetos, trampas ocultas y combate, el número de estados es inmanejable y **ningún estado se repite** entre partidas. Una tabla no generaliza. La solución es la **aproximación lineal de la función de valor**:

```
Q(s,a) = w₁·f₁(s,a) + w₂·f₂(s,a) + … + w₁₇·f₁₇(s,a)
```

La IA no memoriza situaciones: aprende **cuánto vale cada idea** ("tomar el cristal", "pisar trampa", "robar la llave"), y eso sirve en cualquier mapa.

### 6.2 Las 17 características

| Grupo | Características |
|---|---|
| Base | `sesgo` |
| Botín | `fruta`, `caja`, `llave`, `mascara`, `cristal` |
| Navegación | `objetivo` (acercarse a llave o cristal), `botin` (acercarse a monedas) |
| Riesgo | `trampa` (conocida), `riesgo` (casilla desconocida), `peligro`, `peligro_llave` |
| Combate | `golpe`, `robo`, `aire` (girar sin acertar) |
| Estilo | `esperar`, `salto` |

Todas están normalizadas a ≈[−1, 1]. Las distancias (`objetivo`, `botin`) usan **BFS** sobre lo que el agente *conoce*: las trampas ocultas no cuentan, así que la IA **no hace trampa viendo lo que tú no ves** (`Vista`).

### 6.3 Regla de aprendizaje

Por cada jugada, antes de elegir la siguiente:

```
r      = recompensa/100 + PESO_GUIA · (γ·Φ(s') − Φ(s))
error  = r + γ·Q_siguiente − Q(s,a)        (recortado a ±2)
w      = w + α · error · f(s,a)
```

Fin de nivel: se aplica una última lección con +0.5 si ganó o −0.3 si perdió.

| Parámetro | Valor | Significado |
|---|---|---|
| γ | 0.90 | Peso del futuro |
| α | 0.03 → 0.005 | Velocidad de corrección (baja con la experiencia) |
| ε | 0.35 → 0.05 | Exploración durante el entrenamiento |
| `PESO_GUIA` | 0.30 | Fuerza de la guía de potencial |

### 6.4 *Reward shaping* por potencial

Las recompensas del juego son escasas (el cristal llega tras muchos pasos). Se añade una guía Φ(s) = (tiene llave) + 1 − distancia/máx. Es la forma **basada en potencial** (Ng, Harada & Russell, 1999), que **no cambia cuál es la política óptima**, solo acelera el aprendizaje.

### 6.5 Q-learning vs SARSA: la única diferencia

```
KIRA  (Q-learning, off-policy):  Q_siguiente = max_a' Q(s',a')     ← la mejor jugada posible
ZED   (SARSA,      on-policy):   Q_siguiente = Q(s',a'_real)       ← la jugada que de verdad hará
```

Q-learning aprende el valor de jugar *óptimamente*; SARSA aprende el valor de la política *que realmente sigue*, exploración incluida. En teoría SARSA es más prudente cerca de peligros. En esta Batalla **la teoría no se cumplió de forma apreciable** (ver §9): la exploración es baja y el entorno es estocástico, así que los dos convergen a pesos casi iguales.

### 6.6 Dificultad = experiencia

`entrenar_cerebros.py` entrena a las dos IA contra el maniquí y entre sí (semilla 4) y guarda *checkpoints*:

| Dificultad | Partidas de experiencia | Exploración al jugar |
|---|---|---|
| Fácil | 5 | 15 % |
| Normal | 400 | 6 % |
| Difícil | 2000 | 1 % |

Mientras juegas, la IA sigue aprendiendo con α = 0.005. Un *checkpoint* se eligió después de comprobar que Normal resultaba más débil que Fácil con otra semilla; se reentrenó hasta obtener una progresión coherente.

### 6.7 El maniquí

`Maniqui` es un rival de **reglas fijas** (pesos escritos a mano, 25 % de descuido). **No aprende.** Sirve como vara de medir: si Kira y Zed le ganan cada vez más, es que aprendieron algo.

### 6.8 Pesos aprendidos (Difícil, 2000 partidas)

| Característica | Kira (Q) | Zed (SARSA) |
|---|---|---|
| Tomar el cristal | **+1.39** | **+1.51** |
| Tomar la llave | +0.47 | +0.47 |
| Robar la llave | +0.44 | +0.38 |
| Romper cajas | +0.37 | +0.35 |
| Comer fruta | +0.22 | +0.23 |
| Golpear a un rival | +0.19 | +0.20 |
| Pisar trampa conocida | **−0.41** | **−0.42** |
| Quedar expuesto con llave | −0.23 | −0.25 |
| Quedar junto a un rival | −0.12 | −0.15 |

Los pesos son **interpretables**: el cristal vale ~3× la llave, las trampas se evitan, tener la llave cerca de un rival es peligroso. Nadie programó esas prioridades: salieron solo de las recompensas.

---

## 7. Interfaz y rendimiento (`arena/app.py`, `arena/graficos.py`)

### 7.1 Estructura de pantallas

`Aplicacion` → `Menu` (elige dificultad, nombre, Dojo) → `Partida` (campaña) o `Dojo` (entrenamiento en vivo). Cada una hereda de `Pantalla`, que gestiona los temporizadores.

* **Panel "Qué pasó":** registro de los sucesos de cada ronda.
* **Mente de la IA:** las 3 mejores jugadas con su valor Q y *las 3 características que más pesaron* (`motivos`). Es la explicabilidad visible del RL.
* **Dojo:** gráfica de % de victorias de maniquí/Kira/Zed, barras de pesos y botón "guardar como Mi entrenamiento" (`cerebros_propios.json`, ignorado por git).

### 7.2 Por qué iba lento y cómo se arregló

El primer diseño borraba y redibujaba todo el Canvas en cada cuadro: ~12 fps y ~2 s por turno de IA. Medimos el coste real de pintado y se rehízo con **modo retenido**:

| Técnica | Efecto |
|---|---|
| Fondo "horneado" en una `PhotoImage` | El tablero estático se dibuja una vez |
| Figuras móviles con `canvas.move` | No se recrean, solo se desplazan |
| Un único *bbox* sucio | Tk repinta solo la región que cambió |
| `fijar()` con caché de `itemconfigure` | No se reescribe lo que no cambió |
| Animaciones lentas cada 4.º cuadro | Las idle no consumen cada frame |
| Lógica con acumulador de tiempo | La velocidad del juego no depende de los fps |
| Sin *stipple* | Evita el modo lento de Tk con transparencias |
| Cuadro de ~16 ms | La resolución del temporizador de Windows |

Resultado medido: **~40 fps** y **~0.4 s por turno de IA** (dibujo de cuadro: 1.7 ms, 276 figuras).

---

## 8. Audio (`arena/audio_gen.py`, `arena/sonido.py`)

No se usó música ajena: **todo se sintetiza por código** y se escribe a `.wav`.

* Osciladores de onda cuadrada, de pulso, triangular y "marimba"; percusión con ruido.
* Dos canciones originales ("menu" y "batalla") y 10 efectos.
* `Sonido` reproduce la música en bucle con `winsound` (SND_LOOP) y los efectos con **MCI** (alias), para que suenen a la vez. Se genera en segundo plano la primera vez, sin congelar la ventana. Si no es Windows o falla, el juego sigue mudo. `M` alterna el sonido.

---

## 9. Pruebas y resultados

| Prueba | Resultado |
|---|---|
| Invariantes de las reglas en **3000 partidas aleatorias** | Sin violaciones (monedas ≥ 0, mapas resolubles, etc.) |
| Campañas completas, 3 dificultades, humano e IA-vs-IA | Terminan sin errores |
| Grilla clásica vs BFS | Ruta óptima 100/100 (4×4) y 30/30 (hasta 10×10) |
| IA vs maniquí (victorias del maniquí) | 50 % (Fácil) → 35 % (Normal) → **19 %** (Difícil): la IA aprende |
| Kira (Q) vs Zed (SARSA), 5 semillas | 38 % vs 40 %: **empate práctico** |
| Capturas de pantalla | Verificación visual con SVG renderizado en Edge sin ventana |

**Conclusión sobre el algoritmo:** no hay un ganador estadístico. Q-learning y SARSA producen pesos casi idénticos. Una explicación probable (no comprobada con un experimento aparte) es que la exploración residual es baja y las trampas se *revelan* a todos, lo que reduce el riesgo que SARSA suele manejar mejor. Las diferencias clásicas aparecen con castigos irreversibles y mucha exploración (el "borde del acantilado"), algo que valdría la pena probar.

Hubo una corrección de honestidad: una versión inicial del texto describía a Kira como "atrevida" y a Zed como "prudente"; las mediciones lo contradijeron y se reescribió de forma neutral.

---

## 10. Decisiones de diseño y errores superados

| Problema | Solución |
|---|---|
| Ventanas y capturas que se colgaban (PrintWindow/alpha) | Ventanas ocultas + SVG→Edge headless |
| Textos del HUD superpuestos según DPI | Tamaños de fuente en píxeles (negativos en tkinter) |
| "Normal" más débil que "Fácil" | Reentrenar con semilla fija y elegir *checkpoints* |
| Juego lento (12 fps) | Refactor a modo retenido (§7.2) |
| Error de consola por Unicode | `PYTHONIOENCODING=utf-8` |

Convenciones: Git con *commits* convencionales en español (`feat`, `fix`, `chore`, `docs`), rama por funcionalidad.

---

## 11. Limitaciones y mejoras

**Limitaciones:** 17 características hechas a mano (no aprende su propia representación); solo Windows para audio; las IA no modelan al jugador humano; no hay guardado de progreso de campaña.

**Mejoras posibles:**

1. **Red neuronal (DQN)** o *actor-critic* en lugar de pesos lineales, con características aprendidas.
2. **Aprendizaje multiagente real** (self-play con pares de política).
3. **Estimar al rival:** que la IA recuerde si el humano roba o evita trampas.
4. Guardado de campaña y tabla de récords.
5. Más mecánicas (poderes, terreno cambiante) y arte con sprites.
6. Multijugador local y modo espectador IA-vs-IA.
7. Audio multiplataforma y empaquetado `.exe` con PyInstaller.
8. Suite de pruebas automatizada con `pytest` en CI (hoy los tests están fuera del repo).

---

## 12. Glosario

| Término | Significado |
|---|---|
| Agente / Entorno | Quien decide / el mundo que responde con estados y recompensas |
| Política | Regla que elige la acción en cada estado |
| Q(s,a) | Ganancia futura esperada de hacer *a* en *s* |
| γ (gamma) | Cuánto valen las recompensas futuras |
| α (alfa) | Tamaño del paso de aprendizaje |
| ε-greedy | Con prob. ε explorar al azar, si no elegir lo mejor |
| On-policy / Off-policy | Aprender de lo que se hace / de lo que se haría óptimamente |
| Aproximación lineal | Q como suma ponderada de características |
| Reward shaping | Recompensa extra de guía; por potencial no cambia la política óptima |
| BFS | Búsqueda en anchura: camino más corto en una grilla |

## 13. Referencias

* Sutton, R. & Barto, A. (2018). *Reinforcement Learning: An Introduction* (2.ª ed.). MIT Press — Q-learning (cap. 6.5), SARSA (6.4), aproximación lineal (cap. 9).
* Watkins, C. (1989). *Learning from Delayed Rewards*. Tesis, Univ. de Cambridge — Q-learning.
* Rummery, G. & Niranjan, M. (1994). *On-line Q-learning using connectionist systems* — SARSA.
* Ng, A., Harada, D. & Russell, S. (1999). *Policy invariance under reward transformations*. ICML — *shaping* por potencial.
