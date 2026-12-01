# Siemens (TIA Portal + PLCSIM Advanced) contra la planta virtual

TIA Portal y PLCSIM solo corren en Windows, así que van en una **máquina virtual** (virt-manager / QEMU-KVM, que ya
trae la distro) con tu licencia de Siemens. La planta virtual corre en Linux y la VM le habla por la red.

1. **Planta**: `orion-lab planta cinta 5020`. Escucha en todas las interfaces; desde la VM (red NAT de libvirt) el
   anfitrión es `192.168.122.1`.
2. **PLC**: CPU **S7-1500** en **PLCSIM Advanced** con el adaptador **PLCSIM Virtual Ethernet** (en modo *Softbus* no
   hay TCP hacia afuera). El PLCSIM común (S7-1200) no se conecta a equipos externos por TCP.
3. **Bloque MB_CLIENT** (biblioteca Comunicación → Otros → MODBUS TCP) con `TCON_IP_v4`: dirección 192.168.122.1,
   puerto 5020, `ActiveEstablished = TRUE`. Lecturas con `MB_MODE = 0` y escrituras con `MB_MODE = 1`:
   - sensores: `MB_DATA_ADDR = 10001…` (entradas discretas)
   - actuadores: `00001…` (bobinas)
   - medidas: `30001…` (registros de entrada)
   - consignas: `40001…` (registros de retención)
   (las direcciones Modbus de la planta empiezan en 0; en Siemens se suman a la base: 0 → 10001, 1 → 10002…)
4. Haz las lecturas y escrituras en secuencia (un MB_CLIENT por vez o con un paso de cadena) y usa los datos en
   tu programa (KOP, FUP o SCL). La lógica de ejemplo en ST (`plc/cinta.st`) se pasa casi igual a SCL.
5. Prueba igual que con OpenPLC: la planta muestra las cajas, el nivel o el brazo en el HUD.

Ojo: PLCSIM Advanced y TIA tienen licencia de Siemens; la distro no los trae, solo te deja el camino armado.
