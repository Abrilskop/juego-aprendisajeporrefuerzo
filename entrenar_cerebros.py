"""Entrena a las dos IA sin pantalla y guarda sus cerebros.

Ejecutar:  python entrenar_cerebros.py
Guarda tres niveles de experiencia en arena/cerebros.json.
"""

import random

from arena.ia import ARCHIVO_BASE, Entrenamiento, guardar_cerebros

# dificultad -> partidas de experiencia
ETAPAS = {"Fácil": 5, "Normal": 400, "Difícil": 2000}


def main(semilla=4):
    entrenamiento = Entrenamiento(objetivo=ETAPAS["Difícil"],
                                  azar=random.Random(semilla))
    cerebros = {}
    for nombre, partidas in ETAPAS.items():
        while entrenamiento.partidas < partidas:
            entrenamiento.partida()
            if entrenamiento.partidas % 100 == 0:
                resumen = entrenamiento.resumen()
                print(f"{entrenamiento.partidas:>5} partidas | victorias "
                      f"maniquí {resumen[0][0]:3.0f}%  Kira {resumen[1][0]:3.0f}%  "
                      f"Zed {resumen[2][0]:3.0f}%", flush=True)
        cerebros[nombre] = entrenamiento.cerebro()
    guardar_cerebros(cerebros, ARCHIVO_BASE)
    print(f"Cerebros guardados en {ARCHIVO_BASE}")


if __name__ == "__main__":
    main()
