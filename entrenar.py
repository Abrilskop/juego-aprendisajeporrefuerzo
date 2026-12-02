"""Grilla con aprendizaje por refuerzo, con la simulación en vivo.

Ejecutar:  python entrenar.py
1. Elige el tamaño de la grilla.
2. Mira cómo el agente aprende (cambia la velocidad cuando quieras).
3. Al terminar se muestra la mejor ruta que encontró.
"""

import math
import re
import time
import tkinter as tk
from collections import deque

from agente import AgenteQ, episodios_sugeridos
from dibujos import (FUENTE, FUENTE_TITULO, dibujar_cristal,
                     dibujar_personaje, dibujar_selva)
from entorno import (COSTO_PASO, MONEDAS_INICIALES, RECOMPENSA_META,
                     EntornoGrilla, generar_obstaculos)

ANCHO, ALTO = 1100, 660
MAXIMO_LADO = 10
OBSTACULOS_CLASICOS = "2,2 3,3"

PANEL = "#2f1a0a"
BORDE = "#ffb21c"
CLARO = "#ffe27a"
NOMBRES = {"meta": "meta", "caida": "caída", "sin_monedas": "sin monedas"}


def mezclar(color_a, color_b, t):
    """Color intermedio entre dos colores #rrggbb (t entre 0 y 1)."""
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def leer_posiciones(texto):
    """Convierte "2,2 3,3" en {(2, 2), (3, 3)}."""
    patron = r"(\d+)\s*,\s*(\d+)"
    sobrante = re.sub(r"[\s;()]", "", re.sub(patron, "", texto))
    if sobrante:
        raise ValueError("Escribe las posiciones así: 2,2 3,3")
    posiciones = {(int(x), int(y)) for x, y in re.findall(patron, texto)}
    if not posiciones:
        raise ValueError("Escribe las posiciones así: 2,2 3,3")
    return posiciones


def boton(padre, texto, accion, ancho=16):
    return tk.Button(padre, text=texto, command=accion, width=ancho,
                     takefocus=0, cursor="hand2", font=(FUENTE, -14, "bold"),
                     bg=BORDE, fg="#3b1c05", activebackground="#ffd066", bd=3)


