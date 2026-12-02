"""Duelo: tú contra una IA que aprende por refuerzo.

Ejecutar:  python duelo.py

Los dos juegan a la vez en el mismo mapa, con los obstáculos ocultos y las
mismas reglas. Gana quien consiga primero la ruta más corta a la meta.
"""

import math
import time
import tkinter as tk

from agente import AgenteQ
from dibujos import (FUENTE, FUENTE_TITULO, dibujar_cristal,
                     dibujar_personaje, dibujar_selva)
from entorno import EntornoGrilla
from entrenar import (ALTO, ANCHO, BORDE, CLARO, PANEL, PantallaInicio,
                      boton)

# segundos por paso de la IA en una grilla 4x4
DIFICULTADES = {"Fácil": 0.35, "Normal": 0.18, "Difícil": 0.08}
EPISODIOS_EXPLORACION = 100   # cuánto tarda la IA en dejar de explorar

TECLAS = {
    "Up": "arriba", "w": "arriba",
    "Down": "abajo", "s": "abajo",
    "Left": "izquierda", "a": "izquierda",
    "Right": "derecha", "d": "derecha",
}

ZONA = 420                    # tamaño de cada tablero
ZONA_Y = 142
ASPECTO_IA = {"piel": "#9b4fd0", "pelo": "#35d0e0", "ropa": "#2f2f3d"}


def espera_ia(dificultad, columnas, filas):
    """Segundos por paso. En grillas grandes la IA necesita muchos más pasos,
    así que se mueve más rápido para que el duelo no se haga eterno."""
    return DIFICULTADES[dificultad] * math.sqrt(16 / (columnas * filas))


