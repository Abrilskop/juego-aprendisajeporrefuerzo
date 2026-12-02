"""Dibujos de la arena: losas con relieve, objetos, personajes y efectos."""

import math
import random

from dibujos import FUENTE, FUENTE_TITULO, dibujar_personaje

PANEL = "#2f1a0a"
BORDE = "#ffb21c"
CLARO = "#ffe27a"

TEMAS = {
    "playa": dict(fondo="#1479b8", onda="#58c7ea", suelo=("#f2d58b", "#e8c46c"),
                  canto="#a9793a", roca="#8d8f93"),
    "selva": dict(fondo="#0d3f2a", onda="#1f7a46", suelo=("#79b84a", "#66a13d"),
                  canto="#4d5a22", roca="#7a6a55"),
    "templo": dict(fondo="#2b2147", onda="#51408a", suelo=("#c9bfa8", "#b3a78e"),
                   canto="#6e6350", roca="#8a7f9e"),
    "volcan": dict(fondo="#8c1f07", onda="#ff8a1c", suelo=("#6e5c58", "#5c4b48"),
                   canto="#2e2220", roca="#3b3033"),
    "fortaleza": dict(fondo="#101820", onda="#1fb6a8", suelo=("#8fa2b3", "#778a9c"),
                      canto="#394855", roca="#4b5560"),
}

ASPECTOS = (
    {},                                                              # tú
    {"piel": "#e0345a", "pelo": "#ffd23f", "ropa": "#4a1030"},       # Kira
    {"piel": "#7b52e0", "pelo": "#35e0d0", "ropa": "#1d2a55"},       # Zed
)
COLORES = ("#ff9a2e", "#ff5c80", "#a98bff")
COLOR_SOMBRA = "#1c1030"       # cada nivel lo cambia según el color del suelo


def mezclar(a, b, t):
    """Color intermedio entre dos #rrggbb (t de 0 a 1)."""
    x = [int(a[k:k + 2], 16) for k in (1, 3, 5)]
    y = [int(b[k:k + 2], 16) for k in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(p + (q - p) * t) for p, q in zip(x, y))


def poligono(c, puntos, color, borde="", grosor=1, **opciones):
    c.create_polygon(puntos, fill=color, outline=borde, width=grosor, **opciones)


def escalar(cx, cy, s, coords):
    return [(cx if i % 2 == 0 else cy) + v * s for i, v in enumerate(coords)]


def losa(c, x, y, w, h, relieve, cara, canto, etiqueta="suelo"):
    """Bloque visto un poco desde arriba: tapa y frente."""
    c.create_rectangle(x, y + h, x + w, y + h + relieve, fill=canto,
                       outline=canto, tags=etiqueta)
    c.create_rectangle(x, y, x + w, y + h, fill=cara, outline=canto,
                       tags=etiqueta)
    c.create_line(x + 2, y + h - 2, x + 2, y + 2, x + w - 2, y + 2,
                  fill="#fff3d6", tags=etiqueta)


def roca(c, cx, cy, s, color, semilla, tag):
    azar = random.Random(semilla)
    sombra(c, cx, cy + 28 * s, 40 * s, tag)
    puntos = []
    for k in range(8):
        angulo = math.tau * k / 8
        r = azar.uniform(32, 42)
        puntos += [cx + math.cos(angulo) * r * s,
                   cy + (math.sin(angulo) * r * 0.82 - 4) * s]
    poligono(c, puntos, color, "#1c1c1c", 2, tags=tag)
    poligono(c, escalar(cx, cy, s, (-24, -14, -6, -32, 14, -24, -2, -12)),
             mezclar(color, "#ffffff", 0.35), tags=tag)


def sombra(c, cx, cy, radio, tag, color=None):
    # Color liso: el punteado (stipple) es lento de pintar en Windows.
    c.create_oval(cx - radio, cy - radio * 0.3, cx + radio, cy + radio * 0.3,
                  fill=color or COLOR_SOMBRA, outline="", tags=tag)


def fruta(c, cx, cy, s, t, tag, flotar=True, con_sombra=True):
    if con_sombra:
        sombra(c, cx, cy + 26 * s, 17 * s, tag)
    if flotar:
        cy += math.sin(t * 3 + cx) * 4 * s
    c.create_oval(escalar(cx, cy, s, (-19, -16, 19, 22)), fill="#ff8420",
                  outline="#8a3300", width=2, tags=tag)
    c.create_oval(escalar(cx, cy, s, (-11, -9, -2, 2)), fill="#ffd08a",
                  outline="", tags=tag)
    poligono(c, escalar(cx, cy, s, (0, -15, 10, -30, 24, -25, 11, -14)),
             "#3fbf45", "#14592c", tags=tag)


