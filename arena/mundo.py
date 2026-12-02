"""Reglas de la Batalla de las Gemas (sin nada gráfico).

Tres competidores se turnan en el mismo mapa. Hay que conseguir una LLAVE y
llevarla al CRISTAL del centro, juntando monedas en el camino y peleando.

Coordenadas (x, y) desde 0; y crece hacia abajo.
"""

import random
from collections import deque
from dataclasses import dataclass

DIRECCIONES = {
    "arriba": (0, -1), "abajo": (0, 1),
    "izquierda": (-1, 0), "derecha": (1, 0),
}
MOVIMIENTOS = tuple(DIRECCIONES)
SALTOS = tuple(f"salto_{d}" for d in DIRECCIONES)
ACCIONES = MOVIMIENTOS + SALTOS + ("giro", "esperar")

MONEDAS_INICIALES = 50
COSTO = {"mover": -1, "salto": -3, "giro": -2, "esperar": -1}
PREMIO_FRUTA = 10
PREMIO_CAJA = 20
PREMIO_LLAVE = 15
PREMIO_CRISTAL = 100
CASTIGO_TRAMPA = -50
ROBO_GIRO = 15
RECARGA = 3          # turnos propios para volver a girar o saltar

NIVELES = (
    dict(nombre="Playa Naranja", tam=7, rocas=4, trampas=4, frutas=8,
         cajas=3, mascaras=1, llaves=2, rondas=40, tema="playa"),
    dict(nombre="Selva Perdida", tam=9, rocas=9, trampas=8, frutas=11,
         cajas=4, mascaras=2, llaves=2, rondas=50, tema="selva"),
    dict(nombre="Templo Antiguo", tam=9, rocas=14, trampas=11, frutas=11,
         cajas=6, mascaras=2, llaves=2, rondas=55, tema="templo"),
    dict(nombre="Cueva Volcánica", tam=11, rocas=18, trampas=17, frutas=15,
         cajas=7, mascaras=3, llaves=2, rondas=65, tema="volcan"),
    dict(nombre="Fortaleza Final", tam=11, rocas=22, trampas=22, frutas=16,
         cajas=8, mascaras=3, llaves=1, rondas=75, tema="fortaleza"),
)


@dataclass
class Competidor:
    nombre: str
    inicio: tuple = (0, 0)
    pos: tuple = (0, 0)
    monedas: int = MONEDAS_INICIALES
    llave: bool = False
    mascara: bool = False
    aturdido: int = 0
    recarga_giro: int = 0
    recarga_salto: int = 0
    recompensa: float = 0.0      # acumulada hasta que el agente la recoge
    caidas: int = 0
    golpes: int = 0
    frutas: int = 0

    def cobrar(self, cantidad):
        """Suma o resta monedas. El contador nunca baja de 0."""
        self.recompensa += cantidad
        self.monedas = max(0, self.monedas + cantidad)


def sumar(a, b, veces=1):
    return (a[0] + b[0] * veces, a[1] + b[1] * veces)


def vecinas(a, b):
    """True si dos casillas se tocan (también en diagonal)."""
    return a != b and abs(a[0] - b[0]) <= 1 and abs(a[1] - b[1]) <= 1