class Tablero:
    """Dibujo de un tablero y de su personaje dentro del lienzo común."""

    def __init__(self, lienzo, entorno, zona_x, nombre, color_ruta, aspecto):
        self.lienzo = lienzo
        self.entorno = entorno
        self.nombre = nombre
        self.color_ruta = color_ruta
        self.aspecto = aspecto
        self.lado = ZONA // max(entorno.columnas, entorno.filas)
        self.x = zona_x + (ZONA - self.lado * entorno.columnas) / 2
        self.y = ZONA_Y + (ZONA - self.lado * entorno.filas) / 2
        self.escala = self.lado / 112 * 0.92
        self.dibujar()
        self.colocar(self.centro(entorno.inicio))

    def centro(self, casilla):
        x, y = casilla
        return (self.x + (x - 0.5) * self.lado,
                self.y + (self.entorno.filas - y + 0.5) * self.lado)

    def dibujar(self):
        c, e, m = self.lienzo, self.entorno, self.lado / 2 - 1
        c.create_rectangle(self.x - 5, self.y - 5,
                           self.x + self.lado * e.columnas + 5,
                           self.y + self.lado * e.filas + 5,
                           fill="#6b3f1d", outline=PANEL, width=3)
        for x in range(1, e.columnas + 1):
            for y in range(1, e.filas + 1):
                cx, cy = self.centro((x, y))
                base = "#d9a85c" if (x + y) % 2 else "#c8934a"
                c.create_rectangle(cx - m, cy - m, cx + m, cy + m, fill=base,
                                   outline="#7a4a1f")
                c.create_text(cx - m + 3, cy + m - 1, anchor="sw",
                              text=f"{x},{y}", fill="#4a2a0c",
                              font=(FUENTE, -max(9, round(self.lado * 0.12))))
        dibujar_cristal(c, *self.centro(e.meta), self.lado / 112)

    def colocar(self, punto, escala=1.0):
        dibujar_personaje(self.lienzo, punto[0], punto[1],
                          self.escala * escala, etiqueta=self.nombre,
                          **self.aspecto)

    def saltar(self, origen, destino, duracion):
        """Generador de cuadros; cada valor son los segundos a esperar."""
        a, b = self.centro(origen), self.centro(destino)
        cuadros = max(1, min(9, int(duracion / 0.016)))
        for cuadro in range(1, cuadros + 1):
            t = cuadro / cuadros
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            self.colocar((x, y - math.sin(math.pi * t) * self.lado * 0.3))
            yield duracion / cuadros

    def hoyo(self, casilla, tamano=1.0, etiqueta=None):
        cx, cy = self.centro(casilla)
        r = self.lado * 0.40 * tamano
        self.lienzo.create_oval(cx - r, cy - r * 0.75, cx + r, cy + r * 0.75,
                                fill="#120801", outline="#5a3312", width=3,
                                tags=etiqueta or f"hoyo_{self.nombre}")

    def caer(self, casilla, duracion):
        """El hoyo solo se ve mientras el personaje cae en él."""
        cuadros = max(3, min(14, int(duracion / 0.025)))
        for cuadro in range(1, cuadros + 1):
            self.lienzo.delete(f"hoyo_{self.nombre}")
            self.hoyo(casilla, min(1, 3 * cuadro / cuadros))
            self.colocar(self.centro(casilla), 1 - cuadro / cuadros)
            yield duracion / cuadros
        yield duracion * 0.5
        self.lienzo.delete(f"hoyo_{self.nombre}")

    def mostrar_ruta(self, ruta):
        puntos = [v for casilla in ruta for v in self.centro(casilla)]
        self.lienzo.create_line(puntos, fill=self.color_ruta, capstyle="round",
                                joinstyle="round",
                                width=max(4, self.lado // 9))


class PantallaDueloInicio(PantallaInicio):
    TITULO = "TÚ  VS  LA IA"
    BOTON = "¡COMENZAR DUELO!"
    EXTRA = ("dificultad", "Dificultad de la IA")

    def sugerencias(self, columnas, filas):
        # Mapa al azar para que tampoco tú conozcas los obstáculos.
        return {"posiciones": "",
                "cantidad": str(max(1, round(columnas * filas * 0.2))),
                "dificultad": "Normal"}

    def crear_campo_extra(self, caja, opciones):
        menu = tk.OptionMenu(caja, self.variables["dificultad"], *DIFICULTADES)
        menu.config(width=12, font=(FUENTE, -15), takefocus=0,
                    highlightthickness=0)
        return menu

    def leer_extra(self):
        return self.variables["dificultad"].get()


class PantallaDuelo(tk.Frame):
    def __init__(self, raiz, entorno, dificultad, al_repetir, al_salir):
        super().__init__(raiz)
        self.raiz = raiz
        self.dificultad = dificultad
        self.espera = espera_ia(dificultad, entorno.columnas, entorno.filas)
        self.minimo = len(entorno.ruta_mas_corta()) - 1

        # Cada jugador tiene su propia copia del mismo mapa.
        self.mio = entorno
        self.rival = EntornoGrilla(entorno.columnas, entorno.filas,
                                   entorno.obstaculos, entorno.monedas_iniciales)
        self.agente = AgenteQ(self.rival, EPISODIOS_EXPLORACION)
        self.mi_mejor = None          # (pasos, orden de llegada, ruta)
        self.ia_mejor = None
        self.logros = 0               # para saber quién lo logró antes
        self.mi_recorrido = [self.mio.inicio]

        self.iniciado = False
        self.pausado = False
        self.terminado = False
        self.segundos = 0.0
        self.reloj = time.perf_counter()
        self.tapar = tk.BooleanVar(self, False)

        self.lienzo = tk.Canvas(self, width=ANCHO, height=ALTO,
                                highlightthickness=0)
        self.lienzo.pack()
        dibujar_selva(self.lienzo, ANCHO, ALTO, margen=0)
        self.crear_paneles()
        self.tablero_mio = Tablero(self.lienzo, self.mio, 50, "tu",
                                   "#29e0ff", {})
        self.tablero_ia = Tablero(self.lienzo, self.rival, 630, "ia",
                                  "#ffe600", ASPECTO_IA)
        self.crear_controles(al_repetir, al_salir)

        # cada actor: [generador de su animación, momento del próximo cuadro]
        self.turno_mio = [None, 0.0]
        self.turno_ia = [self.jugar_ia(), 0.0]

        raiz.unbind("<Return>")
        raiz.bind("<Key>", self.al_pulsar)
        self.lienzo.focus_set()      # para que las flechas respondan
        self.actualizar_paneles()
        self.pendiente = self.after(15, self.ciclo)

    def destroy(self):
        self.after_cancel(self.pendiente)
        self.raiz.unbind("<Key>")
        super().destroy()

    # ---------- construcción ----------

    def caja(self, x1, y1, x2, y2, borde=BORDE, etiqueta="caja"):
        self.lienzo.create_rectangle(x1, y1, x2, y2, fill=PANEL,
                                     outline=borde, width=2, tags=etiqueta)

    def crear_paneles(self):
        c, e = self.lienzo, self.mio
        c.create_text(ANCHO / 2, 24, fill=BORDE, font=(FUENTE_TITULO, -28),
                      text=f"TÚ  VS  LA IA  ·  GRILLA {e.columnas}x{e.filas}")
        c.create_text(260, 52, text="TÚ", fill="#29e0ff",
                      font=(FUENTE_TITULO, -20))
        c.create_text(840, 52, text="TU RIVAL (Q-LEARNING)", fill="#d79bff",
                      font=(FUENTE_TITULO, -20))
        self.caja(20, 68, 500, 126, "#29e0ff")
        self.caja(600, 68, 1080, 126, "#d79bff")
        self.marcadores = [
            c.create_text(x, y, fill="white", font=(FUENTE, -15, "bold"))
            for x in (260, 840) for y in (84, 108)]
        c.create_text(550, 330, text="VS", fill=BORDE,
                      font=(FUENTE_TITULO, -48))
        self.reloj_texto = c.create_text(550, 380, fill=CLARO,
                                         font=(FUENTE, -16, "bold"))
        self.caja(20, 576, 500, 652, etiqueta="abajo")
        self.caja(600, 576, 1080, 652, etiqueta="abajo")
        self.mensaje_mio, self.mensaje_ia = (
            c.create_text(x, 614, fill="white", justify="center", width=460,
                          font=(FUENTE, -14, "bold"))
            for x in (260, 840))
        c.itemconfigure(self.mensaje_mio, text=(
            "Muévete con las flechas o W A S D.\n"
            "El duelo empieza con tu primer movimiento."))
        c.itemconfigure(self.mensaje_ia, text=(
            "La IA no conoce el mapa:\naprenderá probando, igual que tú."))

    def crear_controles(self, al_repetir, al_salir):
        barra = tk.Frame(self, bg=PANEL, height=50)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        self.boton_pausa = boton(barra, "⏸ Pausar", self.alternar_pausa, 13)
        self.boton_pausa.pack(side="left", padx=(20, 10))
        tk.Label(barra, text=f"IA: {self.dificultad}", bg=PANEL, fg="white",
                 font=(FUENTE, -14, "bold")).pack(side="left", padx=8)
        tk.Checkbutton(
            barra, text="Tapar a la IA (para no copiarle)", variable=self.tapar,
            command=self.alternar_tapa, takefocus=0, bg=PANEL, fg="white",
            selectcolor=PANEL, activebackground=PANEL,
            activeforeground="white", font=(FUENTE, -14),
        ).pack(side="left", padx=10)
        boton(barra, "Nuevo duelo", al_salir, 12).pack(side="right",
                                                       padx=(6, 20))
        boton(barra, "Repetir mapa", al_repetir, 12).pack(side="right", padx=6)
        self.boton_fin = boton(barra, "🏁 Terminar duelo", self.terminar, 16)
        self.boton_fin.pack(side="right", padx=6)

    # ---------- controles ----------

    def alternar_pausa(self):
        if self.terminado:
            return
        self.pausado = not self.pausado
        self.boton_pausa.config(
            text="▶ Continuar" if self.pausado else "⏸ Pausar")

    def alternar_tapa(self):
        self.lienzo.delete("tapa")
        if self.tapar.get() and not self.terminado:
            self.lienzo.create_rectangle(622, ZONA_Y - 8, 1058,
                                         ZONA_Y + ZONA + 8, fill="#241338",
                                         outline="#d79bff", width=3,
                                         tags="tapa")
            self.lienzo.create_text(
                840, ZONA_Y + ZONA / 2, fill="#d79bff", justify="center",
                font=(FUENTE_TITULO, -26), tags="tapa",
                text="LA IA ESTÁ JUGANDO\nSIN QUE LA VEAS")

    def al_pulsar(self, evento):
        tecla = evento.keysym
        if len(tecla) == 1:
            tecla = tecla.lower()
        if tecla == "space":
            self.alternar_pausa()
        elif tecla in TECLAS:
            self.mover(TECLAS[tecla])

    def mover(self, accion):
        """Movimiento tuyo; se ignora mientras tu personaje está en el aire."""
        if self.pausado or self.terminado or self.turno_mio[0] is not None:
            return
        if not self.iniciado:
            self.iniciado = True
            self.turno_ia[1] = time.perf_counter()
            self.lienzo.itemconfigure(self.mensaje_ia, text="¡La IA ya está jugando!")
        self.turno_mio = [self.jugar_paso(accion), 0.0]

    # ---------- turnos ----------

    def ciclo(self):
        ahora = time.perf_counter()
        corriendo = self.iniciado and not self.pausado and not self.terminado
        if corriendo:
            self.segundos += ahora - self.reloj
        self.reloj = ahora
        if corriendo:
            for turno in (self.turno_mio, self.turno_ia):
                if self.terminado:
                    break
                if turno[0] is not None and ahora >= turno[1]:
                    try:
                        turno[1] = ahora + next(turno[0])
                    except StopIteration:
                        turno[0] = None
            self.lienzo.tag_raise("tapa")
        self.actualizar_paneles()
        self.pendiente = self.after(15, self.ciclo)

    def jugar_paso(self, accion):
        c, e = self.lienzo, self.mio
        origen = e.estado
        destino, recompensa, terminado, info = e.paso(accion)
        self.mi_recorrido.append(destino)
        yield from self.tablero_mio.saltar(origen, destino, 0.12)
        pared = "¡Pared!  " if info["choco_pared"] else ""
        c.itemconfigure(self.mensaje_mio,
                        text=f"{pared}Recompensa del paso: {recompensa:+d}")
        if not terminado:
            return

        resultado = info["resultado"]
        if resultado == "meta":
            texto = (f"¡Llegaste a la meta en {e.pasos} pasos!  "
                     f"Puntaje {e.recompensa_total:+d}")
            if self.mi_mejor is None or e.pasos < self.mi_mejor[0]:
                self.logros += 1
                self.mi_mejor = (e.pasos, self.logros, list(self.mi_recorrido))
            if e.pasos == self.minimo:
                c.itemconfigure(self.mensaje_mio, text=texto)
                self.terminar("tu")
                return
            texto += "\n¿Habrá una ruta más corta? ¡Sigue intentando!"
        elif resultado == "caida":
            texto = f"¡Te caíste en {destino[0]},{destino[1]}!  Monedas: 0"
        else:
            texto = "¡Te quedaste sin monedas!"
        c.itemconfigure(self.mensaje_mio, text=texto)
        if resultado == "caida":
            yield from self.tablero_mio.caer(destino, 0.5)
        yield 0.7
        e.reiniciar()
        self.mi_recorrido = [e.inicio]
        self.tablero_mio.colocar(self.tablero_mio.centro(e.inicio))

    def jugar_ia(self):
        """La IA aprende paso a paso, sin parar, mientras dura el duelo."""
        while True:
            suceso = self.agente.entrenar_paso()
            yield from self.tablero_ia.saltar(
                suceso["origen"], suceso["destino"], self.espera)
            if not suceso["terminado"]:
                continue

            resultado = {"meta": "llegó a la meta", "caida": "se cayó",
                         "sin_monedas": "se quedó sin monedas"}
            self.lienzo.itemconfigure(self.mensaje_ia, text=(
                f"Intento {self.agente.episodios}: "
                f"{resultado[suceso['resultado']]}  ·  "
                f"puntaje {self.rival.recompensa_total:+d}"))
            ruta = self.agente.ruta_aprendida()
            if ruta and (self.ia_mejor is None or len(ruta) - 1 < self.ia_mejor[0]):
                self.logros += 1
                self.ia_mejor = (len(ruta) - 1, self.logros, ruta)
                if len(ruta) - 1 == self.minimo:
                    self.terminar("ia")
                    return
            if suceso["resultado"] == "caida":
                yield from self.tablero_ia.caer(suceso["destino"],
                                                max(0.15, self.espera * 1.5))
            else:
                yield self.espera
            self.tablero_ia.colocar(self.tablero_ia.centro(self.rival.inicio))
            yield self.espera

    # ---------- marcador y final ----------

    def actualizar_paneles(self):
        c, e, a = self.lienzo, self.mio, self.agente
        mia = "—" if self.mi_mejor is None else f"{self.mi_mejor[0]} pasos"
        suya = "—" if self.ia_mejor is None else f"{self.ia_mejor[0]} pasos"
        textos = [
            f"Monedas: {e.monedas}    Pasos: {e.pasos}    Intento: {e.fase}",
            f"Tu mejor ruta: {mia}",
            f"Monedas: {self.rival.monedas}    Pasos: {self.rival.pasos}    "
            f"Intento: {self.rival.fase}",
            f"Mejor ruta aprendida: {suya}",
        ]
        for item, texto in zip(self.marcadores, textos):
            c.itemconfigure(item, text=texto)
        minutos, segundos = divmod(int(self.segundos), 60)
        c.itemconfigure(self.reloj_texto,
                        text="PAUSA" if self.pausado else f"{minutos}:{segundos:02d}")

    def decidir(self):
        """Gana la ruta más corta; si empatan, quien la consiguió antes."""
        marcas = [(m[0], m[1], quien) for m, quien in
                  ((self.mi_mejor, "tu"), (self.ia_mejor, "ia")) if m]
        return min(marcas)[2] if marcas else None

    def terminar(self, ganador=None):
        if self.terminado:
            return
        self.terminado = True
        ganador = ganador or self.decidir()
        c = self.lienzo
        self.boton_pausa.config(state="disabled")
        self.boton_fin.config(state="disabled")
        c.delete("tapa", "hoyo_tu", "hoyo_ia")

        # Al final se revela el mapa y la mejor ruta de cada uno.
        for tablero, marca in ((self.tablero_mio, self.mi_mejor),
                               (self.tablero_ia, self.ia_mejor)):
            for casilla in tablero.entorno.obstaculos:
                tablero.hoyo(casilla, etiqueta="revelado")
            c.delete(tablero.nombre)
            if marca:
                tablero.mostrar_ruta(marca[2])
                tablero.colocar(tablero.centro(marca[2][-1]))
        self.actualizar_paneles()

        titulo, color = {
            "tu": ("🏆 ¡GANASTE! Tienes la mejor ruta", "#7dff6b"),
            "ia": ("🤖 GANA LA IA: aprendió la mejor ruta", "#d79bff"),
            None: ("NADIE LOGRÓ UNA RUTA A LA META", "#ff8a75"),
        }[ganador]

        def resumen(nombre, marca, intentos, sin_ruta):
            ruta = sin_ruta if marca is None else f"{marca[0]} pasos"
            return f"{nombre}: {ruta} ({intentos} intentos)"

        c.delete("abajo")
        c.itemconfigure(self.mensaje_mio, state="hidden")
        c.itemconfigure(self.mensaje_ia, state="hidden")
        self.caja(20, 572, 1080, 654)
        c.create_text(550, 594, text=titulo, fill=color,
                      font=(FUENTE_TITULO, -24))
        c.create_text(
            550, 619, fill="white", font=(FUENTE, -14, "bold"),
            text=(resumen("Tú", self.mi_mejor, self.mio.fase,
                          "no llegaste a la meta") + "     ·     "
                  + resumen("IA", self.ia_mejor, self.agente.episodios,
                            "aún no aprendió una ruta")))
        c.create_text(
            550, 640, fill=CLARO, font=(FUENTE, -13), text=(
                f"La ruta más corta posible tenía {self.minimo} pasos.  "
                "Celeste: tu ruta  ·  Amarillo: ruta de la IA"))


class Aplicacion:
    def __init__(self, raiz):
        self.raiz = raiz
        self.pantalla = None
        self.valores = None
        raiz.title("Grilla · Tú contra la IA")
        raiz.resizable(False, False)
        self.inicio()

    def cambiar(self, pantalla):
        if self.pantalla is not None:
            self.pantalla.destroy()
        self.pantalla = pantalla
        pantalla.pack()

    def inicio(self):
        self.cambiar(PantallaDueloInicio(self.raiz, self.duelo, self.valores))

    def duelo(self, entorno, dificultad, valores):
        self.valores = valores

        def repetir():
            copia = EntornoGrilla(entorno.columnas, entorno.filas,
                                  entorno.obstaculos, entorno.monedas_iniciales)
            self.duelo(copia, dificultad, valores)

        self.cambiar(PantallaDuelo(self.raiz, entorno, dificultad, repetir,
                                   self.inicio))


if __name__ == "__main__":
    ventana = tk.Tk()
    Aplicacion(ventana)
    ventana.focus_force()
    ventana.mainloop()
