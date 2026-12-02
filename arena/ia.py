"""APRENDIZAJE POR REFUERZO de la Batalla de las Gemas.

Con tres competidores, mapas al azar y combate hay demasiadas situaciones para
una tabla. Por eso cada IA usa APROXIMACIÓN LINEAL: describe cada jugada con
unas pocas características (¿me acerco a la llave?, ¿golpeo a un rival?...) y
aprende cuánto vale cada una:

    Q(s, a) = w1·f1(s,a) + w2·f2(s,a) + ... + wn·fn(s,a)

Los pesos w empiezan en 0 (no sabe nada) y se corrigen con cada recompensa:

    error = r + gamma · Q(siguiente) - Q(s, a)
    w     = w + alfa · error · f(s, a)

Las dos IA solo se diferencian en "Q(siguiente)":
    KIRA - Q-learning (off-policy): supone que después hará la MEJOR jugada.
    ZED  - SARSA (on-policy): usa la jugada que REALMENTE hará, incluso si
           es una exploración al azar.
"""

import json
import random
from collections import deque
from pathlib import Path

from arena.mundo import (DIRECCIONES, NIVELES, PREMIO_CAJA, Mundo, sumar,
                         vecinas)

CARACTERISTICAS = (
    ("sesgo", "Valor base"),
    ("fruta", "Comer una fruta"),
    ("caja", "Romper cajas"),
    ("llave", "Tomar la llave"),
    ("mascara", "Tomar la máscara"),
    ("cristal", "Tomar el cristal"),
    ("objetivo", "Acercarse al objetivo"),
    ("botin", "Acercarse a monedas"),
    ("trampa", "Pisar trampa conocida"),
    ("riesgo", "Pisar casilla desconocida"),
    ("golpe", "Golpear a un rival"),
    ("robo", "Robar la llave"),
    ("aire", "Girar sin acertar"),
    ("peligro_llave", "Quedar expuesto con llave"),
    ("peligro", "Quedar junto a un rival"),
    ("esperar", "Quedarse quieto"),
    ("salto", "Saltar"),
)
N = len(CARACTERISTICAS)

GAMMA = 0.90
ALFA = 0.03
ALFA_EN_PARTIDA = 0.005      # sigue aprendiendo mientras juega contigo
PESO_GUIA = 0.30             # guía por potencial (reward shaping)
PREMIO_GANAR = 0.5
CASTIGO_PERDER = -0.3

CARPETA = Path(__file__).resolve().parent
ARCHIVO_BASE = CARPETA / "cerebros.json"
ARCHIVO_PROPIO = CARPETA / "cerebros_propios.json"


def _distancias(mundo, metas):
    """Pasos desde cada casilla hasta la meta más cercana (lo conocido)."""
    dist = {m: 0 for m in metas}
    cola = deque(dist)
    while cola:
        actual = cola.popleft()
        for d in DIRECCIONES.values():
            otra = sumar(actual, d)
            if (mundo.dentro(otra) and otra not in dist
                    and otra not in mundo.rocas
                    and otra not in mundo.reveladas):
                dist[otra] = dist[actual] + 1
                cola.append(otra)
    return dist


