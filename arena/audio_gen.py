"""Música y efectos ORIGINALES, sintetizados con Python puro (sin librerías).

Crea archivos .wav chiptune de aventura en la selva. No usa melodías de
ningún videojuego existente.

Ejecutar:  python generar_audio.py
"""

import math
import random
import wave
from array import array
from pathlib import Path

TASA = 22050
CARPETA = Path(__file__).resolve().parent / "audio"


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


# ---------- instrumentos: devuelven listas de muestras ----------

def tono(midi, duracion, forma="cuadrada", vol=1.0, caida=None):
    """Una nota. `caida` = rapidez con que se apaga (None: se sostiene)."""
    f = hz(midi)
    n = int(duracion * TASA)
    ataque = max(1, int(0.004 * TASA))
    salida = []
    for i in range(n):
        t = i / TASA
        fase = (t * f) % 1.0
        if forma == "cuadrada":
            onda = 1.0 if fase < 0.5 else -1.0
        elif forma == "pulso":
            onda = 1.0 if fase < 0.25 else -1.0
        elif forma == "triangular":
            onda = 4 * abs(fase - 0.5) - 1
        elif forma == "marimba":
            onda = (math.sin(math.tau * fase)
                    + 0.45 * math.sin(math.tau * 2 * fase) * math.exp(-t * 18)
                    + 0.2 * math.sin(math.tau * 4 * fase) * math.exp(-t * 40))
        else:
            onda = math.sin(math.tau * fase)
        envolvente = min(1.0, i / ataque)
        if caida:
            envolvente *= math.exp(-t * caida)
        else:                                   # sostenida con final suave
            envolvente *= min(1.0, (n - i) / (0.02 * TASA))
        salida.append(onda * envolvente * vol)
    return salida


def ruido(duracion, caida, vol=1.0, agudo=False, azar=None):
    azar = azar or random.Random(1)
    n = int(duracion * TASA)
    salida, anterior = [], 0.0
    for i in range(n):
        x = azar.uniform(-1, 1)
        muestra = (x - anterior) * 0.5 if agudo else x
        anterior = x
        salida.append(muestra * math.exp(-i / TASA * caida) * vol)
    return salida


def bombo(vol=1.0):
    salida, fase = [], 0.0
    for i in range(int(0.2 * TASA)):
        t = i / TASA
        fase += math.tau * (48 + 120 * math.exp(-t * 38)) / TASA
        salida.append(math.sin(fase) * math.exp(-t * 13) * vol)
    return salida


def caja(vol=1.0, azar=None):
    ruido_ = ruido(0.15, 24, 0.7 * vol, azar=azar)
    tambor = tono(54, 0.15, "seno", 0.5 * vol, caida=30)
    return [a + b for a, b in zip(ruido_, tambor)]


# ---------- mezcla ----------

