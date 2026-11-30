"""Grilla 4x4: interfaz visual con estilo de aventura en la selva.

Ejecutar:  python juego.py
Controles: flechas o W A S D para moverse, ENTER para la siguiente fase,
           R para reiniciar.
"""

import math
import random
import tkinter as tk

from entorno import INICIO, META, TAMANO, EntornoGrilla

ANCHO, ALTO = 600, 660
CASILLA = 112
ORIGEN_X = (ANCHO - CASILLA * TAMANO) // 2
ORIGEN_Y = 128
FUENTE = "Segoe UI"
FUENTE_TITULO = "Impact"

TECLAS = {
    "Up": "arriba", "w": "arriba",
    "Down": "abajo", "s": "abajo",
    "Left": "izquierda", "a": "izquierda",
    "Right": "derecha", "d": "derecha",
}


def centro(estado):
    """Centro en pantalla de la casilla (x, y); la fila 1 va abajo."""
    x, y = estado
    return (ORIGEN_X + (x - 0.5) * CASILLA,
            ORIGEN_Y + (TAMANO - y + 0.5) * CASILLA)


class Juego:
    def __init__(self, raiz):
        self.raiz = raiz
        self.entorno = EntornoGrilla()
        self.animando = False
        self.ultimo = "Encuentra el cristal en la casilla 4,4"

        raiz.title("Grilla de 4x4")
        raiz.resizable(False, False)
        self.lienzo = tk.Canvas(raiz, width=ANCHO, height=ALTO,
                                highlightthickness=0)
        self.lienzo.pack()
        raiz.bind("<Key>", self.al_pulsar)

        self.dibujar_selva()
        self.dibujar_tablero()
        self.dibujar_botones()
        self.actualizar_marcador()
        self.dibujar_agente(*centro(self.entorno.estado))

    # ---------- escenario ----------

    def dibujar_selva(self):
        c = self.lienzo
        for i in range(0, ALTO, 4):
            t = i / ALTO
            color = "#%02x%02x%02x" % (int(18 + 20 * t), int(92 - 55 * t),
                                       int(70 - 45 * t))
            c.create_rectangle(0, i, ANCHO, i + 4, fill=color, outline="")
        azar = random.Random(7)  # mismo follaje en cada ejecución
        for _ in range(110):
            izquierda = azar.random() < 0.5
            x = azar.uniform(-20, 55) if izquierda else azar.uniform(545, 620)
            y = azar.uniform(90, ALTO)
            self.hoja(x, y, azar.uniform(25, 60), azar.uniform(0, math.tau),
                      azar.choice(["#1f7a3a", "#2e9e47", "#14592c", "#56b84a"]))

    def hoja(self, x, y, largo, angulo, color):
        ux, uy = math.cos(angulo), math.sin(angulo)
        puntos = []
        for t, ancho in ((0, 0), (0.35, 0.28), (0.7, 0.2), (1, 0),
                         (0.7, -0.2), (0.35, -0.28)):
            puntos += [x + ux * largo * t - uy * largo * ancho,
                       y + uy * largo * t + ux * largo * ancho]
        self.lienzo.create_polygon(puntos, fill=color, outline="#0d3b1e",
                                   smooth=True)
        self.lienzo.create_line(x, y, x + ux * largo * 0.85,
                                y + uy * largo * 0.85, fill="#0d3b1e")

    def dibujar_tablero(self):
        c = self.lienzo
        lado = CASILLA * TAMANO
        c.create_rectangle(ORIGEN_X - 10, ORIGEN_Y - 10,
                           ORIGEN_X + lado + 10, ORIGEN_Y + lado + 10,
                           fill="#6b3f1d", outline="#2f1a0a", width=4)
        # Todas las casillas se dibujan igual: los obstáculos no se notan.
        for x in range(1, TAMANO + 1):
            for y in range(1, TAMANO + 1):
                cx, cy = centro((x, y))
                m = CASILLA / 2 - 2
                base = "#d9a85c" if (x + y) % 2 else "#c8934a"
                c.create_rectangle(cx - m, cy - m, cx + m, cy + m,
                                   fill=base, outline="#7a4a1f", width=2)
                c.create_line(cx - m + 4, cy + m - 4, cx - m + 4, cy - m + 4,
                              cx + m - 4, cy - m + 4, fill="#f2d095", width=3)
                c.create_line(cx - m + 4, cy + m - 4, cx + m - 4, cy + m - 4,
                              cx + m - 4, cy - m + 4, fill="#99662f", width=3)
                c.create_text(cx - m + 22, cy + m - 14, text=f"{x},{y}",
                              fill="#4a2a0c", font=(FUENTE, -13, "bold"))
        ix, iy = centro(INICIO)
        c.create_text(ix, iy - 40, text="INICIO", fill="#4a2a0c",
                      font=(FUENTE_TITULO, -16))
        self.dibujar_cristal(*centro(META))

    def dibujar_cristal(self, cx, cy):
        c = self.lienzo
        c.create_oval(cx - 30, cy + 20, cx + 30, cy + 34, fill="#8a5a26",
                      outline="")
        c.create_polygon(cx, cy - 36, cx + 22, cy - 14, cx + 15, cy + 18,
                         cx, cy + 30, cx - 15, cy + 18, cx - 22, cy - 14,
                         fill="#c04cf0", outline="#4b0f6b", width=3)
        c.create_polygon(cx, cy - 36, cx + 7, cy - 12, cx, cy + 30,
                         cx - 9, cy - 12, fill="#e59bff", outline="")
        c.create_line(cx - 13, cy - 16, cx - 4, cy - 27, fill="white", width=3)
        c.create_text(cx, cy - 45, text="META", fill="#4a2a0c",
                      font=(FUENTE_TITULO, -16))

    # ---------- personaje ----------

    def dibujar_agente(self, cx, cy, escala=1.0):
        """Dibuja el personaje (un marsupial naranja) centrado en (cx, cy)."""
        c = self.lienzo
        c.delete("agente")
        if escala <= 0.05:
            return

        def p(*coords):
            return [(cx if i % 2 == 0 else cy) + v * escala
                    for i, v in enumerate(coords)]

        def ovalo(coords, color, borde="#3b1c05"):
            c.create_oval(p(*coords), fill=color, outline=borde, width=2,
                          tags="agente")

        def poligono(coords, color, borde="#3b1c05"):
            c.create_polygon(p(*coords), fill=color, outline=borde, width=2,
                             tags="agente")

        naranja = "#f57c14"
        ovalo((-24, 30, -3, 42), "#d62f20")          # zapatos
        ovalo((3, 30, 24, 42), "#d62f20")
        poligono((-17, 14, 17, 14, 19, 33, 4, 33, 0, 25, -4, 33, -19, 33),
                 "#2457c5")                           # pantalón
        ovalo((-17, -2, 17, 23), naranja)             # cuerpo
        ovalo((-34, 4, -18, 20), "#f4f4f4")           # guantes
        ovalo((18, 4, 34, 20), "#f4f4f4")
        poligono((-17, -19, -33, -44, -5, -31), naranja)   # orejas
        poligono((17, -19, 33, -44, 5, -31), naranja)
        poligono((-10, -28, -12, -47, -3, -37, 2, -52, 6, -36, 15, -44,
                  10, -27), "#d9381e")                # copete
        ovalo((-24, -34, 24, 6), naranja)             # cabeza
        ovalo((-17, -13, 17, 8), "#ffd49a", "")       # hocico
        ovalo((-14, -25, -1, -9), "white")            # ojos
        ovalo((1, -25, 14, -9), "white")
        ovalo((-8, -20, -2, -12), "#1d8a3a", "")
        ovalo((2, -20, 8, -12), "#1d8a3a", "")
        c.create_line(p(-15, -28, -3, -24), fill="#3b1c05", width=3,
                      tags="agente")                  # cejas
        c.create_line(p(15, -28, 3, -24), fill="#3b1c05", width=3,
                      tags="agente")
        ovalo((-6, -11, 6, -3), "#2b1608", "")        # nariz
        poligono((-13, -1, 0, 3, 13, -1, 7, 6, -7, 6), "white")  # sonrisa

    # ---------- marcador y botones ----------

    def actualizar_marcador(self):
        c, e = self.lienzo, self.entorno
        c.delete("marcador")
        c.create_text(ANCHO / 2 + 3, 31, text="GRILLA DE 4x4", fill="#4a1d00",
                      font=(FUENTE_TITULO, -37), tags="marcador")
        c.create_text(ANCHO / 2, 28, text="GRILLA DE 4x4", fill="#ffb21c",
                      font=(FUENTE_TITULO, -37), tags="marcador")
        c.create_rectangle(ORIGEN_X - 10, 58, ANCHO - ORIGEN_X + 10, 108,
                           fill="#2f1a0a", outline="#ffb21c", width=2,
                           tags="marcador")
        c.create_oval(86, 68, 116, 98, fill="#ffcf2e", outline="#a86d00",
                      width=3, tags="marcador")
        c.create_text(101, 83, text="$", fill="#7a4d00",
                      font=(FUENTE, -17, "bold"), tags="marcador")
        c.create_text(126, 83, anchor="w", text=f"Monedas: {e.monedas}",
                      fill="#ffe27a", font=(FUENTE_TITULO, -27),
                      tags="marcador")
        c.create_text(ANCHO - 82, 83, anchor="e",
                      text=(f"Fase {e.fase}   Pasos {e.pasos}   "
                            f"Estado {e.estado[0]},{e.estado[1]}"),
                      fill="white", font=(FUENTE, -15, "bold"), tags="marcador")
        c.create_text(ANCHO / 2, 594, text=self.ultimo, fill="white",
                      font=(FUENTE, -15, "bold"), tags="marcador")

    def dibujar_botones(self):
        botones = [("◀ Izquierda", "izquierda"), ("▲ Adelante", "arriba"),
                   ("▼ Atrás", "abajo"), ("Derecha ▶", "derecha")]
        for i, (texto, accion) in enumerate(botones):
            boton = tk.Button(
                self.raiz, text=texto, takefocus=0, cursor="hand2",
                font=(FUENTE, -13, "bold"), bg="#ffb21c", fg="#3b1c05",
                activebackground="#ffd066", relief="raised", bd=3,
                command=lambda a=accion: self.mover(a))
            self.lienzo.create_window(111 + i * 126, 630, window=boton,
                                      width=116, height=34)

    # ---------- juego ----------

    def al_pulsar(self, evento):
        tecla = evento.keysym if len(evento.keysym) > 1 else evento.keysym.lower()
        if tecla in TECLAS:
            self.mover(TECLAS[tecla])
        elif tecla == "r" or (tecla == "Return" and self.entorno.terminado):
            self.nueva_fase()

    def mover(self, accion):
        if self.animando or self.entorno.terminado:
            return
        origen = centro(self.entorno.estado)
        _, recompensa, _, info = self.entorno.paso(accion)
        destino = centro(self.entorno.estado)
        if info["choco_pared"]:
            self.ultimo = f"¡Pared! Recompensa del paso: {recompensa}"
        else:
            self.ultimo = f"Recompensa del paso: {recompensa:+d}"
        self.animando = True
        self.animar_salto(origen, destino, 0)

    def animar_salto(self, origen, destino, cuadro, total=12):
        t = cuadro / total
        x = origen[0] + (destino[0] - origen[0]) * t
        y = origen[1] + (destino[1] - origen[1]) * t
        self.dibujar_agente(x, y - math.sin(math.pi * t) * 34)
        if cuadro < total:
            self.raiz.after(16, self.animar_salto, origen, destino, cuadro + 1)
            return
        self.actualizar_marcador()
        self.lienzo.tag_raise("agente")
        resultado = self.entorno.resultado
        if resultado == "caida":
            self.animar_caida(destino, 0)
        else:
            self.animando = False
            if resultado:
                self.mostrar_final()

    def animar_caida(self, punto, cuadro, total=26):
        """El hoyo solo aparece en el momento en que el agente cae en él."""
        c = self.lienzo
        x, y = punto
        c.delete("hoyo")
        radio = 46 * min(1.0, cuadro / 8)
        c.create_oval(x - radio, y - radio * 0.75, x + radio, y + radio * 0.75,
                      fill="#120801", outline="#5a3312", width=4, tags="hoyo")
        escala = 1 - max(0, cuadro - 6) / (total - 6)
        self.dibujar_agente(x, y + (1 - escala) * 20, escala)
        if cuadro < total:
            self.raiz.after(30, self.animar_caida, punto, cuadro + 1)
        else:
            self.animando = False
            self.mostrar_final()

    def mostrar_final(self):
        e = self.entorno
        titulo, color = {
            "meta": ("¡CRISTAL ENCONTRADO!", "#7dff6b"),
            "caida": ("¡TE CAÍSTE!", "#ff6b52"),
            "sin_monedas": ("¡SIN MONEDAS!", "#ff6b52"),
        }[e.resultado]
        c = self.lienzo
        c.create_rectangle(90, 260, ANCHO - 90, 450, fill="#2f1a0a",
                           outline="#ffb21c", width=5, tags="final")
        c.create_text(ANCHO / 2, 297, text=titulo, fill=color,
                      font=(FUENTE_TITULO, -35), tags="final")
        c.create_text(
            ANCHO / 2, 361, fill="white", justify="center",
            font=(FUENTE, -17, "bold"), tags="final",
            text=(f"Monedas finales: {e.monedas}\n"
                  f"Puntaje de la fase (recompensa): {e.recompensa_total:+d}\n"
                  f"Pasos: {e.pasos}"))
        c.create_text(ANCHO / 2, 423, text="Presiona ENTER para la siguiente fase",
                      fill="#ffe27a", font=(FUENTE, -15), tags="final")

    def nueva_fase(self):
        if self.animando:
            return
        self.entorno.reiniciar()
        self.ultimo = "Nueva fase: monedas reiniciadas"
        self.lienzo.delete("final", "hoyo")
        self.actualizar_marcador()
        self.dibujar_agente(*centro(self.entorno.estado))


if __name__ == "__main__":
    ventana = tk.Tk()
    Juego(ventana)
    ventana.focus_force()
    ventana.mainloop()
