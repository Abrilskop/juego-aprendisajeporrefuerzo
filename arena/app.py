"""Pantallas de la Batalla de las Gemas: menú, partida y dojo."""

import math
import random
import time
import tkinter as tk
from types import SimpleNamespace

from arena import graficos as g
from arena.ia import (ALFA_EN_PARTIDA, ARCHIVO_BASE, ARCHIVO_PROPIO,
                      CARACTERISTICAS, AgenteArena, Entrenamiento, Maniqui,
                      cargar_cerebros, guardar_cerebros)
from arena.mundo import NIVELES, RECARGA, Mundo, sumar, vecinas
from arena.sonido import Sonido
from dibujos import FUENTE, FUENTE_TITULO

ANCHO, ALTO = 1100, 710
CUADRO = 33                      # milisegundos entre cuadros
# probabilidad de que la IA haga una jugada al azar según la dificultad
EXPLORACION = {"Fácil": 0.15, "Normal": 0.06, "Difícil": 0.01}
PROPIO = "Mi entrenamiento"
VELOCIDADES = (("Normal", 1), ("Rápida", 2), ("Muy rápida", 4),
               ("Instantánea", 12))
TIPOS_OBJETO = ("frutas", "cajas", "mascaras", "llaves", "reveladas")
TIEMPO_REAL = True               # las pruebas automáticas lo apagan
ALGORITMOS = ("Jugador", "Q-learning", "SARSA")
NOMBRES_ACCION = {
    "arriba": "ir arriba", "abajo": "ir abajo", "izquierda": "ir a la izquierda",
    "derecha": "ir a la derecha", "salto_arriba": "saltar arriba",
    "salto_abajo": "saltar abajo", "salto_izquierda": "saltar a la izquierda",
    "salto_derecha": "saltar a la derecha", "giro": "ATACAR (giro)",
    "esperar": "esperar",
}
# sucesos que tienen su propio efecto de sonido
SONIDOS = {"fruta", "caja", "llave", "mascara", "escudo", "giro", "golpe",
           "caida", "cristal"}
TECLAS = {"up": "arriba", "w": "arriba", "down": "abajo", "s": "abajo",
          "left": "izquierda", "a": "izquierda", "right": "derecha",
          "d": "derecha"}


def boton(padre, texto, accion, ancho=18, grande=False):
    return tk.Button(
        padre, text=texto, command=accion, width=ancho, takefocus=0,
        cursor="hand2", font=(FUENTE, -17 if grande else -13, "bold"),
        bg=g.BORDE, fg="#3b1c05", activebackground="#ffd066", bd=3)


class Pantalla(tk.Frame):
    """Base: un lienzo, un reloj que se cancela solo y teclas propias."""

    def __init__(self, app):
        super().__init__(app.raiz)
        self.app = app
        self.lienzo = tk.Canvas(self, width=ANCHO, height=ALTO,
                                highlightthickness=0, bg=g.PANEL)
        self.lienzo.pack()
        self.pendiente = None

    def boton_musica(self, padre, ancho=14):
        b = boton(padre, "", self.app.alternar_musica, ancho)
        self.app.botones_musica.append(b)
        self.app.pintar_musica()
        return b

    def programar(self, funcion, ms=CUADRO):
        self.pendiente = self.after(ms, funcion)

    def programar_cuadro(self, funcion, inicio):
        """Siguiente cuadro, dejando siempre un respiro para teclas y clics."""
        self.update_idletasks()      # pinta ahora, y así se mide el costo real
        gastado = int((time.perf_counter() - inicio) * 1000)
        # Windows redondea los temporizadores a ~16 ms: se pide poco y la
        # lógica se pone al día sola con el reloj.
        self.programar(funcion, max(1, 16 - gastado))

    def destroy(self):
        if self.pendiente is not None:
            self.after_cancel(self.pendiente)
        self.app.raiz.unbind("<Key>")
        super().destroy()

    def titulo(self, x, y, texto, tamano, color=g.BORDE, **op):
        self.lienzo.create_text(x + 2, y + 2, text=texto, fill="#2a1000",
                                font=(FUENTE_TITULO, -tamano), **op)
        self.lienzo.create_text(x, y, text=texto, fill=color,
                                font=(FUENTE_TITULO, -tamano), **op)

    def caja(self, x1, y1, x2, y2, borde=g.BORDE, **op):
        self.lienzo.create_rectangle(x1, y1, x2, y2, fill=g.PANEL,
                                     outline=borde, width=2, **op)

    def texto(self, x, y, texto="", tamano=14, color="white", negrita=False,
              **op):
        fuente = (FUENTE, -tamano, "bold") if negrita else (FUENTE, -tamano)
        return self.lienzo.create_text(x, y, text=texto, fill=color,
                                       font=fuente, **op)


