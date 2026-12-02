"""Interfaz sin mirar la pantalla: campañas completas, pausa, Dojo y audio."""
import random
import tkinter as tk
import wave

import pytest

import arena.app as A
from arena.audio_gen import EFECTOS, PISTAS, generar_todo
from arena.sonido import Sonido


@pytest.fixture
def app(tmp_path, monkeypatch):
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("no hay pantalla disponible: " + str(__import__("sys").exc_info()[1]))
    raiz.withdraw()
    monkeypatch.setattr(A, "TIEMPO_REAL", False)
    monkeypatch.setattr(A, "ARCHIVO_PROPIO", tmp_path / "propios.json")
    errores = []
    raiz.report_callback_exception = lambda *a: errores.append(a)
    # sin audio real durante las pruebas
    monkeypatch.setattr(A.Sonido, "musica", lambda *a, **k: None)
    monkeypatch.setattr(A.Sonido, "efecto", lambda *a, **k: None)
    monkeypatch.setattr(A.Sonido, "generar_en_segundo_plano", lambda self: None)
    aplicacion = A.Aplicacion(raiz)
    aplicacion.errores = errores
    yield aplicacion
    raiz.destroy()
    assert not errores, errores


def tecla(p, k, shift=False):
    p.al_pulsar(type("E", (), {"keysym": k, "state": 1 if shift else 0}))


def paso(p):
    p.after_cancel(p.pendiente)
    p.ciclo()


def avanzar(p, hasta, limite=200000):
    for _ in range(limite):
        if hasta():
            return
        paso(p)
    raise AssertionError("la partida no avanza")


def campana(app, dificultad, humano):
    app.menu()
    app.pantalla.dificultad.set(dificultad)
    app.pantalla.jugar(humano)
    p = app.pantalla
    az = random.Random(5)
    niveles = 0
    if not humano:
        p.velocidad = 2
    while p.estado != "campeon":
        if p.estado in ("intro", "fin_nivel"):
            niveles += p.estado == "fin_nivel"
            tecla(p, "Return")
            continue
        avanzar(p, lambda: p.mi_turno() or p.estado != "jugando")
        if p.mi_turno():          # teclas y clics al azar, válidos o no
            r = az.random()
            if r < 0.55:
                tecla(p, az.choice(["Up", "Down", "Left", "Right", "w", "a", "s", "d"]),
                      az.random() < 0.2)
            elif r < 0.65:
                tecla(p, "space")
            elif r < 0.7:
                tecla(p, "j")
            elif r < 0.8:
                tecla(p, "e")
            else:
                p.al_clic(type("E", (), {"x": az.randrange(0, 760),
                                          "y": az.randrange(0, 700)}))
            paso(p)
    return p, niveles


@pytest.mark.parametrize("dificultad", ["Fácil", "Normal", "Difícil"])
@pytest.mark.parametrize("humano", [True, False])
def test_campana_completa(app, dificultad, humano):
    p, niveles = campana(app, dificultad, humano)
    assert niveles >= 4 and len(p.totales) == 3
    assert all(t >= 0 for t in p.totales)
    tecla(p, "Return")
    assert isinstance(app.pantalla, A.Menu)


def test_pausa_congela_la_partida(app):
    app.pantalla.jugar(False)
    p = app.pantalla
    tecla(p, "Return")
    tecla(p, "p")
    ronda = p.mundo.ronda
    for _ in range(200):
        paso(p)
    assert p.mundo.ronda == ronda and p.mundo.indice == 0


def test_dojo_entrena_guarda_y_se_puede_jugar(app):
    app.dojo()
    d = app.pantalla
    for _ in range(40):
        d.entrenamiento.partida()
    d.after_cancel(d.pendiente)
    d.ciclo()
    d.guardar()
    app.menu()
    assert "Mi entrenamiento" in app.pantalla.cerebros
    app.pantalla.dificultad.set("Mi entrenamiento")
    app.pantalla.jugar(True)
    tecla(app.pantalla, "Return")
    for _ in range(50):
        paso(app.pantalla)


def test_dibujo_rapido_en_el_nivel_mas_grande(app):
    import time
    app.pantalla.jugar(False)
    p = app.pantalla
    p.numero = 4
    p.cargar_nivel()
    tecla(p, "Return")
    t = time.perf_counter()
    for _ in range(100):
        paso(p)
        app.raiz.update_idletasks()
    ms = (time.perf_counter() - t) / 100 * 1000
    assert ms < 40, f"{ms:.1f} ms por cuadro es demasiado lento"


def test_audio_se_genera_y_es_valido(tmp_path):
    generar_todo(tmp_path, avisar=lambda _: None)
    for nombre in (*PISTAS, *EFECTOS):
        with wave.open(str(tmp_path / f"{nombre}.wav")) as w:
            assert w.getnframes() > 0 and w.getframerate() >= 8000


def test_sonido_sin_archivos_no_rompe(tmp_path):
    s = Sonido(carpeta=tmp_path / "vacia")
    s.disponible = False
    s.musica("menu")
    s.efecto("fruta")
    assert s.alternar() in (True, False)
