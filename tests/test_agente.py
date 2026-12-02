"""El agente Q-learning tabular encuentra la ruta óptima."""
import random

import pytest

from agente import AgenteQ, episodios_sugeridos
from entorno import EntornoGrilla, generar_obstaculos


def entrenar(env, semilla):
    ag = AgenteQ(env, episodios_sugeridos(env.columnas, env.filas), semilla)
    for _ in range(ag.objetivo):
        ag.entrenar_episodio()
    return ag


@pytest.mark.parametrize("semilla", range(15))
def test_clasico_4x4_encuentra_la_ruta_optima(semilla):
    env = EntornoGrilla()
    ag = entrenar(env, semilla)
    ruta = ag.ruta_aprendida()
    assert ruta is not None and len(ruta) == len(env.ruta_mas_corta())
    assert not set(ruta) & env.obstaculos


@pytest.mark.parametrize("semilla", range(6))
def test_mapas_aleatorios_ruta_optima(semilla):
    az = random.Random(semilla)
    c, f = az.randint(4, 8), az.randint(4, 8)
    env = EntornoGrilla(c, f, generar_obstaculos(c, f, (c * f) // 5, azar=az))
    ag = entrenar(env, semilla)
    ruta = ag.ruta_aprendida()
    assert ruta is not None and len(ruta) == len(env.ruta_mas_corta())


def test_epsilon_decrece():
    ag = AgenteQ(EntornoGrilla(), 100, 1)
    e0 = ag.epsilon
    ag.episodios = 100
    assert e0 == pytest.approx(0.40) and ag.epsilon == pytest.approx(0.02)


def test_sin_entrenar_no_hay_ruta_aprendida():
    assert AgenteQ(EntornoGrilla(), 100, 1).ruta_aprendida() is None