def caja(c, cx, cy, s, tag):
    sombra(c, cx, cy + 28 * s, 30 * s, tag)
    c.create_rectangle(escalar(cx, cy, s, (-27, -24, 27, 28)), fill="#c7812f",
                       outline="#4a2a0c", width=2, tags=tag)
    c.create_rectangle(escalar(cx, cy, s, (-19, -16, 19, 20)), fill="#e2a24a",
                       outline="#7a4a1f", tags=tag)
    c.create_line(escalar(cx, cy, s, (-19, -16, 19, 20)), fill="#7a4a1f",
                  width=2, tags=tag)
    c.create_text(cx, cy + 2 * s, text="?", fill="#3b1c05", tags=tag,
                  font=(FUENTE_TITULO, -max(10, int(34 * s))))


def llave(c, cx, cy, s, t, tag):
    cy += math.sin(t * 4 + cy) * 4 * s
    ancho = max(0.35, abs(math.cos(t * 2)))     # gira sobre sí misma

    def p(*coords):
        return [(cx + v * s * ancho) if i % 2 == 0 else cy + v * s
                for i, v in enumerate(coords)]

    c.create_oval(p(-17, -30, 17, 2), fill="#ffd21f", outline="#8a6100",
                  width=2, tags=tag)
    c.create_oval(p(-7, -21, 7, -7), fill="#8a6100", outline="", tags=tag)
    poligono(c, p(-5, 0, 5, 0, 5, 30, 18, 30, 18, 20, 11, 20, 11, 14, 5, 14,
                  5, 30, -5, 30), "#ffd21f", "#8a6100", tags=tag)


def mascara(c, cx, cy, s, t, tag, flotar=True):
    if flotar:
        cy += math.sin(t * 3 + cx) * 3 * s
    for dx, color in ((-14, "#35c76f"), (0, "#ffd23f"), (14, "#ef4b3a")):
        poligono(c, escalar(cx, cy, s, (dx - 7, -20, dx * 1.5, -38, dx + 7, -20)),
                 color, "#3b1c05", tags=tag)
    poligono(c, escalar(cx, cy, s, (-20, -22, 20, -22, 15, 14, 0, 28, -15, 14)),
             "#b5702f", "#3b1c05", 2, tags=tag)
    for x in (-8, 8):
        c.create_oval(escalar(cx, cy, s, (x - 6, -12, x + 6, 0)), fill="#9dffef",
                      outline="#3b1c05", tags=tag)
    c.create_rectangle(escalar(cx, cy, s, (-9, 8, 9, 15)), fill="white",
                       outline="#3b1c05", tags=tag)


def cristal(c, cx, cy, s, t, abierto, tag):
    brillo = 1 + 0.12 * math.sin(t * 4)
    color = "#ffe27a" if abierto else "#d78bff"
    for r in (46, 36):
        c.create_oval(cx - r * s * brillo, cy + (8 - r * 0.55) * s,
                      cx + r * s * brillo, cy + (8 + r * 0.55) * s,
                      outline=color, width=2, tags=tag)
    cy += math.sin(t * 2.4) * 5 * s - 6 * s
    poligono(c, escalar(cx, cy, s, (0, -40, 23, -16, 15, 18, 0, 32, -15, 18,
                                    -23, -16)), "#c04cf0", "#4b0f6b", 2, tags=tag)
    poligono(c, escalar(cx, cy, s, (0, -40, 7, -13, 0, 32, -9, -13)), "#e9a8ff",
             tags=tag)
    if not abierto:                               # candado: falta la llave
        c.create_arc(escalar(cx, cy, s, (-9, -6, 9, 14)), start=0, extent=180,
                     style="arc", outline="#fff0b0", width=3, tags=tag)
        c.create_rectangle(escalar(cx, cy, s, (-13, 4, 13, 22)), fill=BORDE,
                           outline=PANEL, tags=tag)


def hoyo(c, cx, cy, s, tag):
    c.create_oval(escalar(cx, cy, s, (-40, -26, 40, 30)), fill="#5a3312",
                  outline="#2b1608", width=2, tags=tag)
    c.create_oval(escalar(cx, cy, s, (-31, -17, 31, 24)), fill="#0b0402",
                  outline="", tags=tag)
    for x in (-20, 0, 20):
        poligono(c, escalar(cx, cy, s, (x - 7, 18, x, -4, x + 7, 18)),
                 "#c9ced4", "#454b52", tags=tag)