class Mezcla:
    def __init__(self, segundos, ciclica=True):
        self.n = int(segundos * TASA)
        self.datos = [0.0] * self.n
        self.ciclica = ciclica

    def poner(self, inicio, muestras):
        """Suma las muestras desde `inicio` (s). En un bucle lo que sobra
        al final vuelve al principio, para que no se note el corte."""
        posicion = int(inicio * TASA)
        datos, n = self.datos, self.n
        if self.ciclica:
            for k, valor in enumerate(muestras):
                datos[(posicion + k) % n] += valor
        else:
            for k, valor in enumerate(muestras):
                if posicion + k < n:
                    datos[posicion + k] += valor

    def guardar(self, archivo, pico=0.55):
        maximo = max(max(self.datos), -min(self.datos)) or 1.0
        escala = pico / maximo
        pcm = array("h", (int(max(-1.0, min(1.0, x * escala)) * 32767)
                          for x in self.datos))
        with wave.open(str(archivo), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(TASA)
            w.writeframes(pcm.tobytes())


# ---------- composiciones ----------

# Escalera de notas sobre cada acorde: raíz, 9ª, 3ª, 5ª, 6ª, octava...
def escalera(tercera):
    return [0, 2, tercera, 7, 9, 12, 14, 12 + tercera, 19]


MELODIAS = {
    "A": [4, None, 5, None, 6, 5, None, 3, 4, None, 2, None, 3, None, 5, None],
    "B": [5, None, 7, 6, 5, None, 3, None, 4, 5, None, 3, None, 2, None, 0],
    "C": [3, None, 5, None, 7, None, 5, 3, 6, None, 5, None, 3, None, 2, None],
    "D": [5, 6, 7, None, 8, None, 7, 5, 6, None, 5, 3, 4, None, 5, None],
}

PISTAS = {
    # alegre y juguetona: pantalla de inicio y dojo
    "menu": dict(
        bpm=124, forma_lead="marimba", caida_lead=7.0, vol_lead=0.55,
        raices=(60, 57, 53, 55, 60, 57, 53, 55), tipos="MmMMMmMM",
        orden="ABCD", bateria="suave"),
    # más rápida y tensa: durante las partidas
    "batalla": dict(
        bpm=152, forma_lead="pulso", caida_lead=3.2, vol_lead=0.38,
        raices=(57, 53, 55, 52, 57, 53, 50, 52), tipos="mMMMmMmM",
        orden="CDAB", bateria="fuerte"),
}


def componer(nombre):
    p = PISTAS[nombre]
    paso = 60 / p["bpm"] / 4                 # una semicorchea
    compas = paso * 16
    mezcla = Mezcla(compas * 16)
    azar = random.Random(7)
    for acorde, (raiz, tipo) in enumerate(zip(p["raices"], p["tipos"])):
        tercera = 4 if tipo == "M" else 3
        escala = escalera(tercera)
        for k in range(2):                   # cada acorde dura 2 compases
            base = (acorde * 2 + k) * compas
            melodia = MELODIAS[p["orden"][(acorde + k) % 4]]
            for s, grado in enumerate(melodia):
                if grado is None:
                    continue
                nota = raiz + 12 + escala[grado]
                mezcla.poner(base + s * paso, tono(
                    nota, paso * 2.2, p["forma_lead"], p["vol_lead"],
                    caida=p["caida_lead"]))
            # bajo: raíz y quinta saltando
            for s, intervalo in ((0, 0), (3, 0), (6, 7), (8, 0), (11, 0),
                                 (13, 7), (14, 12)):
                mezcla.poner(base + s * paso, tono(
                    raiz - 24 + intervalo, paso * 2.4, "triangular", 0.7,
                    caida=5))
            # acordes cortos a contratiempo
            for s in (2, 6, 10, 14):
                for intervalo in (0, tercera, 7):
                    mezcla.poner(base + s * paso, tono(
                        raiz + intervalo, paso * 1.3, "cuadrada", 0.11,
                        caida=9))
            # batería
            fuerte = p["bateria"] == "fuerte"
            for s in range(16):
                t = base + s * paso
                if s in (0, 8) or (fuerte and s in (6, 11, 14)):
                    mezcla.poner(t, bombo(0.8))
                if s in (4, 12):
                    mezcla.poner(t, caja(0.7, azar))
                if s % 2 == 0 or (fuerte and s % 2 == 1):
                    mezcla.poner(t, ruido(0.04, 80, 0.16 if s % 4 == 2 else 0.1,
                                          True, azar))
    return mezcla


# ---------- efectos ----------

def secuencia(notas, duracion, forma="cuadrada", vol=0.8, caida=None):
    m = Mezcla(duracion * len(notas) + 0.5, ciclica=False)
    for k, nota in enumerate(notas):
        m.poner(k * duracion, tono(nota, duracion * 1.6, forma, vol, caida))
    return m


def deslizar(desde, hasta, duracion, vol=0.8):
    m = Mezcla(duracion + 0.05, ciclica=False)
    fase, salida = 0.0, []
    for i in range(int(duracion * TASA)):
        t = i / duracion / TASA
        fase += math.tau * (desde + (hasta - desde) * t) / TASA
        salida.append(math.sin(fase) * (1 - t) * vol)
    m.poner(0, salida)
    return m


def efecto(nombre):
    azar = random.Random(3)
    if nombre == "fruta":
        return secuencia([76, 83], 0.06)
    if nombre == "caja":
        m = secuencia([60, 67], 0.05, "pulso")
        m.poner(0, ruido(0.12, 30, 0.6, azar=azar))
        return m
    if nombre == "llave":
        return secuencia([72, 76, 79, 84, 88], 0.06, "seno", 0.9, caida=6)
    if nombre == "mascara":
        return secuencia([67, 74, 79], 0.09, "triangular", 0.9)
    if nombre == "giro":
        m = Mezcla(0.35, ciclica=False)
        salida, filtro = [], 0.0
        for i, x in enumerate(ruido(0.3, 0.0, 1.0, azar=azar)):
            t = i / (0.3 * TASA)
            corte = 0.03 + 0.5 * math.sin(math.pi * t)
            filtro += corte * (x - filtro)
            salida.append(filtro * math.sin(math.pi * t) * 2.0)
        m.poner(0, salida)
        return m
    if nombre == "golpe":
        m = Mezcla(0.3, ciclica=False)
        m.poner(0, bombo(1.0))
        m.poner(0.02, caja(0.9, azar))
        return m
    if nombre == "caida":
        return deslizar(700, 70, 0.55)
    if nombre == "escudo":
        m = Mezcla(0.4, ciclica=False)
        m.poner(0, tono(88, 0.4, "seno", 0.9, caida=9))
        m.poner(0.05, tono(95, 0.35, "seno", 0.5, caida=9))
        return m
    if nombre == "cristal":
        m = secuencia([72, 76, 79, 84, 88, 91, 96], 0.07, "cuadrada", 0.7)
        for nota in (72, 79, 84, 88):
            m.poner(0.5, tono(nota, 0.7, "seno", 0.5, caida=3))
        m.n = int(1.5 * TASA)
        m.datos += [0.0] * (m.n - len(m.datos))
        return m
    if nombre == "nivel":
        m = secuencia([67, 72, 76, 79], 0.11, "cuadrada", 0.7)
        m.poner(0.45, tono(84, 0.5, "cuadrada", 0.7, caida=4))
        return m
    raise ValueError(nombre)


EFECTOS = ("fruta", "caja", "llave", "mascara", "giro", "golpe", "caida",
           "escudo", "cristal", "nivel")


def generar_todo(carpeta=CARPETA, avisar=print):
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    for nombre in PISTAS:
        avisar(f"Componiendo «{nombre}»…")
        componer(nombre).guardar(carpeta / f"{nombre}.wav", 0.5)
    for nombre in EFECTOS:
        efecto(nombre).guardar(carpeta / f"{nombre}.wav", 0.8)
    avisar(f"Audio listo en {carpeta}")
