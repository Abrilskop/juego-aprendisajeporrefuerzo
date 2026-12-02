"""Genera docs/index.html (versión web) con los pesos de arena/cerebros.json.

Ejecutar:  python generar_web.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def main():
    plantilla = (RAIZ / "web" / "juego.template.html").read_text(encoding="utf-8")
    cerebros = json.loads((RAIZ / "arena" / "cerebros.json").read_text(encoding="utf-8"))
    html = plantilla.replace("/*CEREBROS*/null", json.dumps(cerebros))
    (RAIZ / "docs" / "index.html").write_text(html, encoding="utf-8")
    print("docs/index.html generado")


if __name__ == "__main__":
    main()
