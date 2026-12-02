"""Reproducción de música y efectos con lo que trae Windows (sin instalar nada).

La música usa winsound (en bucle) y los efectos usan MCI, así suenan a la vez.
Si algo falla o no es Windows, el juego sigue en silencio.
"""

import ctypes
import sys
import threading
from pathlib import Path

from arena.audio_gen import CARPETA, generar_todo

try:
    import winsound
except ImportError:      # no es Windows
    winsound = None


class Sonido:
    MAXIMO_EFECTOS = 6

    def __init__(self, carpeta=CARPETA):
        self.carpeta = Path(carpeta)
        self.silencio = False
        self.pista = None
        self.efectos = []            # alias MCI abiertos
        self.contador = 0
        self.disponible = winsound is not None and sys.platform == "win32"
        self.generando = False
        if self.disponible and not self.faltan_archivos():
            return
        if self.disponible:
            self.generar_en_segundo_plano()

    def faltan_archivos(self):
        return not (self.carpeta / "menu.wav").exists()

    def generar_en_segundo_plano(self):
        """Primera vez sin archivos: se crean sin congelar la ventana."""
        self.generando = True

        def trabajo():
            try:
                generar_todo(self.carpeta, avisar=lambda _: None)
            except OSError:
                self.disponible = False
            self.generando = False
            if self.pista:                     # empieza la música pedida
                pista, self.pista = self.pista, None
                self.musica(pista)

        threading.Thread(target=trabajo, daemon=True).start()

    # ---------- música ----------

    def musica(self, nombre):
        if nombre == self.pista:
            return
        self.pista = nombre
        if not self.disponible or self.silencio or self.generando:
            return
        archivo = self.carpeta / f"{nombre}.wav"
        if not archivo.exists():
            return
        try:
            winsound.PlaySound(str(archivo), winsound.SND_FILENAME
                               | winsound.SND_ASYNC | winsound.SND_LOOP)
        except RuntimeError:
            self.disponible = False

    def alternar(self):
        """Activa o silencia todo. Devuelve True si queda sonando."""
        self.silencio = not self.silencio
        if self.silencio:
            self.detener()
        else:
            pista, self.pista = self.pista, None
            if pista:
                self.musica(pista)
        return not self.silencio

    def detener(self):
        if not self.disponible:
            return
        winsound.PlaySound(None, winsound.SND_PURGE)
        self.cerrar_efectos(todos=True)

    # ---------- efectos ----------

    def _mci(self, orden, devolver=False):
        buffer = ctypes.create_unicode_buffer(64)
        codigo = ctypes.windll.winmm.mciSendStringW(orden, buffer, 63, None)
        return buffer.value if devolver else codigo

    def cerrar_efectos(self, todos=False):
        quedan = []
        for alias in self.efectos:
            if todos or self._mci(f"status {alias} mode", True) != "playing":
                self._mci(f"close {alias}")
            else:
                quedan.append(alias)
        self.efectos = quedan

    def efecto(self, nombre):
        if not self.disponible or self.silencio or self.generando:
            return
        archivo = self.carpeta / f"{nombre}.wav"
        if not archivo.exists():
            return
        self.cerrar_efectos()
        if len(self.efectos) >= self.MAXIMO_EFECTOS:
            return
        self.contador += 1
        alias = f"fx{self.contador}"
        if self._mci(f'open "{archivo}" type waveaudio alias {alias}') == 0:
            self.efectos.append(alias)
            self._mci(f"play {alias}")