class Mundo:
    def __init__(self, nivel=0, nombres=("TÚ", "KIRA", "ZED"), azar=None,
                 primero=0):
        self.numero = nivel
        self.nivel = NIVELES[nivel]
        self.tam = self.nivel["tam"]
        self.azar = azar or random.Random()
        n = self.tam
        self.cristal = (n // 2, n // 2)
        # Tres esquinas: todas a la misma distancia del cristal.
        esquinas = ((0, n - 1), (0, 0), (n - 1, n - 1))
        self.competidores = [Competidor(nombre, esquina, esquina)
                             for nombre, esquina in zip(nombres, esquinas)]
        self._generar()
        self.ronda = 1
        self.orden = [(primero + i) % 3 for i in range(3)]
        self.indice = 0
        self.terminado = False
        self.capturo = None          # quién tomó el cristal
        self.seguras = {c.inicio for c in self.competidores}
        self.reveladas = set()       # trampas que ya todos conocen

    # ---------- creación del mapa ----------

    def dentro(self, casilla):
        return 0 <= casilla[0] < self.tam and 0 <= casilla[1] < self.tam

    def _alcanzables(self, origen, bloqueadas):
        vistos, cola = {origen}, deque([origen])
        while cola:
            actual = cola.popleft()
            for d in DIRECCIONES.values():
                otra = sumar(actual, d)
                if self.dentro(otra) and otra not in vistos and otra not in bloqueadas:
                    vistos.add(otra)
                    cola.append(otra)
        return vistos

    def _generar(self):
        """Mapa al azar en el que todos pueden llegar al cristal sin trampas."""
        cfg = self.nivel
        inicios = [c.inicio for c in self.competidores]
        casillas = [(x, y) for x in range(self.tam) for y in range(self.tam)]
        libres = [c for c in casillas
                  if c != self.cristal and c not in inicios]
        # Nada de rocas ni trampas pegadas a las salidas.
        despejadas = [c for c in libres
                      if all(abs(c[0] - i[0]) + abs(c[1] - i[1]) > 1
                             for i in inicios)]
        while True:
            peligros = self.azar.sample(despejadas,
                                        cfg["rocas"] + cfg["trampas"])
            rocas = set(peligros[:cfg["rocas"]])
            trampas = set(peligros[cfg["rocas"]:])
            zona = self._alcanzables(inicios[0], rocas | trampas)
            if self.cristal in zona and all(i in zona for i in inicios):
                utiles = [c for c in libres if c in zona]
                botin = (cfg["frutas"] + cfg["cajas"] + cfg["mascaras"]
                         + cfg["llaves"])
                if len(utiles) >= botin:
                    break
        self.rocas, self.trampas = rocas, trampas
        self.zona = zona
        elegidas = iter(self.azar.sample(utiles, botin))
        self.frutas = {next(elegidas) for _ in range(cfg["frutas"])}
        self.cajas = {next(elegidas) for _ in range(cfg["cajas"])}
        self.mascaras = {next(elegidas) for _ in range(cfg["mascaras"])}
        self.llaves = {next(elegidas) for _ in range(cfg["llaves"])}

    def _casilla_libre(self):
        ocupadas = ({c.pos for c in self.competidores}
                    | {c.inicio for c in self.competidores}
                    | self.frutas | self.cajas | self.mascaras | self.llaves
                    | {self.cristal})
        opciones = sorted(self.zona - ocupadas)
        return self.azar.choice(opciones) if opciones else None

    # ---------- consultas ----------

    @property
    def turno(self):
        return self.orden[self.indice]

    def ocupante(self, casilla, excepto=None):
        for i, c in enumerate(self.competidores):
            if i != excepto and c.pos == casilla:
                return i
        return None

    def destino(self, i, accion):
        """Casilla en la que quedaría el competidor i."""
        c = self.competidores[i]
        if accion in DIRECCIONES:
            return sumar(c.pos, DIRECCIONES[accion])
        if accion.startswith("salto_"):
            return sumar(c.pos, DIRECCIONES[accion[6:]], 2)
        return c.pos

    def es_valida(self, i, accion):
        c = self.competidores[i]
        if accion == "esperar":
            return True
        if accion == "giro":
            return c.recarga_giro == 0
        if accion.startswith("salto_") and c.recarga_salto:
            return False
        casilla = self.destino(i, accion)
        return (self.dentro(casilla) and casilla not in self.rocas
                and self.ocupante(casilla, excepto=i) is None
                and (casilla != self.cristal or c.llave))

    def acciones_validas(self, i):
        return [a for a in ACCIONES if self.es_valida(i, a)]

    def clasificacion(self):
        """Índices de los competidores, del primero al último."""
        return sorted(range(3), key=lambda i: (
            -self.competidores[i].monedas, self.capturo != i))

    # ---------- jugar ----------

    def actuar(self, accion):
        """El competidor de turno actúa. Devuelve la lista de sucesos."""
        if self.terminado:
            raise RuntimeError("El nivel ya terminó.")
        i = self.turno
        if not self.es_valida(i, accion):
            raise ValueError(f"Acción no permitida: {accion}")
        c = self.competidores[i]
        sucesos = []
        if accion == "giro":
            self._girar(i, sucesos)
            c.recarga_giro = RECARGA + 1
        elif accion == "esperar":
            c.cobrar(COSTO["esperar"])
            sucesos.append({"tipo": "esperar", "quien": i, "a": c.pos})
        else:
            salto = accion.startswith("salto_")
            origen, c.pos = c.pos, self.destino(i, accion)
            tipo = "salto" if salto else "mover"
            c.cobrar(COSTO[tipo])
            if salto:
                c.recarga_salto = RECARGA + 1
            sucesos.append({"tipo": tipo, "quien": i, "de": origen, "a": c.pos})
            self._llegar(i, sucesos)
        self._pasar_turno(sucesos)
        return sucesos

    def _llegar(self, i, sucesos):
        c = self.competidores[i]
        casilla = c.pos

        def anotar(tipo, monedas=0):
            sucesos.append({"tipo": tipo, "quien": i, "a": casilla,
                            "monedas": monedas})

        if casilla in self.trampas:
            self.reveladas.add(casilla)
            if c.mascara:
                c.mascara = False
                anotar("escudo")
                return
            c.caidas += 1
            c.cobrar(CASTIGO_TRAMPA)
            anotar("caida", CASTIGO_TRAMPA)
            if c.llave:
                c.llave = False
                self._reponer_llave()
            c.pos = self._reaparicion(i)
            sucesos.append({"tipo": "reaparece", "quien": i, "a": c.pos})
            return
        self.seguras.add(casilla)
        if casilla in self.frutas:
            self.frutas.remove(casilla)
            c.frutas += 1
            c.cobrar(PREMIO_FRUTA)
            anotar("fruta", PREMIO_FRUTA)
        if casilla in self.cajas:
            self.cajas.remove(casilla)
            c.cobrar(PREMIO_CAJA)
            anotar("caja", PREMIO_CAJA)
        if casilla in self.mascaras and not c.mascara:
            self.mascaras.remove(casilla)
            c.mascara = True
            anotar("mascara")
        if casilla in self.llaves and not c.llave:
            self.llaves.remove(casilla)
            c.llave = True
            c.cobrar(PREMIO_LLAVE)
            anotar("llave", PREMIO_LLAVE)
        if casilla == self.cristal and c.llave:
            c.cobrar(PREMIO_CRISTAL)
            self.capturo = i
            self.terminado = True
            anotar("cristal", PREMIO_CRISTAL)

    def _girar(self, i, sucesos):
        """Ataque giratorio: golpea rivales y rompe cajas alrededor."""
        c = self.competidores[i]
        c.cobrar(COSTO["giro"])
        sucesos.append({"tipo": "giro", "quien": i, "a": c.pos})
        for caja in sorted(self.cajas):
            if vecinas(c.pos, caja):
                self.cajas.remove(caja)
                c.cobrar(PREMIO_CAJA)
                sucesos.append({"tipo": "caja", "quien": i, "a": caja,
                                "monedas": PREMIO_CAJA})
        for j, rival in enumerate(self.competidores):
            if j == i or not vecinas(c.pos, rival.pos):
                continue
            if rival.mascara:
                rival.mascara = False
                sucesos.append({"tipo": "escudo", "quien": j, "a": rival.pos})
                continue
            botin = min(ROBO_GIRO, rival.monedas)
            rival.cobrar(-ROBO_GIRO)
            c.cobrar(botin)
            c.golpes += 1
            rival.aturdido = 1
            sucesos.append({"tipo": "golpe", "quien": i, "victima": j,
                            "a": rival.pos, "monedas": botin})
            if rival.llave:
                rival.llave = False
                if c.llave:
                    self._reponer_llave()
                else:
                    c.llave = True
                    sucesos.append({"tipo": "robo_llave", "quien": i,
                                    "victima": j, "a": c.pos})

    def _reponer_llave(self):
        casilla = self._casilla_libre()
        if casilla:
            self.llaves.add(casilla)

    def _reaparicion(self, i):
        """La salida del competidor, o la casilla libre más cercana."""
        cola = deque([self.competidores[i].inicio])
        vistos = set(cola)
        while cola:
            casilla = cola.popleft()
            if (self.ocupante(casilla, excepto=i) is None
                    and casilla not in self.trampas):
                return casilla
            for d in DIRECCIONES.values():
                otra = sumar(casilla, d)
                if self.dentro(otra) and otra not in vistos and otra not in self.rocas:
                    vistos.add(otra)
                    cola.append(otra)
        return self.competidores[i].inicio

    def _pasar_turno(self, sucesos):
        while not self.terminado:
            self.indice = (self.indice + 1) % 3
            if self.indice == 0:
                self.ronda += 1
                if self.ronda > self.nivel["rondas"]:
                    self.ronda = self.nivel["rondas"]
                    self.terminado = True
                    break
                if self.ronda % 6 == 0:        # brotan frutas nuevas
                    for _ in range(2):
                        casilla = self._casilla_libre()
                        if casilla:
                            self.frutas.add(casilla)
            c = self.competidores[self.turno]
            c.recarga_giro = max(0, c.recarga_giro - 1)
            c.recarga_salto = max(0, c.recarga_salto - 1)
            if not c.aturdido:
                return
            c.aturdido -= 1
            sucesos.append({"tipo": "aturdido", "quien": self.turno,
                            "a": c.pos})
        sucesos.append({"tipo": "fin", "quien": self.clasificacion()[0],
                        "a": self.cristal})
