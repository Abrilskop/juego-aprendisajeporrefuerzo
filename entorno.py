"""Reglas de la grilla (sin nada gráfico).

Este módulo es el "entorno": lo usan el juego manual (juego.py) y el
entrenamiento con aprendizaje por refuerzo (entrenar.py).

Coordenadas (x, y): x = columna, y = fila. (1,1) está abajo a la izquierda.
"""

import random
from collections import deque

# Configuración clásica de 4x4
TAMANO = 4
INICIO = (1, 1)                          # estado inicial s0
META = (4, 4)
OBSTACULOS = frozenset({(2, 2), (3, 3)})  # ocultos para quien juega

MONEDAS_INICIALES = 50
COSTO_PASO = -1
PENALIZACION_OBSTACULO = -50
RECOMPENSA_META = 100

# acción -> (cambio en x, cambio en y)
ACCIONES = {
    "arriba": (0, 1),       # adelante
    "abajo": (0, -1),       # atrás
    "izquierda": (-1, 0),
    "derecha": (1, 0),
}


class EntornoGrilla:
    def __init__(self, columnas=TAMANO, filas=TAMANO, obstaculos=OBSTACULOS,
                 monedas_iniciales=MONEDAS_INICIALES):
        self.columnas = columnas
        self.filas = filas
        self.inicio = INICIO
        self.meta = (columnas, filas)
        self.obstaculos = frozenset(obstaculos)
        self.monedas_iniciales = monedas_iniciales

        for casilla in self.obstaculos:
            if not self.dentro(casilla):
                raise ValueError(
                    f"El obstáculo {casilla[0]},{casilla[1]} está fuera de la grilla.")
            if casilla in (self.inicio, self.meta):
                raise ValueError("No puede haber obstáculos en el inicio ni en la meta.")

        self.fase = 0
        self.reiniciar()

    def dentro(self, casilla):
        x, y = casilla
        return 1 <= x <= self.columnas and 1 <= y <= self.filas

    def reiniciar(self):
        """Empieza una fase nueva y devuelve el estado inicial s0."""
        self.fase += 1
        self.estado = self.inicio
        self.monedas = self.monedas_iniciales
        self.pasos = 0
        self.recompensa_total = 0
        self.terminado = False
        self.resultado = None  # "meta", "caida" o "sin_monedas"
        return self.estado

    def paso(self, accion):
        """Ejecuta una acción y devuelve (estado, recompensa, terminado, info).

        La recompensa es el valor real (puede ser negativa) y es la que usa
        el aprendizaje por refuerzo. El contador de monedas nunca baja de 0.
        """
        if self.terminado:
            raise RuntimeError("La fase terminó: llama a reiniciar().")
        if accion not in ACCIONES:
            raise ValueError(f"Acción desconocida: {accion!r}")

        dx, dy = ACCIONES[accion]
        destino = (self.estado[0] + dx, self.estado[1] + dy)
        choco_pared = not self.dentro(destino)
        if not choco_pared:
            self.estado = destino

        recompensa = COSTO_PASO  # chocar con la pared también cuesta un paso
        if self.estado in self.obstaculos:
            recompensa += PENALIZACION_OBSTACULO
            self.resultado = "caida"
        elif self.estado == self.meta:
            recompensa += RECOMPENSA_META
            self.resultado = "meta"

        self.pasos += 1
        self.recompensa_total += recompensa
        self.monedas = max(0, self.monedas + recompensa)

        if self.resultado is None and self.monedas == 0:
            self.resultado = "sin_monedas"
        self.terminado = self.resultado is not None

        info = {"choco_pared": choco_pared, "resultado": self.resultado}
        return self.estado, recompensa, self.terminado, info

    def ruta_mas_corta(self):
        """Ruta mínima real (búsqueda en anchura) o None si no hay camino.

        El agente NO la usa para aprender: solo sirve para validar mapas y
        comprobar al final si la ruta aprendida es óptima.
        """
        previo = {self.inicio: None}
        cola = deque([self.inicio])
        while cola:
            casilla = cola.popleft()
            if casilla == self.meta:
                ruta = []
                while casilla is not None:
                    ruta.append(casilla)
                    casilla = previo[casilla]
                return ruta[::-1]
            for dx, dy in ACCIONES.values():
                vecino = (casilla[0] + dx, casilla[1] + dy)
                if (self.dentro(vecino) and vecino not in self.obstaculos
                        and vecino not in previo):
                    previo[vecino] = casilla
                    cola.append(vecino)
        return None

    def se_puede_ganar(self):
        """Hay un camino y alcanzan las monedas para recorrerlo."""
        ruta = self.ruta_mas_corta()
        return ruta is not None and len(ruta) - 1 <= self.monedas_iniciales


def generar_obstaculos(columnas, filas, cantidad,
                       monedas=MONEDAS_INICIALES, azar=None):
    """Coloca obstáculos al azar dejando siempre un camino a la meta."""
    azar = azar or random.Random()
    libres = [(x, y) for x in range(1, columnas + 1)
              for y in range(1, filas + 1)
              if (x, y) not in (INICIO, (columnas, filas))]
    if not 0 <= cantidad <= len(libres):
        raise ValueError(
            f"La cantidad de obstáculos debe estar entre 0 y {len(libres)}.")
    for _ in range(2000):
        obstaculos = frozenset(azar.sample(libres, cantidad))
        if EntornoGrilla(columnas, filas, obstaculos, monedas).se_puede_ganar():
            return obstaculos
    raise ValueError("No encontré un mapa con camino posible: "
                     "usa menos obstáculos o más monedas.")
