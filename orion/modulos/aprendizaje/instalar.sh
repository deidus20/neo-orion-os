#!/usr/bin/env bash
# Instalar el módulo de aprendizaje automático de Neo Orión

set -euo pipefail                                              # se detiene ante cualquier error
DEST="$HOME/.orion/modulos/aprendizaje"                        # dónde queda el módulo
VENV="$HOME/.orion/venvs/aprendizaje"                          # entorno aislado de Python
AQUI="$(cd "$(dirname "$0")" && pwd)"                          # carpeta de este instalador

mkdir -p "$DEST" && cp -a "$AQUI"/. "$DEST"/                   # copia el módulo
python3 -m venv "$VENV"                                        # crea el entorno
"$VENV/bin/pip" install -q --upgrade pip                       # pip al día
"$VENV/bin/pip" install -q numpy matplotlib pytest             # base: algoritmos en NumPy, gráficos y pruebas
"$VENV/bin/pip" install -q torch --index-url https://download.pytorch.org/whl/cpu || "$VENV/bin/pip" install -q torch || echo "PyTorch quedó pendiente (redes neuronales)"   # redes (CPU; con GPU NVIDIA usar el índice cu12x)
mkdir -p "$HOME/Orion/ml"                                      # carpeta de trabajo (modelos, conocimiento, especialistas)
ln -sf "$DEST/orion-ml" "$HOME/.local/bin/orion-ml" 2>/dev/null || true   # orden en la terminal
command -v ollama >/dev/null || echo "Ollama no está: los maestros locales aparecerán cuando el primer arranque lo instale."   # aviso
echo "Listo. Prueba: orion-ml maestros · orion-ml curso gradiente · orion-ml experimentos"   # siguiente paso