def cuerpo(c, cx, cy, s, i, nombre=None, escala=1.0, tag="dyn"):
    """Personaje y cartelito con el nombre (se mueven juntos: etiqueta p<i>)."""
    altura = cy - 10 * s
    dibujar_personaje(c, cx, altura, s * 0.9 * escala, etiqueta=f"p{i}",
                      **ASPECTOS[i])
    c.addtag_withtag(tag, f"p{i}")
    if nombre and escala >= 0.9:
        y = altura + 49 * s
        mitad = 4 * len(nombre) + 6
        c.create_rectangle(cx - mitad, y - 7, cx + mitad, y + 8, fill=PANEL,
                           outline=COLORES[i], tags=(f"p{i}", tag))
        c.create_text(cx, y, text=nombre, fill=COLORES[i], tags=(f"p{i}", tag),
                      font=(FUENTE, -11, "bold"))


def extras(c, cx, cy, s, i, estado, t, tag):
    """Máscara, llave y estrellas de aturdimiento: cambian a cada rato."""
    altura = cy - 10 * s
    if estado.mascara:
        mascara(c, cx + 38 * s, altura - 18 * s, s * 0.45, t, tag)
        c.create_oval(cx - 45 * s, altura - 55 * s, cx + 45 * s,
                      altura + 48 * s, outline="#9dffef", width=2,
                      dash=(4, 4), tags=tag)
    if estado.llave:
        llave(c, cx - 38 * s, altura - 18 * s, s * 0.55, t, tag)
    if estado.aturdido:
        for k in range(3):
            a = t * 6 + k * math.tau / 3
            c.create_text(cx + math.cos(a) * 26 * s,
                          altura - 52 * s + math.sin(a) * 8 * s, text="★",
                          fill="#fff36b", tags=tag,
                          font=(FUENTE, -max(10, int(18 * s))))


def competidor(c, cx, cy, s, i, estado, t, tag, nombre=None, escala=1.0):
    """Personaje completo (lo usa el menú)."""
    cuerpo(c, cx, cy, s, i, nombre, escala, tag)
    if escala >= 0.9:
        extras(c, cx, cy, s, i, estado, t, tag)


class Efectos:
    """Chispas, textos que suben y ondas; viven unos instantes."""

    def __init__(self):
        self.particulas = []   # [x, y, vx, vy, vida, color, tamaño]
        self.textos = []       # [x, y, texto, color, vida]
        self.ondas = []        # [x, y, radio, vida, color]
        self.azar = random.Random()

    def estallar(self, x, y, colores, cantidad=18, fuerza=170):
        for _ in range(cantidad):
            a = self.azar.uniform(0, math.tau)
            v = self.azar.uniform(0.3, 1) * fuerza
            self.particulas.append(
                [x, y, math.cos(a) * v, math.sin(a) * v - 60,
                 self.azar.uniform(0.35, 0.75), self.azar.choice(colores),
                 self.azar.uniform(2, 5)])

    def texto(self, x, y, texto, color):
        # Si hay otro texto recién creado en el mismo sitio, se pone encima.
        for otro in self.textos:
            if abs(otro[0] - x) < 30 and abs(otro[1] - y) < 18:
                y -= 20
        self.textos.append([x, y, texto, color, 1.1])

    def onda(self, x, y, radio, color):
        self.ondas.append([x, y, radio, 0.4, color])

    def avanzar(self, dt):
        for p in self.particulas:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 380 * dt
            p[4] -= dt
        for texto in self.textos:
            texto[1] -= 34 * dt
            texto[4] -= dt
        for onda in self.ondas:
            onda[3] -= dt
        self.particulas = [p for p in self.particulas if p[4] > 0]
        self.textos = [x for x in self.textos if x[4] > 0]
        self.ondas = [o for o in self.ondas if o[3] > 0]

    def dibujar(self, c, tag):
        for x, y, radio, vida, color in self.ondas:
            r = radio * (1 - vida / 0.4) + 6
            c.create_oval(x - r, y - r * 0.8, x + r, y + r * 0.8,
                          outline=color, width=max(1, int(vida * 18)), tags=tag)
        for x, y, _, _, vida, color, tamano in self.particulas:
            r = tamano * min(1, vida * 2)
            c.create_rectangle(x - r, y - r, x + r, y + r, fill=color,
                               outline="", tags=tag)
        for x, y, texto, color, _ in self.textos:
            c.create_text(x + 2, y + 2, text=texto, fill="#101010", tags=tag,
                          font=(FUENTE_TITULO, -22))
            c.create_text(x, y, text=texto, fill=color, tags=tag,
                          font=(FUENTE_TITULO, -22))
