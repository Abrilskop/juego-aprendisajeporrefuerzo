# Batalla de las Gemas

Juego de estrategia (Python + tkinter) donde juegas contra dos IA que aprenden por refuerzo: KIRA (Q-learning) y ZED (SARSA).

```powershell
python batalla.py            # el juego
python -m pytest             # pruebas (78)
```

Documentación completa y presentación en [docs/](docs/).

## Versión web

`docs/index.html` es el juego completo en el navegador (arte vectorial, música sintetizada, aprendizaje en vivo y Dojo). Se genera con `python generar_web.py` a partir de `web/juego.template.html` y se prueba con `node tests/web_test.js`.
