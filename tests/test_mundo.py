"""Reglas de la Batalla de las Gemas."""
import random

import pytest

from arena.mundo import (CASTIGO_TRAMPA, NIVELES, PREMIO_CRISTAL, Mundo,
                         vecinas)


def jugar_al_azar(p):
    az = random.Random(p)
    m = Mundo(p % len(NIVELES), azar=az, primero=p % 3)
    pasos = 0
    while not m.terminado:
        m.actuar(az.choice(m.acciones_validas(m.turno)))
        pasos += 1
        assert pasos < 600
        yield m


def test_invariantes_en_1000_partidas_al_azar():
    for p in range(1000):
        for m in jugar_al_azar(p):
            pos = [c.pos for c in m.competidores]
            assert len(set(pos)) == 3, "dos en una casilla"
            assert all(m.dentro(q) and q not in m.rocas for q in pos)
            assert all(c.monedas >= 0 for c in m.competidores)
            llaves = len(m.llaves) + sum(c.llave for c in m.competidores)
            assert llaves <= m.nivel["llaves"]
            assert llaves == m.nivel["llaves"] or m.terminado


@pytest.mark.parametrize("nivel", range(len(NIVELES)))
def test_mapa_justo_y_resoluble(nivel):
    for s in range(40):
        m = Mundo(nivel, azar=random.Random(s))
        assert m.cristal in m.zona
        assert all(c.inicio in m.zona for c in m.competidores)
        assert not m.trampas & m.rocas
        # los tres arrancan a igual distancia (manhattan) del cristal
        d = {abs(c.inicio[0] - m.cristal[0]) + abs(c.inicio[1] - m.cristal[1])
             for c in m.competidores}
        assert len(d) == 1
        # nada pegado a las salidas
        for c in m.competidores:
            for obj in m.rocas | m.trampas:
                assert abs(obj[0] - c.inicio[0]) + abs(obj[1] - c.inicio[1]) > 1


def test_acciones_ilegales_se_rechazan():
    m = Mundo(0, azar=random.Random(1))
    i = m.turno
    ilegales = [a for a in ("arriba", "abajo", "izquierda", "derecha")
                if a not in m.acciones_validas(i)]
    assert ilegales, "en una esquina siempre hay un movimiento ilegal"
    with pytest.raises(ValueError):
        m.actuar(ilegales[0])


def poner(m, i, pos):
    m.competidores[i].pos = pos


def test_trampa_resta_50_y_quita_la_llave():
    m = Mundo(1, azar=random.Random(2))
    i = m.turno
    c = m.competidores[i]
    c.mascara = False
    c.llave = True
    trampa = next(iter(m.trampas))
    # a un paso de la trampa, en una casilla libre
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        origen = (trampa[0] - d[0], trampa[1] - d[1])
        if (m.dentro(origen) and origen not in m.rocas | m.trampas
                and m.ocupante(origen) is None and origen != m.cristal):
            c.pos = origen
            nombre = {(1, 0): "derecha", (-1, 0): "izquierda",
                      (0, 1): "abajo", (0, -1): "arriba"}[d]
            break
    antes = c.monedas
    sucesos = m.actuar(nombre)
    assert any(s["tipo"] == "caida" for s in sucesos)
    assert c.monedas == max(0, antes - 1 + CASTIGO_TRAMPA)
    assert not c.llave and c.pos != trampa and trampa in m.reveladas


def test_mascara_absorbe_una_trampa():
    m = Mundo(1, azar=random.Random(2))
    i = m.turno
    c = m.competidores[i]
    c.mascara = True
    trampa = next(iter(m.trampas))
    m.trampas = {trampa}
    c.pos = (trampa[0] - 1, trampa[1])
    if not m.dentro(c.pos) or c.pos in m.rocas or m.ocupante(c.pos, i) is not None:
        pytest.skip("casilla de salida no apta en esta semilla")
    antes = c.monedas
    m.actuar("derecha")
    assert not c.mascara and c.monedas == antes - 1 and c.pos == trampa


def test_giro_golpea_roba_monedas_y_llave():
    m = Mundo(0, azar=random.Random(3))
    i = m.turno
    j = (i + 1) % 3
    a, b = m.competidores[i], m.competidores[j]
    a.pos, b.pos = (3, 3), (3, 4)
    m.rocas.discard((3, 3)); m.rocas.discard((3, 4))
    a.mascara = b.mascara = False
    a.llave, b.llave = False, True
    ma, mb = a.monedas, b.monedas
    sucesos = m.actuar("giro")
    assert b.monedas == mb - 15 and a.monedas == ma - 2 + 15
    assert a.llave and not b.llave and a.golpes == 1
    # el aturdimiento se cobra en el turno siguiente de la víctima
    assert any(x["tipo"] == "aturdido" and x["quien"] == j for x in sucesos)
    assert m.turno == (j + 1) % 3


def test_recarga_del_giro():
    m = Mundo(0, azar=random.Random(3))
    i = m.turno
    m.actuar("giro")
    # hasta que vuelva a ser su turno quedan 3 turnos propios de recarga
    turnos = 0
    while not m.terminado and "giro" not in m.acciones_validas(i):
        while m.turno != i and not m.terminado:
            m.actuar(random.Random(0).choice(m.acciones_validas(m.turno)))
        if m.terminado:
            break
        if "giro" not in m.acciones_validas(i):
            m.actuar("esperar")
            turnos += 1
    assert turnos >= 2


def test_capturar_cristal_termina_y_da_100():
    m = Mundo(0, azar=random.Random(4))
    i = m.turno
    c = m.competidores[i]
    c.llave = True
    cx, cy = m.cristal
    c.pos = (cx - 1, cy)
    m.rocas.discard(c.pos)
    antes = c.monedas
    m.actuar("derecha")
    assert m.terminado and m.capturo == i
    assert c.monedas == antes - 1 + PREMIO_CRISTAL


def test_cristal_exige_llave():
    m = Mundo(0, azar=random.Random(4))
    i = m.turno
    c = m.competidores[i]
    cx, cy = m.cristal
    c.pos = (cx - 1, cy)
    assert "derecha" not in m.acciones_validas(i)


def test_fin_por_rondas():
    m = Mundo(0, azar=random.Random(5))
    while not m.terminado:
        m.actuar("esperar")
    assert m.ronda == m.nivel["rondas"]


def test_vecinas():
    assert vecinas((1, 1), (2, 2)) and not vecinas((1, 1), (1, 1))
    assert not vecinas((1, 1), (3, 1))