class Menu(Pantalla):
    def __init__(self, app):
        super().__init__(app)
        c = self.lienzo
        for i in range(0, ALTO, 5):
            t = i / ALTO
            c.create_rectangle(
                0, i, ANCHO, i + 5, outline="",
                fill="#%02x%02x%02x" % (int(30 + 150 * t), int(16 + 50 * t),
                                        int(80 - 55 * t)))
        self.titulo(ANCHO / 2, 55, "BATALLA DE LAS GEMAS", 58)
        self.texto(ANCHO / 2, 102, "Tú contra dos inteligencias artificiales "
                   "que aprenden por refuerzo", 17, g.CLARO)
        self.personajes = []
        for i, (x, nombre) in enumerate(((190, "TÚ"), (550, "KIRA"),
                                         (910, "ZED"))):
            self.personajes.append((i, x))
            self.titulo(x, 272, nombre, 28, g.COLORES[i])
            self.texto(x, 296, ALGORITMOS[i], 13)
        self.titulo(370, 190, "VS", 36)
        self.titulo(730, 190, "VS", 36)

        self.caja(40, 312, 520, 690)
        self.titulo(280, 336, "CÓMO SE GANA", 22)
        self.texto(
            60, 360, anchor="nw", width=430, tamano=14, texto=(
                "• 5 niveles. Gana la campaña quien junte más monedas.\n"
                "• Toma una LLAVE (+15) y llévala al CRISTAL del centro (+100): "
                "eso termina el nivel.\n"
                "• Fruta +10  ·  Caja +20  ·  Cada movimiento cuesta monedas.\n"
                "• Trampas ocultas: -50, pierdes la llave y vuelves a tu salida.\n"
                "• Máscara: te salva una vez de una trampa o de un golpe.\n"
                "• GIRO: golpea a quien esté al lado: le robas monedas y la "
                "llave, y pierde un turno.\n"
                "• SALTO: avanza 2 casillas por encima de rocas y trampas.\n\n"
                "Controles: flechas o WASD mover  ·  Mayús + flecha (o J) saltar"
                "  ·  Espacio girar  ·  E esperar  ·  P pausa.\n"
                "También puedes hacer clic en una casilla."))

        self.cerebros = cargar_cerebros(ARCHIVO_BASE)
        self.cerebros.update(cargar_cerebros(ARCHIVO_PROPIO))
        opciones = list(self.cerebros) or ["Sin entrenar"]
        if app.dificultad not in opciones:
            app.dificultad = "Normal" if "Normal" in opciones else opciones[0]
        self.dificultad = tk.StringVar(self, app.dificultad)
        panel = tk.Frame(c, bg=g.PANEL, padx=24, pady=14,
                         highlightbackground=g.BORDE, highlightthickness=2)
        tk.Label(panel, text="Experiencia de las IA", bg=g.PANEL, fg=g.CLARO,
                 font=(FUENTE, -16, "bold")).pack(pady=(0, 6))
        for nombre in opciones:
            partidas = self.cerebros.get(nombre, {}).get("partidas", 0)
            tk.Radiobutton(
                panel, text=f"{nombre}  ({partidas} partidas de práctica)",
                value=nombre, variable=self.dificultad, bg=g.PANEL, fg="white",
                selectcolor=g.PANEL, activebackground=g.PANEL,
                activeforeground="white", takefocus=0, font=(FUENTE, -14),
            ).pack(anchor="w")
        boton(panel, "⚔  JUGAR CAMPAÑA", lambda: self.jugar(True), 30, True
              ).pack(pady=(14, 5))
        boton(panel, "👁  VER IA CONTRA IA", lambda: self.jugar(False), 30, True
              ).pack(pady=5)
        boton(panel, "🧠  DOJO: VER CÓMO APRENDEN", app.dojo, 30, True
              ).pack(pady=5)
        c.create_window(810, 501, window=panel)
        c.create_window(1020, 30, window=self.boton_musica(c))
        self.t = 0
        self.animar()

    def animar(self):
        self.t += CUADRO / 1000
        c = self.lienzo
        c.delete("dyn")
        quieto = SimpleNamespace(llave=False, mascara=False, aturdido=False)
        for i, x in self.personajes:
            salto = abs(math.sin(self.t * 3 + i * 1.3)) * 14
            g.sombra(c, x, 243, 42 - salto, "dyn", "#1c1030")
            g.competidor(c, x, 200 - salto, 1.0, i, quieto, self.t, "dyn")
        self.programar(self.animar, 40)

    def jugar(self, con_humano):
        self.app.dificultad = self.dificultad.get()
        cerebro = self.cerebros.get(self.app.dificultad,
                                    {"q": None, "sarsa": None})
        self.app.partida(con_humano, cerebro)


