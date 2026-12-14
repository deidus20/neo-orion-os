"""conftest.py — ajustes comunes de pytest para el ACG."""     # qué es

# Elegir el dibujo de MuJoCo antes de que cualquier prueba lo importe

import os                                                      # variables de entorno

if not os.environ.get("DISPLAY"):                              # sin pantalla (servidor, CI, SSH)
    os.environ.setdefault("MUJOCO_GL", "egl")                  # la cámara virtual de F7 dibuja con EGL; con pantalla MuJoCo elige solo