class Vista:
    """Lo que un competidor puede saber en su turno (no ve trampas ocultas)."""

    def __init__(self, mundo, i):
        self.mundo = mundo
        self.i = i
        yo = mundo.competidores[i]
        self.rivales = [c for j, c in enumerate(mundo.competidores) if j != i]
        if yo.llave:
            metas = {mundo.cristal}
        else:
            metas = mundo.llaves | {r.pos for r in self.rivales if r.llave}
        self.lejos = 2 * mundo.tam
        self.objetivo = _distancias(mundo, metas)
        botin = mundo.frutas | mundo.cajas
        if not yo.mascara:
            botin |= mundo.mascaras
        self.botin = _distancias(mundo, botin)

    def potencial(self):
        """Qué tan cerca está de ganar: se usa como guía de recompensa."""
        yo = self.mundo.competidores[self.i]
        d = min(self.objetivo.get(yo.pos, self.lejos), self.lejos)
        return yo.llave + 1 - d / self.lejos

    def caracteristicas(self, accion):
        m, yo = self.mundo, self.mundo.competidores[self.i]
        f = dict.fromkeys((clave for clave, _ in CARACTERISTICAS), 0.0)
        f["sesgo"] = 1.0
        destino = m.destino(self.i, accion)
        se_mueve = destino != yo.pos
        if se_mueve:
            trampa = destino in m.reveladas
            if trampa and not yo.mascara:
                f["trampa"] = 1.0
            elif not trampa and destino not in m.seguras and not yo.mascara:
                f["riesgo"] = 1.0
            if not trampa:
                f["fruta"] = float(destino in m.frutas)
                f["caja"] = float(destino in m.cajas)
                f["llave"] = float(destino in m.llaves and not yo.llave)
                f["mascara"] = float(destino in m.mascaras and not yo.mascara)
                f["cristal"] = float(destino == m.cristal and yo.llave)
            for clave, dist in (("objetivo", self.objetivo),
                                ("botin", self.botin)):
                antes = dist.get(yo.pos, self.lejos)
                despues = 0 if destino in dist and dist[destino] == 0 else \
                    dist.get(destino, self.lejos)
                f[clave] = max(-2, min(2, antes - despues)) / 2
        if accion == "giro":
            golpeados = [r for r in self.rivales
                         if vecinas(yo.pos, r.pos) and not r.mascara]
            cajas = sum(vecinas(yo.pos, c) for c in m.cajas)
            f["golpe"] = len(golpeados) / 2
            f["robo"] = float(not yo.llave and any(r.llave for r in golpeados))
            f["caja"] = min(1.0, cajas * PREMIO_CAJA / 40)
            if not golpeados and not cajas:
                f["aire"] = 1.0
        amenaza = any(vecinas(destino, r.pos) and r.recarga_giro <= 1
                      and not r.aturdido for r in self.rivales)
        if amenaza and not yo.mascara and accion != "giro":
            con_llave = yo.llave or destino in m.llaves
            f["peligro_llave" if con_llave else "peligro"] = 1.0
        f["esperar"] = float(accion == "esperar")
        f["salto"] = float(accion.startswith("salto_"))
        return [f[clave] for clave, _ in CARACTERISTICAS]


class AgenteArena:
    def __init__(self, tipo, pesos=None, epsilon=0.05, alfa=ALFA, azar=None):
        if tipo not in ("q", "sarsa"):
            raise ValueError("El tipo debe ser 'q' o 'sarsa'.")
        self.tipo = tipo
        self.pesos = list(pesos) if pesos else [0.0] * N
        self.epsilon = epsilon
        self.alfa = alfa
        self.azar = azar or random.Random()
        self.pensamiento = []        # [(acción, valor)] de la última decisión
        self.motivos = []            # características que más pesaron
        self.ultimo_error = 0.0
        self.olvidar()

    def olvidar(self):
        """Empieza una partida nueva (conserva lo aprendido)."""
        self.anterior = None         # (características, potencial)

    def valor(self, f):
        return sum(w * x for w, x in zip(self.pesos, f))

    def _corregir(self, objetivo):
        f = self.anterior[0]
        error = max(-2.0, min(2.0, objetivo - self.valor(f)))
        self.pesos = [w + self.alfa * error * x for w, x in zip(self.pesos, f)]
        self.ultimo_error = error

    def decidir(self, mundo, i, aprender=True):
        """Elige la jugada del turno y aprende de la jugada anterior."""
        vista = Vista(mundo, i)
        opciones = {a: vista.caracteristicas(a)
                    for a in mundo.acciones_validas(i)}
        valores = {a: self.valor(f) for a, f in opciones.items()}
        mejor = max(valores.values())
        if self.azar.random() < self.epsilon:
            accion = self.azar.choice(list(opciones))
        else:
            accion = self.azar.choice(
                [a for a, v in valores.items() if v >= mejor - 1e-9])

        yo = mundo.competidores[i]
        potencial = vista.potencial()
        if aprender and self.anterior is not None:
            r = yo.recompensa / 100
            r += PESO_GUIA * (GAMMA * potencial - self.anterior[1])
            futuro = mejor if self.tipo == "q" else valores[accion]
            self._corregir(r + GAMMA * futuro)
        yo.recompensa = 0
        self.anterior = (opciones[accion], potencial)

        self.pensamiento = sorted(valores.items(), key=lambda p: -p[1])[:3]
        aportes = [(texto, w * x) for (_, texto), w, x in
                   zip(CARACTERISTICAS[1:], self.pesos[1:], opciones[accion][1:])
                   if x]
        self.motivos = sorted(aportes, key=lambda p: -abs(p[1]))[:3]
        return accion

    def terminar(self, mundo, i, aprender=True):
        """Última lección al acabar el nivel: ¿gané o perdí?"""
        yo = mundo.competidores[i]
        if aprender and self.anterior is not None:
            gane = mundo.clasificacion()[0] == i
            self._corregir(yo.recompensa / 100
                           + (PREMIO_GANAR if gane else CASTIGO_PERDER))
        yo.recompensa = 0
        self.olvidar()


