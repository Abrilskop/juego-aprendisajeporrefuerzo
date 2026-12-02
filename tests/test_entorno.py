"""Reglas de la grilla clásica (enunciado original)."""
import random

import pytest

from entorno import EntornoGrilla, generar_obstaculos


def test_configuracion_clasica():
    e = EntornoGrilla()
    assert (e.columnas, e.filas, e.inicio, e.meta) == (4, 4, (1, 1), (4, 4))
    assert e.obstaculos == {(2, 2), (3, 3)}
    assert e.monedas == 50


def test_cada_paso_cuesta_una_moneda():
    e = EntornoGrilla()
    _, r, fin, _ = e.paso("derecha")
    assert (r, e.monedas, fin) == (-1, 49, False)


def test_obstaculo_resta_50_y_termina():
    e = EntornoGrilla()
    e.paso("derecha")
    _, r, fin, info = e.paso("arriba")          # (2,2)
    assert r == -51 and fin and info["resultado"] == "caida"
    assert e.monedas == 0                        # nunca negativo


def test_meta_da_100():
    e = EntornoGrilla(obstaculos=())
    for a in ["derecha"] * 3 + ["arriba"] * 3:
        _, r, fin, info = e.paso(a)
    assert fin and info["resultado"] == "meta" and r == 99
    assert e.monedas == 50 - 5 + 99


def test_pared_cuesta_y_no_mueve():
    e = EntornoGrilla()
    _, r, _, info = e.paso("izquierda")
    assert e.estado == (1, 1) and r == -1 and info["choco_pared"]


def test_monedas_nunca_negativas_ni_fase_sigue():
    e = EntornoGrilla(obstaculos=(), monedas_iniciales=3)
    for _ in range(3):
        e.paso("izquierda")
    assert e.monedas == 0 and e.resultado == "sin_monedas"
    with pytest.raises(RuntimeError):
        e.paso("arriba")


def test_reiniciar_restablece_monedas_y_cuenta_fases():
    e = EntornoGrilla()
    e.paso("derecha")
    f = e.fase
    e.reiniciar()
    assert e.monedas == 50 and e.estado == (1, 1) and e.fase == f + 1


def test_accion_invalida():
    with pytest.raises(ValueError):
        EntornoGrilla().paso("saltar")


def test_obstaculo_fuera_o_en_meta_se_rechaza():
    with pytest.raises(ValueError):
        EntornoGrilla(obstaculos={(9, 9)})
    with pytest.raises(ValueError):
        EntornoGrilla(obstaculos={(4, 4)})


def test_ruta_mas_corta_clasica():
    assert len(EntornoGrilla().ruta_mas_corta()) - 1 == 6


@pytest.mark.parametrize("n", range(10))
def test_mapas_generados_siempre_tienen_solucion(n):
    az = random.Random(n)
    c, f = az.randint(3, 10), az.randint(3, 10)
    obs = generar_obstaculos(c, f, (c * f) // 4, azar=az)
    assert EntornoGrilla(c, f, obs).se_puede_ganar()
