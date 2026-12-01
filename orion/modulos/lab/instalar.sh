#!/usr/bin/env bash
# Laboratorio de simulación de Neo Orión: Octave, Scilab/Xcos, Python (control, bdsim, robótica, MuJoCo) y plantas
# virtuales para PLC; MuJoCo, PyBullet, Drake, Jupyter; CalculiX, OpenFOAM, ParaView.
# Aparte: orion-lab instalar matlab | openplc | openmodelica | chrono.
set -euo pipefail
DEST="$HOME/.orion/modulos/lab"; VENV="$HOME/.orion/venvs/lab"
AQUI="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$DEST" && cp -a "$AQUI"/. "$DEST"/
if ! command -v octave-cli >/dev/null || ! command -v scilab-cli >/dev/null; then
  echo "Instalando Octave y Scilab (pide tu clave)…"
  sudo apt-get install -y octave octave-control octave-signal scilab calculix-ccx openfoam paraview mosquitto-clients || echo "No se pudieron instalar todos: sigue con lo que haya."
fi
python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q numpy scipy matplotlib control bdsim roboticstoolbox-python mujoco pymodbus pybullet drake jupyterlab paho-mqtt
# PyCharm (el editor de los proyectos de control): Flathub si hay flatpak, si no snap
if command -v flatpak >/dev/null; then
  flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo || true
  flatpak install -y --user flathub com.jetbrains.PyCharm-Community || echo "PyCharm quedó pendiente: orion-lab instalar pycharm"
elif command -v snap >/dev/null; then
  sudo snap install pycharm-community --classic || echo "PyCharm quedó pendiente: orion-lab instalar pycharm"
fi
# robots de referencia (estándar Unitree)
"$VENV/bin/python" -c "import sys; sys.path.insert(0, '$DEST'); import modelos; modelos.bajar()" || echo "Robots de referencia pendientes: orion-lab modelos bajar"
mkdir -p "$HOME/Orion/lab/modelos" && cp -n "$AQUI"/ejemplos/*.json "$HOME/Orion/lab/modelos/" 2>/dev/null || true
echo "Laboratorio listo. Prueba: orion-lab motores · orion-lab simular ~/Orion/lab/modelos/lazo_pid.json · orion-lab planta cinta"
