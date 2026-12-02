"""Dibujos compartidos por el juego manual y el entrenamiento."""

import math
import random

FUENTE = "Segoe UI"
FUENTE_TITULO = "Impact"


def dibujar_selva(c, ancho, alto, margen=55):
    """Fondo degradado con follaje a los costados."""
    for i in range(0, alto, 4):
        t = i / alto
        color = "#%02x%02x%02x" % (int(18 + 20 * t), int(92 - 55 * t),
                                   int(70 - 45 * t))
        c.create_rectangle(0, i, ancho, i + 4, fill=color, outline="")
    if margen <= 0:
        return
    azar = random.Random(7)  # mismo follaje en cada ejecución
    for _ in range(110):
        if azar.random() < 0.5:
            x = azar.uniform(-20, margen)
        else:
            x = azar.uniform(ancho - margen, ancho + 20)
        _hoja(c, x, azar.uniform(90, alto), azar.uniform(25, 60),
              azar.uniform(0, math.tau),
              azar.choice(["#1f7a3a", "#2e9e47", "#14592c", "#56b84a"]))


def _hoja(c, x, y, largo, angulo, color):
    ux, uy = math.cos(angulo), math.sin(angulo)
    puntos = []
    for t, ancho in ((0, 0), (0.35, 0.28), (0.7, 0.2), (1, 0),
                     (0.7, -0.2), (0.35, -0.28)):
        puntos += [x + ux * largo * t - uy * largo * ancho,
                   y + uy * largo * t + ux * largo * ancho]
    c.create_polygon(puntos, fill=color, outline="#0d3b1e", smooth=True)
    c.create_line(x, y, x + ux * largo * 0.85, y + uy * largo * 0.85,
                  fill="#0d3b1e")


def dibujar_cristal(c, cx, cy, escala=1.0):
    """Cristal de la meta centrado en (cx, cy)."""
    def p(*coords):
        return [(cx if i % 2 == 0 else cy) + v * escala
                for i, v in enumerate(coords)]

    grosor = 3 if escala > 0.7 else 1
    c.create_oval(p(-30, 20, 30, 34), fill="#8a5a26", outline="")
    c.create_polygon(p(0, -36, 22, -14, 15, 18, 0, 30, -15, 18, -22, -14),
                     fill="#c04cf0", outline="#4b0f6b", width=grosor)
    c.create_polygon(p(0, -36, 7, -12, 0, 30, -9, -12),
                     fill="#e59bff", outline="")
    c.create_line(p(-13, -16, -4, -27), fill="white", width=grosor)
    c.create_text(p(0, -45), text="META", fill="#4a2a0c",
                  font=(FUENTE_TITULO, -max(9, round(16 * escala))))


def dibujar_personaje(c, cx, cy, escala=1.0, etiqueta="agente",
                      piel="#f57c14", pelo="#d9381e", ropa="#2457c5"):
    """Dibuja el personaje (un marsupial), por defecto naranja.

    Reemplaza al dibujo anterior que tenga la misma etiqueta.
    """
    c.delete(etiqueta)
    if escala <= 0.05:
        return
    grosor = 2 if escala > 0.7 else 1

    def p(*coords):
        return [(cx if i % 2 == 0 else cy) + v * escala
                for i, v in enumerate(coords)]

    def ovalo(coords, color, borde="#3b1c05"):
        c.create_oval(p(*coords), fill=color, outline=borde, width=grosor,
                      tags=etiqueta)

    def poligono(coords, color, borde="#3b1c05"):
        c.create_polygon(p(*coords), fill=color, outline=borde, width=grosor,
                         tags=etiqueta)

    def linea(coords):
        c.create_line(p(*coords), fill="#3b1c05", width=grosor + 1,
                      tags=etiqueta)

    ovalo((-24, 30, -3, 42), "#d62f20")          # zapatos
    ovalo((3, 30, 24, 42), "#d62f20")
    poligono((-17, 14, 17, 14, 19, 33, 4, 33, 0, 25, -4, 33, -19, 33),
             ropa)                                # pantalón
    ovalo((-17, -2, 17, 23), piel)             # cuerpo
    ovalo((-34, 4, -18, 20), "#f4f4f4")           # guantes
    ovalo((18, 4, 34, 20), "#f4f4f4")
    poligono((-17, -19, -33, -44, -5, -31), piel)   # orejas
    poligono((17, -19, 33, -44, 5, -31), piel)
    poligono((-10, -28, -12, -47, -3, -37, 2, -52, 6, -36, 15, -44,
              10, -27), pelo)                # copete
    ovalo((-24, -34, 24, 6), piel)             # cabeza
    ovalo((-17, -13, 17, 8), "#ffd49a", "")       # hocico
    ovalo((-14, -25, -1, -9), "white")            # ojos
    ovalo((1, -25, 14, -9), "white")
    ovalo((-8, -20, -2, -12), "#1d8a3a", "")
    ovalo((2, -20, 8, -12), "#1d8a3a", "")
    linea((-15, -28, -3, -24))                    # cejas
    linea((15, -28, 3, -24))
    ovalo((-6, -11, 6, -3), "#2b1608", "")        # nariz
    poligono((-13, -1, 0, 3, 13, -1, 7, 6, -7, 6), "white")  # sonrisa
