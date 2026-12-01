# Etapa 50 · Neo Orión: código, interfaz, servicios, catálogo, identidad y (opcional) capa personal.
D=/opt/orion
rm -rf "$CHROOT$D"; mkdir -p "$CHROOT$D" "$CHROOT/usr/share/orion" "$CHROOT/etc/orion"
# el CAD por código (lo único en Python: build123d/CadQuery lo son) y los módulos instalables
for m in "$ROOT_DIR"/orion/orion_* "$ROOT_DIR"/orion/modulos; do
  [ -e "$m" ] && cp -a "$m" "$CHROOT$D/"
done
find "$CHROOT$D" -name __pycache__ -prune -exec rm -rf {} +
# laboratorio de simulación: comando orion-lab (el entorno de Python se arma con «orion-lab instalar» o aquí si WITH_SIM)
if [ -x "$CHROOT$D/modulos/lab/orion-lab" ]; then
  ln -sf "$D/modulos/lab/orion-lab" "$CHROOT/usr/local/bin/orion-lab"
  if enabled WITH_SIM; then
    # laboratorio completo: control (método Bajo Control), MuJoCo, PyBullet, Modbus, MQTT
    echo "python3 -m venv /opt/orion/lab-venv && /opt/orion/lab-venv/bin/pip install -q numpy scipy matplotlib control bdsim pymodbus mujoco pybullet paho-mqtt pytest || true" | in_chroot
    # robots de referencia (estándar Unitree, BSD-3): Go1 y G1 vienen en la ISO; el resto con «orion-lab modelos bajar»
    git clone -q --depth 1 --filter=blob:none --sparse https://github.com/google-deepmind/mujoco_menagerie.git "$CHROOT/usr/share/orion/modelos/menagerie" \
      && git -C "$CHROOT/usr/share/orion/modelos/menagerie" sparse-checkout set unitree_go1 unitree_g1 \
      && rm -rf "$CHROOT/usr/share/orion/modelos/menagerie/.git" || echo "aviso: no se pudieron bajar los robots de referencia"
  elif enabled WITH_DESKTOP; then
    # MuJoCo va sí o sí en toda edición con escritorio (lite incluida), aunque no venga el laboratorio completo
    echo "python3 -m venv /opt/orion/lab-venv && /opt/orion/lab-venv/bin/pip install -q numpy scipy matplotlib control mujoco paho-mqtt pytest || true" | in_chroot
  fi
fi
# ACG (Biblia ACG): consola orion-acg y la Biblia en PDF (pública)
if [ -x "$CHROOT$D/modulos/acg/orion-acg" ]; then
  ln -sf "$D/modulos/acg/orion-acg" "$CHROOT/usr/local/bin/orion-acg"
  mkdir -p "$CHROOT/usr/share/doc/neo-orion/acg" && cp "$ROOT_DIR"/docs/acg/Biblia_ACG.pdf "$ROOT_DIR"/docs/acg/BIBLIA_ACG.md "$CHROOT/usr/share/doc/neo-orion/acg/"
fi
# overlay (servicios, scripts, catálogo) y la interfaz más reciente desde hud/
overlay_copy .
mkdir -p "$CHROOT/usr/share/orion/hud" "$CHROOT/usr/share/orion/instalador"
cp "$ROOT_DIR"/hud/index.html "$ROOT_DIR"/hud/laboratorio.html "$ROOT_DIR"/hud/marathon.js "$CHROOT/usr/share/orion/hud/"
cp "$ROOT_DIR"/hud/instalar.html "$ROOT_DIR"/hud/marathon.js "$CHROOT/usr/share/orion/instalador/"
[ -d "$ROOT_DIR/hud/lib" ] && cp -a "$ROOT_DIR/hud/lib" "$CHROOT/usr/share/orion/hud/"
for d in hud instalador; do cp -a "$ROOT_DIR/hud/fuentes" "$CHROOT/usr/share/orion/$d/"; done   # letras sin internet
cp "$ROOT_DIR/config/ia-catalogo.json" "$ROOT_DIR/config/modulos.json" "$ROOT_DIR/config/capas.json" "$CHROOT/usr/share/orion/"
cp "$ROOT_DIR/config/identidad.yaml" "$CHROOT/etc/orion/identidad.yaml"
cp -a "$ROOT_DIR/config/robots" "$CHROOT/usr/share/orion/"       # perfiles de robot (el núcleo trae uno de respaldo)
cp -a "$ROOT_DIR/catalogo" "$CHROOT/usr/share/orion/"
printf '%s %s "%s" · edición %s · %s\n' "$DISTRO_NAME" "$DISTRO_VERSION" "$DISTRO_CODENAME" "$EDITION" "$(date +%F)" > "$CHROOT/etc/orion/version"
# capa personal: solo si se pide (CAPA=<nombre>, carpeta capas/<nombre>); la ISO limpia no la lleva
if [ -n "${CAPA:-}" ] && [ -d "$ROOT_DIR/capas/$CAPA" ]; then
  log "Capa personal $CAPA incluida (ISO privada)"
  mkdir -p "$CHROOT/usr/share/orion/capas"; cp -a "$ROOT_DIR/capas/$CAPA" "$CHROOT/usr/share/orion/capas/"
fi
# entorno Python SOLO para el CAD (build123d se instala cuando se pide); el resto es el núcleo en Rust
# ORION_CA=/ruta/ca.crt: certificado extra si el equipo que compila sale a internet por un proxy con su propia CA
PIPCERT=""
if [ -n "${ORION_CA:-}" ] && [ -f "$ORION_CA" ]; then cp "$ORION_CA" "$CHROOT/tmp/orion-ca.crt"; PIPCERT="--cert /tmp/orion-ca.crt"; fi
cat <<IN | in_chroot
python3 -m venv --system-site-packages $D/venv
echo "$D" > \$($D/venv/bin/python3 -c 'import site;print(site.getsitepackages()[0])')/orion.pth
systemctl enable orion-primer-arranque.service
if command -v cage >/dev/null; then systemctl enable orion-sesion.service; systemctl disable getty@tty1.service 2>/dev/null || true; fi
systemctl set-default multi-user.target
rm -f /tmp/orion-ca.crt
IN
# nombre del sistema
sed -i "s/^PRETTY_NAME=.*/PRETTY_NAME=\"$DISTRO_NAME $DISTRO_VERSION ($DISTRO_CODENAME)\"/" "$CHROOT/usr/lib/os-release"
