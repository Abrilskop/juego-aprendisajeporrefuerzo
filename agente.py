"""Agente de aprendizaje por refuerzo: Q-learning con tabla.

El agente no conoce el mapa. Solo sabe en qué casilla está, qué acciones
puede intentar y qué recompensa recibe después de cada una.

Regla de aprendizaje:
    Q(s,a) <- Q(s,a) + alfa * [ r + gamma * max Q(s',a') - Q(s,a) ]
"""

import random
from collections import deque

from entorno import ACCIONES

ALFA = 0.5              # cuánto corrige lo aprendido en cada paso
GAMMA = 0.99            # importancia de las recompensas futuras
EPSILON_INICIAL = 0.40  # probabilidad de explorar al comenzar
EPSILON_FINAL = 0.02    # probabilidad de explorar al terminar


def episodios_sugeridos(columnas, filas):
    return max(500, 50 * columnas * filas)


class AgenteQ:
    def __init__(self, entorno, episodios, semilla=None):
        self.entorno = entorno
        self.objetivo = episodios
        self.azar = random.Random(semilla)
        self.q = {}                      # estado -> {acción: valor}
        self.caidas = set()              # obstáculos que ya descubrió
        self.episodios = 0
        self.historial = []              # recompensa total de cada episodio
        self.recientes = deque(maxlen=100)
        self.exitos = 0
        self.mejor_recompensa = None
        entorno.fase = 0
        entorno.reiniciar()

    @property
    def epsilon(self):
        """Explora mucho al inicio y casi nada al final."""
        avance = min(1.0, self.episodios / (0.8 * self.objetivo))
        return EPSILON_INICIAL + (EPSILON_FINAL - EPSILON_INICIAL) * avance

    @property
    def tasa_exito(self):
        """Porcentaje de llegadas a la meta en los últimos 100 episodios."""
        if not self.recientes:
            return 0.0
        return 100 * sum(self.recientes) / len(self.recientes)

    def valores(self, estado):
        if estado not in self.q:
            # Empezar en 0 (optimista, porque cada paso resta) anima a probar
            # las acciones que todavía no conoce.
            self.q[estado] = dict.fromkeys(ACCIONES, 0.0)
        return self.q[estado]

    def mejor_accion(self, estado, desempate_al_azar=True):
        valores = self.valores(estado)
        maximo = max(valores.values())
        mejores = [a for a, v in valores.items() if v == maximo]
        return self.azar.choice(mejores) if desempate_al_azar else mejores[0]

    def elegir(self, estado):
        if self.azar.random() < self.epsilon:
            return self.azar.choice(list(ACCIONES))
        return self.mejor_accion(estado)

    def entrenar_paso(self):
        """Da un paso, aprende de él y devuelve lo que ocurrió.

        Si el episodio terminó, el siguiente llamado empieza uno nuevo.
        """
        entorno = self.entorno
        if entorno.terminado:
            entorno.reiniciar()
        estado = entorno.estado
        accion = self.elegir(estado)
        nuevo, recompensa, terminado, info = entorno.paso(accion)

        objetivo = recompensa
        # Quedarse sin monedas solo corta el episodio: la casilla sigue
        # teniendo futuro, así que ahí también se suma su valor.
        if info["resultado"] not in ("meta", "caida"):
            objetivo += GAMMA * max(self.valores(nuevo).values())
        valores = self.valores(estado)
        valores[accion] += ALFA * (objetivo - valores[accion])

        if terminado:
            self.episodios += 1
            total = entorno.recompensa_total
            gano = info["resultado"] == "meta"
            self.historial.append(total)
            self.recientes.append(gano)
            self.exitos += gano
            if info["resultado"] == "caida":
                self.caidas.add(nuevo)
            if self.mejor_recompensa is None or total > self.mejor_recompensa:
                self.mejor_recompensa = total
        return {"origen": estado, "destino": nuevo, "recompensa": recompensa,
                "terminado": terminado, "resultado": info["resultado"]}

    def entrenar_episodio(self):
        while True:
            suceso = self.entrenar_paso()
            if suceso["terminado"]:
                return suceso

    def ruta_aprendida(self):
        """La mejor ruta, solo si el agente ya sabe que lleva a la meta.

        Un valor positivo solo aparece cuando la recompensa de la meta llegó
        hasta esa jugada; así no cuenta una llegada por pura suerte.
        Devuelve la lista de casillas o None.
        """
        ruta, llega = self.mejor_ruta()
        if llega and all(max(self.q[casilla].values()) > 0 for casilla in ruta[:-1]):
            return ruta
        return None

    def mejor_ruta(self):
        """Sigue siempre la mejor acción desde el inicio, sin explorar.

        Devuelve (ruta, llega_a_la_meta).
        """
        entorno = self.entorno
        estado = entorno.inicio
        ruta = [estado]
        visitados = {estado}
        while estado != entorno.meta:
            if estado not in self.q:
                return ruta, False
            dx, dy = ACCIONES[self.mejor_accion(estado, desempate_al_azar=False)]
            estado = (estado[0] + dx, estado[1] + dy)
            if not entorno.dentro(estado) or estado in visitados:
                return ruta, False
            ruta.append(estado)
            visitados.add(estado)
            if estado in entorno.obstaculos:
                return ruta, False
        return ruta, len(ruta) - 1 <= entorno.monedas_iniciales