class Maniqui:
    """Rival de práctica con reglas fijas. NO aprende; sirve para comparar."""

    PREFERENCIAS = dict(fruta=1.0, caja=1.0, llave=2.0, mascara=0.5,
                        cristal=9.0, objetivo=0.8, botin=0.5, trampa=-5.0,
                        riesgo=-0.1, golpe=1.5, robo=2.0, aire=-1.0,
                        peligro_llave=-0.5, esperar=-0.5, salto=-0.2)

    def __init__(self, azar=None, descuido=0.25):
        self.azar = azar or random.Random()
        self.descuido = descuido

    def decidir(self, mundo, i, aprender=False):
        mundo.competidores[i].recompensa = 0
        validas = mundo.acciones_validas(i)
        if self.azar.random() < self.descuido:
            return self.azar.choice(validas)
        vista = Vista(mundo, i)

        def nota(accion):
            return sum(self.PREFERENCIAS.get(clave, 0) * x
                       for (clave, _), x in zip(CARACTERISTICAS,
                                                vista.caracteristicas(accion))
                       ) + self.azar.random() * 0.05

        return max(validas, key=nota)

    def terminar(self, mundo, i, aprender=False):
        mundo.competidores[i].recompensa = 0


class Entrenamiento:
    """Las dos IA juegan partidas entre sí y contra el maniquí, turno a turno."""

    def __init__(self, agentes=None, partidas=0, objetivo=1500, azar=None):
        self.azar = azar or random.Random()
        self.agentes = agentes or {
            "q": AgenteArena("q", azar=self.azar),
            "sarsa": AgenteArena("sarsa", azar=self.azar)}
        self.maniqui = Maniqui(self.azar)
        self.partidas = partidas
        self.objetivo = objetivo
        self.recientes = deque(maxlen=60)  # (ganador, monedas de cada uno)
        self.historial = []                # puntos para la gráfica
        self.mundo = None
        self._nueva()

    def _nueva(self):
        avance = min(1.0, self.partidas / (0.8 * self.objetivo))
        for agente in self.agentes.values():
            agente.epsilon = 0.35 - 0.30 * avance
            agente.alfa = ALFA - (ALFA - ALFA_EN_PARTIDA) * avance
            agente.olvidar()
        nivel = self.azar.randrange(len(NIVELES))
        self.mundo = Mundo(nivel, ("MANIQUÍ", "KIRA", "ZED"), self.azar,
                           primero=self.partidas % 3)
        self.control = [self.maniqui, self.agentes["q"], self.agentes["sarsa"]]

    def paso(self):
        """Un turno. Devuelve True cuando acaba una partida."""
        m = self.mundo
        i = m.turno
        m.actuar(self.control[i].decidir(m, i, aprender=True))
        if not m.terminado:
            return False
        for j, jugador in enumerate(self.control):
            jugador.terminar(m, j, aprender=True)
        self.partidas += 1
        self.recientes.append((m.clasificacion()[0],
                               [c.monedas for c in m.competidores]))
        if self.partidas % 5 == 0:
            self.historial.append((self.partidas, self.resumen()))
        self._nueva()
        return True

    def partida(self):
        while not self.paso():
            pass

    def resumen(self):
        """[(% de victorias, monedas promedio)] de maniquí, Kira y Zed."""
        total = len(self.recientes) or 1
        return [(100 * sum(g == i for g, _ in self.recientes) / total,
                 sum(m[i] for _, m in self.recientes) / total)
                for i in range(3)]

    def cerebro(self):
        return {"partidas": self.partidas,
                "q": self.agentes["q"].pesos,
                "sarsa": self.agentes["sarsa"].pesos}


def cargar_cerebros(archivo=ARCHIVO_BASE):
    """Cerebros guardados: {nombre: {partidas, q, sarsa}}."""
    try:
        datos = json.loads(Path(archivo).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in datos.items()
            if len(v.get("q", ())) == N and len(v.get("sarsa", ())) == N}


def guardar_cerebros(datos, archivo):
    Path(archivo).write_text(json.dumps(datos, indent=1), encoding="utf-8")