class PantallaInicio(tk.Frame):
    """Pregunta cómo será la grilla."""

    TITULO = "¿DE CUÁNTO POR CUÁNTO?"
    BOTON = "CREAR GRILLA Y ENTRENAR"
    # último campo del formulario (cambia según el modo de juego)
    EXTRA = ("episodios", "Episodios de entrenamiento")

    def __init__(self, raiz, al_crear, valores=None):
        super().__init__(raiz)
        self.al_crear = al_crear
        lienzo = tk.Canvas(self, width=ANCHO, height=ALTO + 50,
                           highlightthickness=0)
        lienzo.pack()
        dibujar_selva(lienzo, ANCHO, ALTO + 50, margen=200)
        lienzo.create_text(ANCHO / 2 + 3, 63, text=self.TITULO,
                           fill="#4a1d00", font=(FUENTE_TITULO, -46))
        lienzo.create_text(ANCHO / 2, 60, text=self.TITULO,
                           fill=BORDE, font=(FUENTE_TITULO, -46))
        dibujar_personaje(lienzo, 190, 340, 2.2)

        iniciales = valores or {
            "columnas": "4", "filas": "4",
            "monedas": str(MONEDAS_INICIALES), **self.sugerencias(4, 4)}
        self.variables = {k: tk.StringVar(self, v) for k, v in iniciales.items()}

        caja = tk.Frame(lienzo, bg=PANEL, padx=30, pady=22,
                        highlightbackground=BORDE, highlightthickness=3)
        campos = [
            ("columnas", f"Columnas (ancho, 2 a {MAXIMO_LADO})"),
            ("filas", f"Filas (alto, 2 a {MAXIMO_LADO})"),
            ("posiciones", "Obstáculos ocultos en (vacío = al azar)"),
            ("cantidad", "Cantidad de obstáculos al azar"),
            ("monedas", "Monedas iniciales"),
            self.EXTRA,
        ]
        for fila, (clave, texto) in enumerate(campos):
            tk.Label(caja, text=texto, bg=PANEL, fg="white",
                     font=(FUENTE, -16)).grid(row=fila, column=0, sticky="w",
                                              pady=6, padx=(0, 20))
            opciones = {"textvariable": self.variables[clave], "width": 14,
                        "font": (FUENTE, -17), "justify": "center"}
            if clave in ("columnas", "filas"):
                # Spinbox pisa el valor al crearse: se restaura después.
                valor = self.variables[clave].get()
                campo = tk.Spinbox(caja, from_=2, to=MAXIMO_LADO, **opciones)
                self.variables[clave].set(valor)
            elif clave == self.EXTRA[0]:
                campo = self.crear_campo_extra(caja, opciones)
            else:
                campo = tk.Entry(caja, **opciones)
            campo.grid(row=fila, column=1, pady=6)

        self.error = tk.Label(caja, text="", bg=PANEL, fg="#ff8a75",
                              font=(FUENTE, -14, "bold"), wraplength=440,
                              height=2)
        self.error.grid(row=len(campos), column=0, columnspan=2)
        boton(caja, self.BOTON, self.crear, 30).grid(
            row=len(campos) + 1, column=0, columnspan=2, pady=(4, 0))
        lienzo.create_window(ANCHO / 2 + 80, 350, window=caja)
        lienzo.create_text(
            ANCHO / 2, 640, fill=CLARO, font=(FUENTE, -15),
            text="Inicio en 1,1  ·  Meta en la esquina opuesta  ·  "
                 "Paso -1  ·  Obstáculo -50  ·  Meta +100")

        for clave in ("columnas", "filas"):
            self.variables[clave].trace_add("write", self.cambio_tamano)
        raiz.bind("<Return>", lambda _: self.crear())

    def sugerencias(self, columnas, filas):
        """Valores propuestos para un tamaño de grilla."""
        clasica = (columnas, filas) == (4, 4)
        return {
            "posiciones": OBSTACULOS_CLASICOS if clasica else "",
            "cantidad": "2" if clasica else str(int(columnas * filas * 0.15)),
            "episodios": str(episodios_sugeridos(columnas, filas)),
        }

    def crear_campo_extra(self, caja, opciones):
        return tk.Entry(caja, **opciones)

    def leer_extra(self):
        return self.numero("episodios", "Episodios", 10, 100000)

    def cambio_tamano(self, *_):
        """Al cambiar el tamaño, propone valores adecuados."""
        try:
            columnas = int(self.variables["columnas"].get())
            filas = int(self.variables["filas"].get())
        except ValueError:
            return
        if not (2 <= columnas <= MAXIMO_LADO and 2 <= filas <= MAXIMO_LADO):
            return
        for clave, valor in self.sugerencias(columnas, filas).items():
            if clave != "dificultad":   # la dificultad no depende del tamaño
                self.variables[clave].set(valor)

    def numero(self, clave, nombre, minimo, maximo):
        try:
            valor = int(self.variables[clave].get())
        except ValueError:
            raise ValueError(f"{nombre}: escribe un número entero.") from None
        if not minimo <= valor <= maximo:
            raise ValueError(f"{nombre}: debe estar entre {minimo} y {maximo}.")
        return valor

    def crear(self):
        try:
            columnas = self.numero("columnas", "Columnas", 2, MAXIMO_LADO)
            filas = self.numero("filas", "Filas", 2, MAXIMO_LADO)
            monedas = self.numero("monedas", "Monedas", 1, 1000)
            extra = self.leer_extra()
            texto = self.variables["posiciones"].get().strip()
            if texto:
                obstaculos = leer_posiciones(texto)
            else:
                cantidad = self.numero("cantidad", "Obstáculos", 0,
                                       columnas * filas - 2)
                obstaculos = generar_obstaculos(columnas, filas, cantidad, monedas)
            entorno = EntornoGrilla(columnas, filas, obstaculos, monedas)
            if not entorno.se_puede_ganar():
                raise ValueError("Con esos obstáculos y monedas no se puede "
                                 "llegar a la meta.")
        except ValueError as problema:
            self.error.config(text=str(problema))
            return
        valores = {k: v.get() for k, v in self.variables.items()}
        self.al_crear(entorno, extra, valores)


