"""Reglas de la Grilla 4x4 (sin nada gráfico).

Este módulo es el "entorno": lo usa el juego visual y, más adelante,
lo usará el agente de aprendizaje por refuerzo.

Coordenadas (x, y): x = columna, y = fila. (1,1) está abajo a la izquierda
y (4,4) arriba a la derecha.
"""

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
    def __init__(self):
        self.fase = 0
        self.reiniciar()

    def reiniciar(self):
        """Empieza una fase nueva y devuelve el estado inicial s0."""
        self.fase += 1
        self.estado = INICIO
        self.monedas = MONEDAS_INICIALES
        self.pasos = 0
        self.recompensa_total = 0
        self.terminado = False
        self.resultado = None  # "meta", "caida" o "sin_monedas"
        return self.estado

    def paso(self, accion):
        """Ejecuta una acción y devuelve (estado, recompensa, terminado, info).

        La recompensa es el valor real (puede ser negativa) y es la que usará
        el aprendizaje por refuerzo. El contador de monedas nunca baja de 0.
        """
        if self.terminado:
            raise RuntimeError("La fase terminó: llama a reiniciar().")
        if accion not in ACCIONES:
            raise ValueError(f"Acción desconocida: {accion!r}")

        dx, dy = ACCIONES[accion]
        x, y = self.estado[0] + dx, self.estado[1] + dy
        choco_pared = not (1 <= x <= TAMANO and 1 <= y <= TAMANO)
        if not choco_pared:
            self.estado = (x, y)

        recompensa = COSTO_PASO  # chocar con la pared también cuesta un paso
        if self.estado in OBSTACULOS:
            recompensa += PENALIZACION_OBSTACULO
            self.resultado = "caida"
        elif self.estado == META:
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
