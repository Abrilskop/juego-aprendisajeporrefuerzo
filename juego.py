"""Grilla 4x4: interfaz visual con estilo de aventura en la selva.

Ejecutar:  python juego.py
Controles: flechas o W A S D para moverse, ENTER para la siguiente fase,
           R para reiniciar.
"""

import math
import tkinter as tk

from dibujos import (FUENTE, FUENTE_TITULO, dibujar_cristal,
                     dibujar_personaje, dibujar_selva)
from entorno import INICIO, META, TAMANO, EntornoGrilla

ANCHO, ALTO = 600, 660
CASILLA = 112
ORIGEN_X = (ANCHO - CASILLA * TAMANO) // 2
ORIGEN_Y = 128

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

        dibujar_selva(self.lienzo, ANCHO, ALTO)
        self.dibujar_tablero()
        self.dibujar_botones()
        self.actualizar_marcador()
        dibujar_personaje(self.lienzo, *centro(self.entorno.estado))

    # ---------- escenario ----------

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
        dibujar_cristal(c, *centro(META))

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
        dibujar_personaje(self.lienzo, x, y - math.sin(math.pi * t) * 34)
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
        dibujar_personaje(self.lienzo, x, y + (1 - escala) * 20, escala)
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
        dibujar_personaje(self.lienzo, *centro(self.entorno.estado))


if __name__ == "__main__":
    ventana = tk.Tk()
    Juego(ventana)
    ventana.focus_force()
    ventana.mainloop()