class PantallaEntrenamiento(tk.Frame):
    """Simulación en vivo, lo aprendido por el agente y la mejor ruta."""

    # zona del tablero en vivo
    ZONA_X, ZONA_Y, ZONA = 20, 66, 480
    # zona del mapa de lo aprendido
    MAPA_X, MAPA_Y, MAPA = 520, 184, 270
    # zona de la gráfica
    GX1, GY1, GX2, GY2 = 520, 490, 1080, 650

    def __init__(self, raiz, entorno, episodios, al_salir):
        super().__init__(raiz)
        self.raiz = raiz
        self.entorno = entorno
        self.tanda = episodios
        self.agente = AgenteQ(entorno, episodios)

        self.modo = "entrenando"     # "entrenando", "ruta" o "fin"
        self.pausado = False
        self.animacion = None        # generador de cuadros en curso
        self.estela = [entorno.inicio]
        self.registro = deque(maxlen=9)
        self.medias = []             # promedio móvil para la gráfica
        self.suma_movil = 0
        self.dibujados = -1
        self.velocidad = tk.StringVar(self, "normal")
        self.revelar = tk.BooleanVar(self, False)

        columnas, filas = entorno.columnas, entorno.filas
        self.lado = self.ZONA // max(columnas, filas)
        self.tx = self.ZONA_X + (self.ZONA - self.lado * columnas) / 2
        self.ty = self.ZONA_Y + (self.ZONA - self.lado * filas) / 2
        self.escala = self.lado / 112

        self.lienzo = tk.Canvas(self, width=ANCHO, height=ALTO,
                                highlightthickness=0)
        self.lienzo.pack()
        dibujar_selva(self.lienzo, ANCHO, ALTO, margen=0)
        self.crear_paneles()
        self.crear_tablero()
        self.crear_mapa()
        self.crear_controles(al_salir)
        self.colocar_agente(self.centro(entorno.inicio))
        self.actualizar_paneles()

        raiz.unbind("<Return>")
        raiz.bind("<space>", lambda _: self.alternar())
        self.pendiente = self.after(300, self.ciclo)

    def destroy(self):
        self.after_cancel(self.pendiente)
        self.raiz.unbind("<space>")
        super().destroy()

    # ---------- construcción ----------

    def centro(self, casilla):
        x, y = casilla
        return (self.tx + (x - 0.5) * self.lado,
                self.ty + (self.entorno.filas - y + 0.5) * self.lado)

    def titulo(self, x, y, texto, tamano=18, **opciones):
        self.lienzo.create_text(x, y, text=texto, fill=BORDE,
                                font=(FUENTE_TITULO, -tamano), **opciones)

    def caja(self, x1, y1, x2, y2):
        self.lienzo.create_rectangle(x1, y1, x2, y2, fill=PANEL,
                                     outline=BORDE, width=2)

    def crear_paneles(self):
        c, e = self.lienzo, self.entorno
        self.titulo(ANCHO / 2, 24,
                    f"GRILLA {e.columnas}x{e.filas} · APRENDIZAJE POR REFUERZO", 28)
        self.titulo(260, 49, "SIMULACIÓN EN VIVO")
        self.caja(520, 48, 1080, 150)
        self.datos = [
            c.create_text(x, y, anchor="w", fill="white",
                          font=(FUENTE, -15, "bold"))
            for y in (68, 99, 130) for x in (536, 806)]
        self.titulo(655, 168, "LO QUE APRENDE EL AGENTE")
        self.titulo(945, 168, "ÚLTIMOS EPISODIOS")
        self.caja(810, 184, 1080, 454)
        self.texto_registro = c.create_text(822, 192, anchor="nw", fill="white",
                                            font=("Consolas", -13))
        self.titulo(800, 473, "PUNTAJE PROMEDIO (últimos 50 episodios)")
        self.caja(self.GX1, self.GY1, self.GX2, self.GY2)
        self.caja(20, 552, 500, 652)
        self.mensaje = c.create_text(260, 602, fill="white", justify="center",
                                     width=464, font=(FUENTE, -13, "bold"))

    def crear_tablero(self):
        c, e, m = self.lienzo, self.entorno, self.lado / 2 - 1
        c.create_rectangle(self.tx - 5, self.ty - 5,
                           self.tx + self.lado * e.columnas + 5,
                           self.ty + self.lado * e.filas + 5,
                           fill="#6b3f1d", outline=PANEL, width=3)
        for x in range(1, e.columnas + 1):
            for y in range(1, e.filas + 1):
                cx, cy = self.centro((x, y))
                base = "#d9a85c" if (x + y) % 2 else "#c8934a"
                c.create_rectangle(cx - m, cy - m, cx + m, cy + m, fill=base,
                                   outline="#7a4a1f", width=1)
                c.create_text(cx - m + 3, cy + m - 1, anchor="sw",
                              text=f"{x},{y}", fill="#4a2a0c",
                              font=(FUENTE, -max(9, round(self.lado * 0.12))))
        dibujar_cristal(c, *self.centro(e.meta), self.escala)
        # Los obstáculos permanecen ocultos salvo que se pida verlos.
        for casilla in e.obstaculos:
            self.dibujar_hoyo(casilla, 1.0, "revelado")
        c.itemconfigure("revelado", state="hidden")
        grosor = max(2, self.lado // 20)
        self.linea_estela = c.create_line(0, 0, 0, 0, fill="#fff4c2",
                                          width=grosor, dash=(6, 4),
                                          state="hidden")

    def dibujar_hoyo(self, casilla, tamano, etiqueta):
        cx, cy = self.centro(casilla)
        r = self.lado * 0.40 * tamano
        self.lienzo.create_oval(cx - r, cy - r * 0.75, cx + r, cy + r * 0.75,
                                fill="#120801", outline="#5a3312", width=3,
                                tags=etiqueta)

    def crear_mapa(self):
        c, e = self.lienzo, self.entorno
        lado = self.MAPA // max(e.columnas, e.filas)
        ox = self.MAPA_X + (self.MAPA - lado * e.columnas) / 2
        oy = self.MAPA_Y + (self.MAPA - lado * e.filas) / 2
        self.mapa = {}
        for x in range(1, e.columnas + 1):
            for y in range(1, e.filas + 1):
                cx = ox + (x - 0.5) * lado
                cy = oy + (e.filas - y + 0.5) * lado
                m = lado / 2
                fondo = c.create_rectangle(cx - m, cy - m, cx + m, cy + m,
                                           fill="#6d6a66", outline=PANEL)
                flecha = c.create_line(cx, cy, cx, cy, fill="#101010",
                                       width=max(2, lado // 16), arrow="last",
                                       arrowshape=(lado * 0.2, lado * 0.24,
                                                   lado * 0.1),
                                       state="hidden")
                marca = c.create_text(cx, cy, text="", fill="white",
                                      font=(FUENTE, -max(10, lado // 2), "bold"))
                self.mapa[(x, y)] = (fondo, flecha, marca, cx, cy, lado)

    def crear_controles(self, al_salir):
        barra = tk.Frame(self, bg=PANEL, height=50)
        barra.pack(fill="x")
        barra.pack_propagate(False)
        self.boton_pausa = boton(barra, "⏸ Pausar", self.alternar, 15)
        self.boton_pausa.pack(side="left", padx=(20, 14))
        tk.Label(barra, text="Velocidad:", bg=PANEL, fg="white",
                 font=(FUENTE, -14, "bold")).pack(side="left")
        for texto, valor in (("Lento", "lento"), ("Normal", "normal"),
                             ("Rápido", "rapido"), ("Turbo", "turbo")):
            tk.Radiobutton(
                barra, text=texto, value=valor, variable=self.velocidad,
                indicatoron=False, width=7, takefocus=0, cursor="hand2",
                font=(FUENTE, -14), bg="#f0cf8e", selectcolor="#7dff6b",
            ).pack(side="left", padx=2)
        tk.Checkbutton(
            barra, text="Mostrar obstáculos", variable=self.revelar,
            command=self.alternar_revelado, takefocus=0, bg=PANEL, fg="white",
            selectcolor=PANEL, activebackground=PANEL,
            activeforeground="white", font=(FUENTE, -14),
        ).pack(side="left", padx=18)
        boton(barra, "Nueva grilla", al_salir, 13).pack(side="right", padx=(6, 20))
        boton(barra, "★ Ver mejor ruta", self.ver_ruta, 16).pack(side="right")

    # ---------- controles ----------

    def alternar_revelado(self):
        self.lienzo.itemconfigure(
            "revelado", state="normal" if self.revelar.get() else "hidden")

    def alternar(self):
        if self.modo in ("ruta", "fin"):
            if self.agente.episodios >= self.agente.objetivo:
                self.agente.objetivo += self.tanda      # entrenar más
                self.dibujados = -1                     # reescalar la gráfica
            self.reanudar()
        else:
            self.pausado = not self.pausado
            self.boton_pausa.config(
                text="▶ Continuar" if self.pausado else "⏸ Pausar")

    def reanudar(self):
        self.modo = "entrenando"
        self.pausado = False
        self.animacion = None
        self.boton_pausa.config(text="⏸ Pausar")
        self.lienzo.delete("ruta", "hoyo")
        if not self.entorno.terminado:
            self.entorno.reiniciar()   # el episodio a medias se descarta
        self.estela = [self.entorno.inicio]
        self.colocar_agente(self.centro(self.entorno.inicio))
        self.limpiar_mensaje()

    def limpiar_mensaje(self):
        self.lienzo.itemconfigure(self.mensaje, text="",
                                  font=(FUENTE, -13, "bold"))

    def ver_ruta(self):
        self.modo = "ruta"
        self.pausado = False
        self.lienzo.delete("ruta", "hoyo")
        self.lienzo.itemconfigure(self.linea_estela, state="hidden")
        entrenado = self.agente.episodios >= self.agente.objetivo
        self.boton_pausa.config(
            text="▶ Entrenar más" if entrenado else "▶ Seguir entrenando")
        self.marcador_ruta = (self.entorno.monedas_iniciales, 0)
        self.limpiar_mensaje()
        self.animacion = self.recorrer_mejor_ruta()

    # ---------- ciclo principal ----------

    def ciclo(self):
        espera = 30
        if not self.pausado:
            if self.animacion is not None:
                try:
                    espera = next(self.animacion)
                except StopIteration:
                    self.animacion = None
            elif self.modo == "entrenando":
                if self.agente.episodios >= self.agente.objetivo:
                    self.ver_ruta()
                else:
                    self.avanzar()
        self.actualizar_paneles()
        self.pendiente = self.after(espera, self.ciclo)

    def avanzar(self):
        velocidad = self.velocidad.get()
        self.lienzo.delete("hoyo")
        if velocidad == "lento":
            self.animacion = self.paso_animado()
        elif velocidad == "normal":
            suceso = self.un_paso()
            self.mostrar_paso(suceso)
            if suceso["resultado"] == "caida":
                self.dibujar_hoyo(suceso["destino"], 1.0, "hoyo")
                self.lienzo.tag_raise("agente")
            if suceso["terminado"]:
                self.animacion = iter([220])   # pausa para ver el final
        else:
            limite = time.perf_counter() + 0.025
            while self.agente.episodios < self.agente.objetivo:
                suceso = self.un_paso()
                while not suceso["terminado"]:
                    suceso = self.un_paso()
                if velocidad == "rapido" or time.perf_counter() > limite:
                    break
            self.mostrar_paso(suceso)

    def un_paso(self):
        """Un paso de entrenamiento, anotando la estela y los episodios."""
        if self.entorno.terminado:
            self.estela = [self.entorno.inicio]
        suceso = self.agente.entrenar_paso()
        self.estela.append(suceso["destino"])
        if suceso["terminado"]:
            historial = self.agente.historial
            self.suma_movil += historial[-1]
            if len(historial) > 50:
                self.suma_movil -= historial[-51]
            self.medias.append(self.suma_movil / min(50, len(historial)))
            self.registro.appendleft(
                f"#{self.agente.episodios:<5} {NOMBRES[suceso['resultado']]:<11}"
                f"{self.entorno.pasos:>3}p {self.entorno.recompensa_total:>+4}")
        return suceso

    def paso_animado(self):
        suceso = self.un_paso()
        origen = self.centro(suceso["origen"])
        destino = self.centro(suceso["destino"])
        self.dibujar_estela(self.estela[:-1])
        yield from self.saltar(origen, destino)
        self.mostrar_paso(suceso)
        if suceso["resultado"] == "caida":
            for cuadro in range(1, 17):
                self.lienzo.delete("hoyo")
                self.dibujar_hoyo(suceso["destino"], min(1, cuadro / 6), "hoyo")
                escala = self.escala * (1 - max(0, cuadro - 5) / 11)
                dibujar_personaje(self.lienzo, destino[0], destino[1], escala)
                yield 30
        if suceso["terminado"]:
            yield 450

    def saltar(self, origen, destino, cuadros=9):
        for cuadro in range(1, cuadros + 1):
            t = cuadro / cuadros
            x = origen[0] + (destino[0] - origen[0]) * t
            y = origen[1] + (destino[1] - origen[1]) * t
            self.colocar_agente((x, y - math.sin(math.pi * t) * self.lado * 0.3))
            yield 28

    def colocar_agente(self, punto):
        dibujar_personaje(self.lienzo, punto[0], punto[1], self.escala * 0.92)

    def dibujar_estela(self, casillas):
        if len(casillas) < 2:
            self.lienzo.itemconfigure(self.linea_estela, state="hidden")
            return
        puntos = [v for casilla in casillas for v in self.centro(casilla)]
        self.lienzo.coords(self.linea_estela, *puntos)
        self.lienzo.itemconfigure(self.linea_estela, state="normal")

    def mostrar_paso(self, suceso):
        self.dibujar_estela(self.estela)
        self.colocar_agente(self.centro(suceso["destino"]))
        texto = f"Recompensa del paso: {suceso['recompensa']:+d}"
        if suceso["terminado"]:
            texto = (f"Episodio {self.agente.episodios}: "
                     f"{NOMBRES[suceso['resultado']].upper()}  ·  "
                     f"puntaje {self.entorno.recompensa_total:+d}  ·  "
                     f"monedas {self.entorno.monedas}")
        self.lienzo.itemconfigure(self.mensaje, text=texto)

    def recorrer_mejor_ruta(self):
        """Anima la ruta aprendida (sin explorar) y la compara con la mínima."""
        c, e = self.lienzo, self.entorno
        ruta, llega = self.agente.mejor_ruta()
        self.colocar_agente(self.centro(ruta[0]))
        if not llega:
            c.itemconfigure(self.mensaje, text=(
                "Todavía no encuentra una ruta hasta la meta.\n"
                "Sigue entrenando al agente."))
            self.modo = "fin"
            return

        for paso, (a, b) in enumerate(zip(ruta, ruta[1:]), start=1):
            monedas = max(0, e.monedas_iniciales + COSTO_PASO * paso)
            if b == e.meta:
                monedas += RECOMPENSA_META
            self.marcador_ruta = (monedas, paso)
            c.itemconfigure(self.mensaje, text=(
                f"Recorriendo la mejor ruta…\nPaso {paso} de {len(ruta) - 1}"
                f"  ·  Monedas: {monedas}"))
            c.create_line(*self.centro(a), *self.centro(b), fill="#ffe600",
                          width=max(4, self.lado // 10), capstyle="round",
                          tags="ruta")
            yield from self.saltar(self.centro(a), self.centro(b))
            yield 90

        pasos = len(ruta) - 1
        recompensa = COSTO_PASO * pasos + RECOMPENSA_META
        minimo = len(e.ruta_mas_corta()) - 1
        veredicto = ("SÍ, no existe una más corta" if pasos == minimo
                     else f"NO, la mínima tiene {minimo} pasos")
        camino = " → ".join(f"{x},{y}" for x, y in ruta)
        c.itemconfigure(self.mensaje, text=(
            f"★ MEJOR RUTA: {pasos} pasos  ·  monedas {monedas}  ·  "
            f"puntaje {recompensa:+d}\n{camino}\n¿Es óptima? {veredicto}"),
            font=(FUENTE, -(13 if pasos <= 24 else 11), "bold"))
        self.modo = "fin"

    # ---------- paneles ----------

    def actualizar_paneles(self):
        a, e, c = self.agente, self.entorno, self.lienzo
        estado = {"entrenando": "En pausa" if self.pausado else "Entrenando",
                  "ruta": "Mostrando ruta", "fin": "Terminado"}[self.modo]
        if self.modo == "fin" and a.episodios < a.objetivo:
            estado = "En pausa"
        monedas, pasos = ((e.monedas, e.pasos) if self.modo == "entrenando"
                          else self.marcador_ruta)
        mejor = "—" if a.mejor_recompensa is None else f"{a.mejor_recompensa:+d}"
        textos = [
            f"Episodio: {a.episodios} / {a.objetivo}",
            f"Estado: {estado}",
            f"Monedas: {monedas}      Pasos: {pasos}",
            f"Llegó a la meta: {a.exitos} veces",
            f"Exploración (ε): {a.epsilon:.0%}",
            f"Éxito reciente: {a.tasa_exito:.0f}%   Mejor: {mejor}",
        ]
        for item, texto in zip(self.datos, textos):
            c.itemconfigure(item, text=texto)
        c.itemconfigure(self.texto_registro, text="\n\n".join(self.registro))
        self.actualizar_mapa()
        if a.episodios != self.dibujados:
            self.dibujados = a.episodios
            self.actualizar_grafica()

    def actualizar_mapa(self):
        """Verde = casilla que lleva a la meta; rojo = zona que resta puntos."""
        a, c = self.agente, self.lienzo
        direcciones = {"arriba": (0, -1), "abajo": (0, 1),
                       "izquierda": (-1, 0), "derecha": (1, 0)}
        for casilla, (fondo, flecha, marca, cx, cy, lado) in self.mapa.items():
            color, texto, mostrar = "#6d6a66", "", False
            if casilla == self.entorno.meta:
                color, texto = "#a63ed6", "★"
            elif casilla in a.caidas:
                color, texto = "#120801", "✖"
            elif casilla in a.q:
                accion = a.mejor_accion(casilla, desempate_al_azar=False)
                valor = a.q[casilla][accion]
                if valor >= 0:
                    color = mezclar("#d9cfb8", "#2fbf45", min(1, valor / 95))
                else:
                    color = mezclar("#d9cfb8", "#e0533d", min(1, -valor / 15))
                if valor != 0:
                    mostrar = True
                    dx, dy = direcciones[accion]
                    largo = lado * 0.28
                    c.coords(flecha, cx - dx * largo, cy - dy * largo,
                             cx + dx * largo, cy + dy * largo)
            c.itemconfigure(fondo, fill=color)
            c.itemconfigure(marca, text=texto)
            c.itemconfigure(flecha, state="normal" if mostrar else "hidden")

    def actualizar_grafica(self):
        c = self.lienzo
        c.delete("grafica")
        izq, der = self.GX1 + 48, self.GX2 - 14
        arriba, abajo = self.GY1 + 14, self.GY2 - 24
        minimo = min(min(self.medias, default=0), -10)
        maximo = max(max(self.medias, default=0), 10)

        def alto(v):
            return abajo - (v - minimo) / (maximo - minimo) * (abajo - arriba)

        for valor in (minimo, 0, maximo):
            c.create_line(izq, alto(valor), der, alto(valor), fill="#7a5a3a",
                          dash=(2, 4), tags="grafica")
            c.create_text(izq - 6, alto(valor), anchor="e", text=f"{valor:.0f}",
                          fill=CLARO, font=(FUENTE, -11), tags="grafica")
        c.create_text((izq + der) / 2, self.GY2 - 11, fill=CLARO,
                      text=f"episodios (0 a {self.agente.objetivo})",
                      font=(FUENTE, -11), tags="grafica")
        if len(self.medias) < 2:
            return
        salto = max(1, len(self.medias) // 400)
        indices = list(range(0, len(self.medias), salto))
        if indices[-1] != len(self.medias) - 1:
            indices.append(len(self.medias) - 1)
        puntos = []
        for i in indices:
            puntos += [izq + (der - izq) * (i + 1) / self.agente.objetivo,
                       alto(self.medias[i])]
        c.create_line(puntos, fill="#7dff6b", width=2, tags="grafica")


class Aplicacion:
    def __init__(self, raiz):
        self.raiz = raiz
        self.pantalla = None
        self.valores = None
        raiz.title("Grilla · Aprendizaje por refuerzo")
        raiz.resizable(False, False)
        self.inicio()

    def cambiar(self, pantalla):
        if self.pantalla is not None:
            self.pantalla.destroy()
        self.pantalla = pantalla
        pantalla.pack()

    def inicio(self):
        self.cambiar(PantallaInicio(self.raiz, self.entrenar, self.valores))

    def entrenar(self, entorno, episodios, valores):
        self.valores = valores
        self.cambiar(PantallaEntrenamiento(self.raiz, entorno, episodios,
                                           self.inicio))


if __name__ == "__main__":
    ventana = tk.Tk()
    Aplicacion(ventana)
    ventana.focus_force()
    ventana.mainloop()