class Partida(Pantalla):
    def __init__(self, app, con_humano, cerebro, azar=None):
        super().__init__(app)
        self.azar = azar or random.Random()
        self.con_humano = con_humano
        epsilon = EXPLORACION.get(app.dificultad, 0.02)
        agentes = [AgenteArena(tipo, cerebro[tipo], epsilon, ALFA_EN_PARTIDA,
                               self.azar) for tipo in ("q", "sarsa")]
        primero = None if con_humano else Maniqui(self.azar)
        self.control = [primero, *agentes]
        self.nombres = ("TÚ" if con_humano else "MANIQUÍ", "KIRA", "ZED")
        self.totales = [0, 0, 0]
        self.victorias = [0, 0, 0]
        self.numero = 0
        self.velocidad = 0
        self.pausado = False
        self.ver_mente = tk.BooleanVar(self, True)
        self.t = 0.0
        self.efectos = g.Efectos()
        self.crear_controles()
        app.raiz.bind("<Key>", self.al_pulsar)
        self.lienzo.bind("<Button-1>", self.al_clic)
        self.tiempo_real = TIEMPO_REAL
        self.ultimo = time.perf_counter()
        self.acum = 0.0
        self.cargar_nivel()
        self.ciclo()

    # ---------- preparación ----------

    def crear_controles(self):
        panel = tk.Frame(self.lienzo, bg=g.PANEL)
        self.botones = {}
        definicion = (
            ("giro", "Girar [Espacio]", lambda: self.intentar("giro")),
            ("salto", "Saltar [J]", self.alternar_salto),
            ("esperar", "Esperar [E]", lambda: self.intentar("esperar")),
            ("pausa", "Pausa [P]", self.alternar_pausa),
            ("velocidad", "IA: Normal", self.cambiar_velocidad),
            ("menu", "Menú", self.app.menu),
        )
        for k, (clave, texto, accion) in enumerate(definicion):
            b = boton(panel, texto, accion, 17)
            b.grid(row=k // 2, column=k % 2, padx=3, pady=3)
            self.botones[clave] = b
        if not self.con_humano:
            for clave in ("giro", "salto", "esperar"):
                self.botones[clave].config(state="disabled")
        tk.Checkbutton(
            panel, text="Ver cómo piensa la IA", variable=self.ver_mente,
            bg=g.PANEL, fg="white", selectcolor=g.PANEL, takefocus=0,
            activebackground=g.PANEL, activeforeground="white",
            font=(FUENTE, -13)).grid(row=3, column=0)
        self.boton_musica(panel, 17).grid(row=3, column=1, padx=3, pady=2)
        self.panel_botones = panel

    def cargar_nivel(self):
        c = self.lienzo
        c.delete("all")
        self.mundo = m = Mundo(self.numero, self.nombres, self.azar,
                               primero=self.numero % 3)
        for agente in self.control[1:]:
            agente.olvidar()
        tema = g.TEMAS[m.nivel["tema"]]
        n = m.tam
        self.cw = min(720 // n, int(580 / (n * 0.86 + 0.2)))
        self.ch = round(self.cw * 0.84)
        self.relieve = round(self.cw * 0.15)
        self.bx = (760 - self.cw * n) // 2
        self.by = 62 + (590 - self.ch * n) // 2
        self.s = self.cw / 112

        self.tema = tema
        g.COLOR_SOMBRA = g.mezclar(tema["suelo"][0], "#000000", 0.30)
        self.fondo_img = self.hornear_fondo(tema)   # se guarda: Tk no la retiene
        c.create_image(0, 0, anchor="nw", image=self.fondo_img, tags="suelo")
        for casilla in sorted(m.rocas):
            g.roca(c, *self.punto(casilla), self.s, tema["roca"],
                   casilla[0] * 31 + casilla[1], "suelo")
        for i, comp in enumerate(m.competidores):      # marcas de salida
            cx, cy = self.punto(comp.inicio)
            c.create_oval(cx - self.cw * 0.36, cy - self.ch * 0.30,
                          cx + self.cw * 0.36, cy + self.ch * 0.30,
                          outline=g.COLORES[i], width=3, dash=(6, 4),
                          tags="suelo")
        self.cache = {}
        self.crear_panel()

        self.vis = [[*self.punto(comp.pos), 1.0] for comp in m.competidores]
        self.aturdidos = set()
        self.sincronizar()
        self.efectos = g.Efectos()
        self.registro = []
        self.animacion = None
        self.pausa_ia = 8
        self.modo_salto = False
        self.temblor = 0
        self.objetos = {}            # figuras de lo que hay en el mapa
        self.cuerpos = [None] * 3    # dónde está dibujado cada personaje
        self.marcas = [None] * 3
        self.opciones = None
        self.off = (0, 0)            # temblor de pantalla actual
        self.cuadro_n = 0
        self.adornos_listos = False
        self.girando = None
        self.estado = "intro"
        self.mostrar_intro()

    def crear_panel(self):
        c = self.lienzo
        c.create_rectangle(760, 0, ANCHO, ALTO, fill="#1d1006", outline="")
        self.tarjetas = []
        for i in range(3):
            y = 8 + i * 96
            marco = c.create_rectangle(768, y, 1092, y + 90, fill=g.PANEL,
                                       outline=g.COLORES[i], width=2)
            self.texto(780, y + 17, self.nombres[i], 18, g.COLORES[i], True,
                       anchor="w")
            algoritmo = ALGORITMOS[i] if self.con_humano or i else "Reglas fijas"
            self.texto(1082, y + 17, algoritmo, 12, "#c9b49a", anchor="e")
            lineas = [self.texto(780, y + dy, "", t, color, negrita,
                                 anchor="w")
                      for dy, t, color, negrita in (
                          (42, 17, g.CLARO, True), (62, 12, "white", False),
                          (78, 12, "#c9b49a", False))]
            self.tarjetas.append((marco, lineas))
        self.caja(768, 298, 1092, 424, "#6b4a2a")
        self.texto(780, 311, "QUÉ PASÓ", 12, g.BORDE, True, anchor="w")
        self.texto_registro = self.texto(780, 322, "", 12, anchor="nw",
                                         width=305)
        self.caja(768, 430, 1092, 566, "#6b4a2a")
        self.texto_mente = self.texto(780, 438, "", 12, anchor="nw", width=305)
        c.create_window(930, 640, window=self.panel_botones)
        self.panel_botones.lift()
        self.cabecera = self.texto(380, 26, "", 21, "white", True)
        self.ayuda = self.texto(380, 688, "", 14, "white", True)

    def sincronizar(self):
        """Copia los objetos visibles tal como están en el mundo."""
        m = self.mundo
        self.ver = {k: set(getattr(m, k)) for k in
                    ("frutas", "cajas", "mascaras", "llaves", "reveladas")}

    def hornear_fondo(self, tema):
        """El escenario fijo (agua, tablero, losas) en UNA imagen: Tk la
        pinta mucho más rápido que cientos de rectángulos sueltos."""
        n, cw, ch = self.mundo.tam, self.cw, self.ch
        rel = self.relieve // 3
        img = tk.PhotoImage(width=760, height=ALTO)
        img.put(tema["fondo"], to=(0, 0, 760, ALTO))
        azar = random.Random(self.numero)
        for _ in range(70):
            x, y = int(azar.uniform(0, 720)), int(azar.uniform(10, ALTO - 10))
            for dx, dy in ((0, 0), (11, -4), (24, 0)):
                img.put(tema["onda"], to=(x + dx, y + dy, x + dx + 12,
                                          y + dy + 2))
        bx, by = self.bx, self.by
        abajo = by + n * ch + self.relieve
        img.put("#111111", to=(bx - 11, by - 9, bx + n * cw + 11, abajo + 11))
        img.put(tema["canto"], to=(bx - 8, by - 6, bx + n * cw + 8, abajo + 8))
        for y in range(n):
            for x in range(n):
                x0, y0 = bx + x * cw + 1, by + y * ch + 1
                w, h = cw - 3, ch - 3 - rel
                img.put(tema["canto"], to=(x0, y0, x0 + w, y0 + h + rel))
                img.put(tema["suelo"][(x + y) % 2],
                        to=(x0 + 1, y0 + 1, x0 + w - 1, y0 + h - 1))
                img.put("#fff3d6", to=(x0 + 2, y0 + 2, x0 + 3, y0 + h - 2))
                img.put("#fff3d6", to=(x0 + 2, y0 + 2, x0 + w - 2, y0 + 3))
        return img

    def punto(self, casilla):
        return (self.bx + (casilla[0] + 0.5) * self.cw,
                self.by + (casilla[1] + 0.5) * self.ch)

    # ---------- capas de aviso ----------

    def capa(self, titulo, cuerpo, pie, color=g.BORDE):
        c = self.lienzo
        c.delete("capa")
        self.caja(100, 205, 660, 505, color, tags="capa")
        c.create_text(380, 252, text=titulo, fill=color, tags="capa",
                      font=(FUENTE_TITULO, -34), width=530, justify="center")
        c.create_text(380, 365, text=cuerpo, fill="white", tags="capa",
                      font=(FUENTE, -16, "bold"), width=520, justify="center")
        c.create_text(380, 475, text=pie, fill=g.CLARO, tags="capa",
                      font=(FUENTE, -14))

    def mostrar_intro(self):
        n = self.mundo.nivel
        primero = self.nombres[self.mundo.turno]
        self.capa(
            f"NIVEL {self.numero + 1} DE {len(NIVELES)}\n{n['nombre'].upper()}",
            f"\nGrilla {n['tam']}x{n['tam']}  ·  {n['rondas']} rondas  ·  "
            f"{n['trampas']} trampas ocultas\n"
            f"Llaves en juego: {n['llaves']}\n"
            f"Empieza: {primero}",
            "Haz clic o presiona ENTER para empezar")

    def terminar_nivel(self):
        m = self.mundo
        for i, jugador in enumerate(self.control):
            if jugador is not None:
                jugador.terminar(m, i)
        orden = m.clasificacion()
        ganador = orden[0]
        self.victorias[ganador] += 1
        for i, comp in enumerate(m.competidores):
            self.totales[i] += comp.monedas
        motivo = (f"{self.nombres[m.capturo]} tomó el cristal"
                  if m.capturo is not None else "Se acabaron las rondas")
        filas = "\n".join(
            f"{k + 1}.  {self.nombres[i]}:  {m.competidores[i].monedas} monedas"
            f"   (total {self.totales[i]})" for k, i in enumerate(orden))
        ultimo = self.numero == len(NIVELES) - 1
        self.app.sonido.efecto("nivel")
        titulo = ("¡GANASTE EL NIVEL!" if self.con_humano and ganador == 0
                  else f"{self.nombres[ganador]} GANA EL NIVEL")
        self.capa(titulo, f"{motivo}\n\n{filas}",
                  "ENTER o clic: " + ("ver el campeón" if ultimo
                                      else "siguiente nivel"),
                  g.COLORES[ganador])
        self.estado = "fin_nivel"

    def mostrar_campeon(self):
        orden = sorted(range(3), key=lambda i: (-self.totales[i],
                                                -self.victorias[i]))
        campeon = orden[0]
        filas = "\n".join(
            f"{k + 1}.  {self.nombres[i]}:  {self.totales[i]} monedas  ·  "
            f"{self.victorias[i]} niveles ganados" for k, i in enumerate(orden))
        titulo = ("🏆 ¡ERES EL CAMPEÓN!" if self.con_humano and campeon == 0
                  else f"🏆 CAMPEÓN: {self.nombres[campeon]}")
        self.capa(titulo, filas, "ENTER o clic: volver al menú",
                  g.COLORES[campeon])
        self.estado = "campeon"

    def continuar(self):
        if self.estado == "intro":
            self.lienzo.delete("capa")
            self.estado = "jugando"
        elif self.estado == "fin_nivel":
            if self.numero == len(NIVELES) - 1:
                self.mostrar_campeon()
            else:
                self.numero += 1
                self.cargar_nivel()
        elif self.estado == "campeon":
            self.app.menu()

    # ---------- entradas ----------

    def mi_turno(self):
        return (self.con_humano and self.estado == "jugando"
                and not self.pausado and self.animacion is None
                and not self.mundo.terminado and self.mundo.turno == 0)

    def al_pulsar(self, evento):
        tecla = evento.keysym.lower()
        if self.estado != "jugando":
            if tecla in ("return", "space"):
                self.continuar()
        elif tecla == "p":
            self.alternar_pausa()
        elif tecla in TECLAS:
            salta = self.modo_salto or evento.state & 0x1
            self.intentar(("salto_" if salta else "") + TECLAS[tecla])
        elif tecla == "space":
            self.intentar("giro")
        elif tecla in ("e", "return"):
            self.intentar("esperar")
        elif tecla == "j":
            self.alternar_salto()

    def al_clic(self, evento):
        if self.estado != "jugando":
            self.continuar()
            return
        casilla = ((evento.x - self.bx) // self.cw,
                   (evento.y - self.by) // self.ch)
        if not self.mi_turno() or not self.mundo.dentro(casilla):
            return
        if casilla == self.mundo.competidores[0].pos:
            self.intentar("giro")
            return
        for accion in NOMBRES_ACCION:
            if (accion not in ("giro", "esperar")
                    and self.mundo.destino(0, accion) == casilla):
                self.intentar(accion)
                return
        self.efectos.texto(*self.punto(casilla), "Muy lejos", "#ffffff")

    def intentar(self, accion):
        """Jugada del humano."""
        if not self.mi_turno():
            return
        m, yo = self.mundo, self.mundo.competidores[0]
        if not m.es_valida(0, accion):
            if accion == "giro":
                motivo = f"Giro recargando ({yo.recarga_giro})"
            elif accion.startswith("salto_") and yo.recarga_salto:
                motivo = f"Salto recargando ({yo.recarga_salto})"
            elif m.destino(0, accion) == m.cristal and not yo.llave:
                motivo = "¡Necesitas la llave!"
            else:
                motivo = "Camino bloqueado"
            self.efectos.texto(self.vis[0][0], self.vis[0][1] - 30, motivo,
                               "#ffd0c4")
            return
        self.modo_salto = False
        self.ejecutar(accion)

    def alternar_salto(self):
        if self.con_humano:
            self.modo_salto = not self.modo_salto

    def alternar_pausa(self):
        self.pausado = not self.pausado
        self.botones["pausa"].config(
            text="Continuar [P]" if self.pausado else "Pausa [P]")

    def cambiar_velocidad(self):
        self.velocidad = (self.velocidad + 1) % len(VELOCIDADES)
        self.botones["velocidad"].config(
            text=f"IA: {VELOCIDADES[self.velocidad][0]}")

    # ---------- turnos y animación ----------

    def ejecutar(self, accion):
        self.animacion = self.animar_sucesos(self.mundo.actuar(accion))

    def turno_ia(self):
        i = self.mundo.turno
        agente = self.control[i]
        accion = agente.decidir(self.mundo, i)
        if isinstance(agente, AgenteArena):
            self.mostrar_mente(i, agente, accion)
        self.ejecutar(accion)

    def mostrar_mente(self, i, agente, accion):
        if not self.ver_mente.get():
            self.lienzo.itemconfigure(self.texto_mente, text="")
            return
        lineas = [f"{self.nombres[i]} decide: {NOMBRES_ACCION[accion]}",
                  "Mejores opciones (valor Q):"]
        lineas += [f"   {NOMBRES_ACCION[a]}:  {v:+.2f}"
                   for a, v in agente.pensamiento]
        if agente.motivos:
            lineas.append("Por qué: " + ";  ".join(
                f"{texto.lower()} {v:+.2f}" for texto, v in agente.motivos))
        self.lienzo.itemconfigure(self.texto_mente, text="\n".join(lineas))

    def cuadros(self, base):
        return max(1, base // VELOCIDADES[self.velocidad][1])

    def anotar(self, texto):
        self.registro = [f"R{self.mundo.ronda} · {texto}"] + self.registro[:5]

    def animar_sucesos(self, sucesos):
        """Generador: cada yield es un cuadro en pantalla."""
        for suceso in sucesos:
            tipo, i = suceso["tipo"], suceso["quien"]
            nombre = self.nombres[i]
            if tipo in SONIDOS:
                self.app.sonido.efecto(tipo)
            x, y = self.punto(suceso["a"])
            if tipo in ("mover", "salto"):
                ax, ay = self.punto(suceso["de"])
                alto = self.ch * (1.1 if tipo == "salto" else 0.35)
                total = self.cuadros(9 if tipo == "salto" else 6)
                for k in range(1, total + 1):
                    t = k / total
                    self.vis[i] = [ax + (x - ax) * t,
                                   ay + (y - ay) * t
                                   - math.sin(math.pi * t) * alto, 1.0]
                    yield
                self.efectos.estallar(x, y + self.ch * 0.25, ("#e9d9b0",), 6, 70)
            elif tipo == "esperar":
                yield from self.reposo(2)
            elif tipo == "giro":
                self.anotar(f"{nombre} ataca con un giro")
                self.efectos.onda(x, y, self.cw * 1.4, g.COLORES[i])
                total = self.cuadros(8)
                for k in range(total):
                    self.girando = (i, k)
                    yield
                self.girando = None
            elif tipo in ("fruta", "caja"):
                clave = "frutas" if tipo == "fruta" else "cajas"
                self.ver[clave].discard(suceso["a"])
                colores = (("#ff8420", "#ffd08a") if tipo == "fruta"
                           else ("#c7812f", "#7a4a1f", "#ffd21f"))
                self.efectos.estallar(x, y, colores)
                self.efectos.texto(x, y - 20, f"+{suceso['monedas']}", g.CLARO)
                self.anotar(f"{nombre}: {tipo} +{suceso['monedas']}")
                yield from self.reposo(2)
            elif tipo in ("llave", "mascara"):
                self.ver["llaves" if tipo == "llave" else "mascaras"].discard(
                    suceso["a"])
                texto = "¡LLAVE!" if tipo == "llave" else "¡MÁSCARA!"
                self.efectos.estallar(x, y, ("#ffd21f", "#9dffef", "white"), 24)
                self.efectos.texto(x, y - 30, texto, "#fff36b")
                self.anotar(f"{nombre} consigue {tipo}")
                yield from self.reposo(5)
            elif tipo == "escudo":
                self.ver["reveladas"] = set(self.mundo.reveladas)
                self.efectos.onda(x, y, self.cw, "#9dffef")
                self.efectos.texto(x, y - 30, "¡Protegido!", "#9dffef")
                self.anotar(f"La máscara salvó a {nombre}")
                yield from self.reposo(6)
            elif tipo == "golpe":
                v = suceso["victima"]
                self.aturdidos.add(v)
                self.temblor = 8
                self.efectos.estallar(x, y, ("#fff36b", "#ff4a2a", "white"), 30,
                                      240)
                self.efectos.texto(x, y - 30, "¡PUM!", "#ff7a5c")
                self.efectos.texto(self.vis[i][0], self.vis[i][1] - 40,
                                   f"+{suceso['monedas']}", g.CLARO)
                self.anotar(f"{nombre} golpea a {self.nombres[v]} y le quita "
                            f"{suceso['monedas']}")
                yield from self.reposo(6)
            elif tipo == "robo_llave":
                self.efectos.texto(x, y - 55, "¡ROBÓ LA LLAVE!", "#fff36b")
                self.anotar(f"{nombre} roba la llave a "
                            f"{self.nombres[suceso['victima']]}")
                yield from self.reposo(6)
            elif tipo == "caida":
                self.ver["reveladas"].add(suceso["a"])
                self.temblor = 10
                self.efectos.texto(x, y - 40, f"{suceso['monedas']}", "#ff6b52")
                self.anotar(f"¡{nombre} cayó en una trampa!")
                total = self.cuadros(14)
                for k in range(1, total + 1):
                    t = k / total
                    self.vis[i] = [x, y + t * self.ch * 0.3, 1 - t]
                    yield
                self.efectos.estallar(x, y, ("#5a3312", "#222222", "#ff8420"), 24)
            elif tipo == "reaparece":
                total = self.cuadros(6)
                for k in range(1, total + 1):
                    self.vis[i] = [x, y, k / total]
                    yield
            elif tipo == "aturdido":
                self.efectos.texto(x, y - 40, "Aturdido: pierde turno", "white")
                self.anotar(f"{nombre} pierde el turno")
                yield from self.reposo(8)
                self.aturdidos.discard(i)
            elif tipo == "cristal":
                self.temblor = 14
                for _ in range(3):
                    self.efectos.estallar(
                        x, y, ("#d78bff", "#ffe27a", "white"), 30, 320)
                    self.efectos.onda(x, y, self.cw * 2.5, "#d78bff")
                    yield from self.reposo(5)
                self.efectos.texto(x, y - 50, f"+{suceso['monedas']} ¡CRISTAL!",
                                   "#fff36b")
                self.anotar(f"¡{nombre} toma el cristal!")
                yield from self.reposo(14)
        self.sincronizar()
        for i, comp in enumerate(self.mundo.competidores):
            self.vis[i] = [*self.punto(comp.pos), 1.0]

    def reposo(self, base):
        for _ in range(self.cuadros(base)):
            yield

    # ---------- ciclo y dibujo ----------
    #
    # Tk pinta TODO lo que cae dentro del rectángulo que cambió. Por eso:
    #  - el escenario fijo es una sola imagen,
    #  - cada objeto se dibuja una vez y después solo se mueve,
    #  - los adornos que cambian por todo el tablero (frutas que flotan,
    #    cristal que brilla) se actualizan 8 veces por segundo, y los
    #    movimientos de los personajes, 30 veces por segundo.

    def ciclo(self):
        ahora = time.perf_counter()
        if self.tiempo_real:
            # La lógica avanza según el reloj: si pintar tarda más, el juego
            # no se vuelve lento, solo salta algún cuadro.
            self.acum = min(self.acum + ahora - self.ultimo, 0.2)
            pasos = 0
            while self.acum >= CUADRO / 1000 and pasos < 4:
                self.acum -= CUADRO / 1000
                self.avanzar()
                pasos += 1
        else:
            self.avanzar()           # pruebas automáticas: un paso por llamada
        self.ultimo = ahora
        self.dibujar()
        self.programar_cuadro(self.ciclo, ahora)

    def avanzar(self):
        """Un paso de la lógica (1/30 s): animaciones y turnos."""
        if self.pausado:
            return
        dt = CUADRO / 1000
        self.t += dt
        self.cuadro_n += 1
        self.efectos.avanzar(dt)
        if self.animacion is not None:
            try:
                next(self.animacion)
            except StopIteration:
                self.animacion = None
                self.pausa_ia = self.cuadros(3)
        elif self.estado == "jugando":
            if self.mundo.terminado:
                self.terminar_nivel()
            elif not (self.con_humano and self.mundo.turno == 0):
                self.pausa_ia -= 1
                if self.pausa_ia <= 0:
                    self.turno_ia()

    def nuevo(self, *etiquetas):
        """Lo recién dibujado hereda el temblor de pantalla del momento."""
        for etiqueta in etiquetas:
            self.lienzo.move(etiqueta, *self.off)

    def sincronizar_objetos(self):
        """Crea y borra figuras para que coincidan con lo que hay en el mapa."""
        c, s = self.lienzo, self.s
        deseado = {(tipo, casilla) for tipo in TIPOS_OBJETO
                   for casilla in self.ver[tipo]}
        sobran = [k for k in self.objetos if k not in deseado]
        faltan = deseado - self.objetos.keys()
        for clave in sobran:
            tag = self.objetos.pop(clave)[0]
            c.delete(tag, tag + "s")
        for clave in sorted(faltan):
            tipo, casilla = clave
            cx, cy = self.punto(casilla)
            tag = f"o_{tipo}_{casilla[0]}_{casilla[1]}"
            sombra, figura = (tag + "s", "dyn"), (tag, "dyn")
            if tipo == "frutas":
                g.sombra(c, cx, cy + 26 * s, 17 * s, sombra)
                g.fruta(c, cx, cy, s, 0, figura, flotar=False,
                        con_sombra=False)
            elif tipo == "cajas":
                g.caja(c, cx, cy, s, figura)
            elif tipo == "mascaras":
                g.sombra(c, cx, cy + 30 * s, 20 * s, sombra)
                g.mascara(c, cx, cy, s * 0.8, 0, figura, flotar=False)
            elif tipo == "llaves":
                g.sombra(c, cx, cy + 30 * s, 20 * s, sombra)
            else:
                g.hoyo(c, cx, cy, s, figura)
            self.objetos[clave] = [tag, 0.0]
            self.nuevo(tag, tag + "s")
        return bool(sobran or faltan)

    def dibujar(self):
        c, m, s, t = self.lienzo, self.mundo, self.s, self.t

        # Temblor de pantalla: se mueve lo ya dibujado.
        dx = dy = 0
        if self.temblor > 0:
            self.temblor -= 1
            dx, dy = self.azar_visual(self.temblor), self.azar_visual(self.temblor)
        if (dx, dy) != self.off:
            c.move("suelo", dx - self.off[0], dy - self.off[1])
            c.move("dyn", dx - self.off[0], dy - self.off[1])
            self.off = (dx, dy)

        cambio = self.sincronizar_objetos()
        lento = self.cuadro_n % 4 == 0 or self.temblor > 0
        if self.estado != "jugando" and self.adornos_listos:
            lento = False                      # con un aviso encima, todo quieto
        if lento:
            self.adornos_listos = True
            for (tipo, casilla), dato in self.objetos.items():   # flotan
                if tipo in ("frutas", "mascaras"):
                    flote = (math.sin(t * 3 + self.punto(casilla)[0])
                             * (4 if tipo == "frutas" else 3) * s)
                    if abs(flote - dato[1]) > 0.4:
                        c.move(dato[0], 0, flote - dato[1])
                        dato[1] = flote
            c.delete("anim")                                       # brillan
            g.cristal(c, *self.punto(m.cristal), s, t,
                      any(x.llave for x in m.competidores), ("dyn", "anim"))
            for casilla in self.ver["llaves"]:
                g.llave(c, *self.punto(casilla), s, t, ("dyn", "anim"))
            self.nuevo("anim")
            cambio = True

        # Personajes: se dibujan una vez y después solo se desplazan.
        movidos = False
        for i, (x, y, escala) in enumerate(self.vis):
            antes = self.cuerpos[i]
            if antes is None or abs(antes[2] - escala) > 1e-3:
                c.delete(f"p{i}", f"sp{i}")
                g.sombra(c, x, y + 30 * s, 28 * s * escala, (f"sp{i}", "dyn"))
                g.cuerpo(c, x, y, s, i, self.nombres[i], escala)
                self.nuevo(f"p{i}", f"sp{i}")
                movidos = True
            elif (x, y) != antes[:2]:
                c.move(f"p{i}", x - antes[0], y - antes[1])
                c.move(f"sp{i}", x - antes[0], y - antes[1])
                movidos = True
            self.cuerpos[i] = (x, y, escala)

        # Detalles que siguen al personaje (máscara, llave, estrellas...).
        for i, (x, y, escala) in enumerate(self.vis):
            comp = m.competidores[i]
            turno = (self.estado == "jugando" and not m.terminado
                     and self.animacion is None and m.turno == i)
            marca = (comp.llave, comp.mascara, i in self.aturdidos, turno,
                     self.girando if self.girando and self.girando[0] == i
                     else None)
            if not (movidos or lento or marca != self.marcas[i]):
                continue
            self.marcas[i] = marca
            c.delete(f"ex{i}")
            if escala >= 0.9:
                etiqueta = (f"ex{i}", "dyn")
                g.extras(c, x, y, s, i, SimpleNamespace(
                    llave=comp.llave, mascara=comp.mascara,
                    aturdido=i in self.aturdidos), t, etiqueta)
                if marca[4]:
                    k = marca[4][1]
                    for j in range(3):
                        r = self.cw * (0.35 + j * 0.14)
                        c.create_arc(x - r, y - r * 0.55 - j * 6, x + r,
                                     y + r * 0.55 - j * 6, start=k * 70 + j * 120,
                                     extent=220, style="arc",
                                     outline=g.COLORES[i], width=5 - j,
                                     tags=etiqueta)
                if turno:
                    arriba = y - 66 * s + math.sin(t * 8) * 4
                    g.poligono(c, (x - 9, arriba - 12, x + 9, arriba - 12, x,
                                   arriba), g.COLORES[i], "white", 2,
                               tags=etiqueta)
                self.nuevo(f"ex{i}")
            cambio = True

        # Casillas que puedes elegir en tu turno.
        yo = m.competidores[0]
        opciones = (self.mi_turno(), self.modo_salto, yo.pos, yo.recarga_giro,
                    yo.recarga_salto)
        if lento or opciones != self.opciones:
            self.opciones = opciones
            c.delete("res")
            if opciones[0]:
                self.resaltar_opciones()
                self.nuevo("res")
                c.tag_lower("res", "sp0")
            cambio = True

        if cambio:
            for i in sorted(range(3), key=lambda k: self.vis[k][1]):
                for etiqueta in (f"sp{i}", f"p{i}", f"ex{i}"):
                    c.tag_raise(etiqueta)

        c.delete("efx")                       # chispas y textos que suben
        if self.efectos.particulas or self.efectos.textos or self.efectos.ondas:
            self.efectos.dibujar(c, ("dyn", "efx"))
            self.nuevo("efx")
            cambio = True
        if cambio:
            c.tag_raise("capa")
        self.actualizar_panel()

    @staticmethod
    def azar_visual(fuerza):
        # Usa un azar aparte para no alterar las decisiones de las IA.
        return random.randint(-1, 1) * min(6, fuerza)

    def resaltar_opciones(self):
        c, m = self.lienzo, self.mundo
        yo = m.competidores[0]
        for accion in m.acciones_validas(0):
            if accion in ("giro", "esperar"):
                continue
            salto = accion.startswith("salto_")
            if salto != self.modo_salto:
                continue
            cx, cy = self.punto(m.destino(0, accion))
            r = self.cw / 2 - 6 + math.sin(self.t * 7) * 2
            c.create_rectangle(cx - r, cy - r * 0.8, cx + r, cy + r * 0.8,
                               outline="#35e8ff" if salto else "#39ff6a",
                               width=3, tags=("dyn", "res"))
        if yo.recarga_giro == 0 and any(
                vecinas(yo.pos, r.pos) for r in m.competidores[1:]):
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    casilla = sumar(yo.pos, (dx, dy))
                    if (dx or dy) and m.dentro(casilla):
                        cx, cy = self.punto(casilla)
                        c.create_oval(cx - 8, cy - 6, cx + 8, cy + 6,
                                      outline="#ff3b2f", width=3,
                                      tags=("dyn", "res"))

    def fijar(self, item, **opciones):
        """itemconfigure solo si algo cambió (cada cambio hace repintar)."""
        previo = self.cache.setdefault(item, {})
        cambios = {k: v for k, v in opciones.items() if previo.get(k) != v}
        if cambios:
            previo.update(cambios)
            self.lienzo.itemconfigure(item, **cambios)

    def actualizar_panel(self):
        m = self.mundo
        self.fijar(self.cabecera, text=(
            f"NIVEL {self.numero + 1} · {m.nivel['nombre']}      "
            f"Ronda {m.ronda}/{m.nivel['rondas']}"))
        for i, (marco, lineas) in enumerate(self.tarjetas):
            comp = m.competidores[i]
            tiene = "  ".join(filter(None, (
                "🔑 Llave" if comp.llave else "",
                "🎭 Máscara" if comp.mascara else ""))) or "Sin objetos"
            recargas = "   ".join(
                f"{nombre}: {'listo' if not v else f'en {min(v, RECARGA)}'}"
                for nombre, v in (("Giro", comp.recarga_giro),
                                  ("Salto", comp.recarga_salto)))
            textos = (f"{comp.monedas} monedas",
                      f"{tiene}     Campaña: {self.totales[i]}", recargas)
            for item, texto in zip(lineas, textos):
                self.fijar(item, text=texto)
            activo = self.estado == "jugando" and m.turno == i
            self.fijar(marco, width=5 if activo else 2)
        self.fijar(self.texto_registro, text="\n".join(self.registro))
        if self.pausado:
            ayuda = "PAUSA"
        elif self.mi_turno():
            ayuda = ("MODO SALTO: elige la dirección (J para cancelar)"
                     if self.modo_salto else
                     "TU TURNO · flechas mover · J saltar · Espacio atacar · "
                     "E esperar")
        elif self.estado == "jugando":
            ayuda = f"Juega {self.nombres[m.turno]}…"
        else:
            ayuda = ""
        self.fijar(self.ayuda, text=ayuda)
        color = "#35e8ff" if self.modo_salto else g.BORDE
        if self.cache.get("bg_salto") != color:
            self.cache["bg_salto"] = color
            self.botones["salto"].config(bg=color)


class Dojo(Pantalla):
    """Entrenamiento en vivo: se ve cómo cambian los pesos y las victorias."""

    SERIES = (("Maniquí (reglas fijas)", "#b8b8b8"),
              ("Kira · Q-learning", g.COLORES[1]),
              ("Zed · SARSA", g.COLORES[2]))
    GX1, GY1, GX2, GY2 = 30, 120, 550, 500

    def __init__(self, app):
        super().__init__(app)
        self.entrenamiento = Entrenamiento()
        self.activo = False
        self.turbo = tk.BooleanVar(self, True)
        c = self.lienzo
        self.titulo(ANCHO / 2, 30, "DOJO · ASÍ APRENDEN", 32)
        self.texto(ANCHO / 2, 62, "Kira y Zed empiezan sin saber nada y juegan "
                   "partidas contra un maniquí y entre sí.", 14, g.CLARO)
        self.texto(290, 98, "% DE VICTORIAS (últimas 60 partidas)", 15,
                   g.BORDE, True)
        self.caja(self.GX1, self.GY1, self.GX2, self.GY2)
        self.resumenes = [
            self.texto(40, 528 + i * 26, "", 15, color, True, anchor="w")
            for i, (_, color) in enumerate(self.SERIES)]
        self.estado = self.texto(40, 622, "", 14, anchor="w")

        self.texto(830, 98, "LO QUE VALE CADA COSA (pesos w)", 15, g.BORDE, True)
        self.caja(575, 120, 1075, 620)
        self.texto(755, 136, "◀ lo evita", 12, "#ff8a75", anchor="e")
        self.texto(905, 136, "lo busca ▶", 12, "#7dff6b", anchor="w")
        self.centro = 830
        c.create_line(self.centro, 146, self.centro, 612, fill="#7a5a3a")
        self.barras = []
        for k, (_, texto) in enumerate(CARACTERISTICAS[1:]):
            y = 160 + k * 29
            self.texto(585, y, texto, 12, anchor="w")
            barras = [c.create_rectangle(0, 0, 0, 0, fill=g.COLORES[j],
                                         outline="") for j in (1, 2)]
            self.barras.append((y, barras))
        self.texto(830, 636, "Rosa: Kira (Q-learning)   ·   Morado: Zed (SARSA)",
                   12, "#c9b49a")

        panel = tk.Frame(c, bg=g.PANEL)
        self.boton_iniciar = boton(panel, "▶ Entrenar", self.alternar, 14, True)
        self.boton_iniciar.pack(side="left", padx=5)
        tk.Checkbutton(
            panel, text="Turbo", variable=self.turbo, bg=g.PANEL, fg="white",
            selectcolor=g.PANEL, activebackground=g.PANEL, takefocus=0,
            activeforeground="white", font=(FUENTE, -14),
        ).pack(side="left", padx=8)
        for texto, accion, ancho in (
                ("↺ Empezar de cero", self.reiniciar, 18),
                ("💾 Guardar para jugar", self.guardar, 20),
                ("Menú", app.menu, 10)):
            boton(panel, texto, accion, ancho, True).pack(side="left", padx=5)
        self.boton_musica(panel, 15).pack(side="left", padx=5)
        c.create_window(ANCHO / 2, 678, window=panel)
        self.dibujados = None
        self.aviso = "Pulsa «Entrenar»."
        self.ciclo()

    def alternar(self):
        self.activo = not self.activo
        self.boton_iniciar.config(
            text="⏸ Pausar" if self.activo else "▶ Entrenar")
        self.aviso = "Entrenando…" if self.activo else "En pausa."

    def reiniciar(self):
        self.entrenamiento = Entrenamiento()
        self.dibujados = None
        self.aviso = "Cerebros borrados: vuelven a empezar de cero."

    def guardar(self):
        try:
            guardar_cerebros({PROPIO: self.entrenamiento.cerebro()},
                             ARCHIVO_PROPIO)
        except OSError as problema:
            self.aviso = f"No se pudo guardar: {problema}"
            return
        self.app.dificultad = PROPIO
        self.aviso = (f"Guardado. En el menú aparece «{PROPIO}» para jugar "
                      "contra ellos.")

    def ciclo(self):
        if self.activo:
            if self.turbo.get():
                limite = self.tk.call("clock", "milliseconds") + 40
                while self.tk.call("clock", "milliseconds") < limite:
                    self.entrenamiento.paso()
            else:
                for _ in range(3):
                    self.entrenamiento.paso()
        self.actualizar()
        self.programar(self.ciclo, 20)

    def actualizar(self):
        c, e = self.lienzo, self.entrenamiento
        for item, (nombre, _), (gana, monedas) in zip(
                self.resumenes, self.SERIES, e.resumen()):
            c.itemconfigure(item, text=(
                f"{nombre}:  gana {gana:.0f}%  ·  {monedas:.0f} monedas "
                "por partida"))
        c.itemconfigure(self.estado, text=(
            f"Partidas jugadas: {e.partidas}      {self.aviso}"))
        pesos = [e.agentes["q"].pesos[1:], e.agentes["sarsa"].pesos[1:]]
        tope = max(0.6, max(abs(w) for lista in pesos for w in lista))
        for k, (y, barras) in enumerate(self.barras):
            for j, barra in enumerate(barras):
                largo = pesos[j][k] / tope * 85
                arriba = y - 10 + j * 10
                c.coords(barra, min(self.centro, self.centro + largo), arriba,
                         max(self.centro, self.centro + largo), arriba + 9)
        if self.dibujados != (id(e), len(e.historial)):
            self.dibujados = (id(e), len(e.historial))
            self.graficar()

    def graficar(self):
        c, historial = self.lienzo, self.entrenamiento.historial
        c.delete("grafica")
        izq, der = self.GX1 + 40, self.GX2 - 12
        arriba, abajo = self.GY1 + 14, self.GY2 - 28
        for valor in (0, 25, 50, 75, 100):
            y = abajo - valor / 100 * (abajo - arriba)
            c.create_line(izq, y, der, y, fill="#6b4a2a", dash=(2, 4),
                          tags="grafica")
            self.texto(izq - 6, y, f"{valor}%", 11, g.CLARO, anchor="e",
                       tags="grafica")
        total = historial[-1][0] if historial else 0
        self.texto((izq + der) / 2, self.GY2 - 12,
                   f"partidas de práctica (0 a {total})", 11, g.CLARO,
                   tags="grafica")
        if len(historial) < 2:
            return
        salto = max(1, len(historial) // 250)
        muestra = historial[::salto]
        for i, (_, color) in enumerate(self.SERIES):
            puntos = []
            for partidas, resumen in muestra:
                puntos += [izq + (der - izq) * partidas / total,
                           abajo - resumen[i][0] / 100 * (abajo - arriba)]
            if len(puntos) >= 4:
                c.create_line(puntos, fill=color, width=2 if i == 0 else 3,
                              tags="grafica")


class Aplicacion:
    def __init__(self, raiz):
        self.raiz = raiz
        self.pantalla = None
        self.dificultad = "Normal"
        self.sonido = Sonido()
        self.botones_musica = []
        raiz.title("Batalla de las Gemas · Aprendizaje por refuerzo")
        raiz.resizable(False, False)
        for tecla in ("<KeyPress-m>", "<KeyPress-M>"):
            raiz.bind(tecla, lambda _: self.alternar_musica())
        raiz.protocol("WM_DELETE_WINDOW", self.salir)
        self.menu()

    def alternar_musica(self):
        self.sonido.alternar()
        self.pintar_musica()

    def pintar_musica(self):
        texto = "♪ Música [M]: " + ("no" if self.sonido.silencio else "sí")
        vivos = []
        for b in self.botones_musica:
            try:
                b.config(text=texto)
                vivos.append(b)
            except tk.TclError:          # el botón era de una pantalla cerrada
                pass
        self.botones_musica = vivos

    def salir(self):
        self.sonido.detener()
        self.raiz.destroy()

    def cambiar(self, crear):
        if self.pantalla is not None:
            self.pantalla.destroy()
        self.pantalla = crear()
        self.pantalla.pack()
        self.pantalla.lienzo.focus_set()

    def menu(self):
        self.sonido.musica("menu")
        self.cambiar(lambda: Menu(self))

    def partida(self, con_humano, cerebro):
        self.sonido.musica("batalla")
        self.cambiar(lambda: Partida(self, con_humano, cerebro))

    def dojo(self):
        self.sonido.musica("menu")
        self.cambiar(lambda: Dojo(self))


def main():
    ventana = tk.Tk()
    Aplicacion(ventana)
    ventana.focus_force()
    ventana.mainloop()
