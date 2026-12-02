"""Aprendizaje por refuerzo de la Batalla."""
import random

import pytest

from arena.ia import (ARCHIVO_BASE, CARACTERISTICAS, N, AgenteArena, Entrenamiento,
                      Maniqui, Vista, cargar_cerebros)
from arena.mundo import Mundo


def test_cerebros_base_cargan_con_las_tres_dificultades():
    c = cargar_cerebros(ARCHIVO_BASE)
    assert set(c) == {"Fácil", "Normal", "Difícil"}
    assert all(len(v["q"]) == N == len(v["sarsa"]) == 17 for v in c.values())


def test_caracteristicas_acotadas_y_con_sesgo():
    az = random.Random(1)
    for s in range(60):
        m = Mundo(s % 5, azar=az)
        for _ in range(30):
            if m.terminado:
                break
            i = m.turno
            v = Vista(m, i)
            for a in m.acciones_validas(i):
                f = v.caracteristicas(a)
                assert len(f) == N and f[0] == 1.0
                assert all(-1.0001 <= x <= 1.0001 for x in f), (a, f)
            m.actuar(az.choice(m.acciones_validas(i)))


def test_la_ia_no_ve_trampas_ocultas():
    m = Mundo(1, azar=random.Random(7))
    oculta = next(iter(m.trampas))
    v = Vista(m, 0)
    assert oculta not in m.reveladas
    # la distancia se calcula a través de trampas desconocidas
    assert oculta in v.objetivo or oculta in m.rocas


def test_tipo_invalido():
    with pytest.raises(ValueError):
        AgenteArena("dqn")


def test_q_y_sarsa_difieren_solo_en_el_objetivo():
    """Con exploración forzada, Q usa el máximo y SARSA la jugada real."""
    m = Mundo(0, azar=random.Random(2))
    q = AgenteArena("q", pesos=[0.3] * N, epsilon=1.0, azar=random.Random(0))
    s = AgenteArena("sarsa", pesos=[0.3] * N, epsilon=1.0, azar=random.Random(0))
    for ag in (q, s):
        ag.decidir(m, m.turno)
        m.competidores[m.turno].recompensa = 0
        ag.decidir(m, m.turno)
    assert q.pesos != s.pesos


def test_el_aprendizaje_corrige_los_pesos_hacia_la_recompensa():
    m = Mundo(0, azar=random.Random(2))
    ag = AgenteArena("q", epsilon=0.0, azar=random.Random(0))
    ag.decidir(m, m.turno)
    m.competidores[m.turno].recompensa = 100        # premio enorme
    ag.decidir(m, m.turno)
    assert ag.ultimo_error > 0 and any(w > 0 for w in ag.pesos)


def test_el_entrenamiento_aprende_las_prioridades_correctas():
    ent = Entrenamiento(objetivo=300, azar=random.Random(4))
    for _ in range(300):
        ent.partida()
    for tipo in ("q", "sarsa"):
        w = dict(zip((c for c, _ in CARACTERISTICAS), ent.agentes[tipo].pesos))
        assert w["cristal"] == max(w.values())        # lo más valioso
        assert w["cristal"] > w["llave"] > 0
        assert w["trampa"] < 0                        # las evita


def test_los_cerebros_entrenados_ganan_mas_que_el_novato():
    """La dificultad Difícil debe ser mejor que Fácil frente al maniquí."""
    cer = cargar_cerebros(ARCHIVO_BASE)
    def victorias(nombre):
        gana = 0
        for s in range(150):
            az = random.Random(1000 + s)
            m = Mundo(s % 5, ("MANIQUI", "KIRA", "ZED"), az, primero=s % 3)
            ctrl = [Maniqui(az),
                    AgenteArena("q", cer[nombre]["q"], 0.01, azar=az),
                    AgenteArena("sarsa", cer[nombre]["sarsa"], 0.01, azar=az)]
            while not m.terminado:
                i = m.turno
                m.actuar(ctrl[i].decidir(m, i, aprender=False))
            gana += m.clasificacion()[0] != 0
        return gana
    facil, dificil = victorias("Fácil"), victorias("Difícil")
    assert dificil > facil, (facil, dificil)


def test_cargar_cerebros_tolera_archivo_roto(tmp_path):
    f = tmp_path / "x.json"
    f.write_text("{no es json", encoding="utf-8")
    assert cargar_cerebros(f) == {}
    assert cargar_cerebros(tmp_path / "no_existe.json") == {}
