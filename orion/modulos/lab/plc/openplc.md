# OpenPLC contra la planta virtual

1. **Instalar** (una vez): `orion-lab instalar openplc`. Baja OpenPLC Runtime v4 de Autonomy Logic y lo compila
   (`install.sh`). El programa se escribe en **OpenPLC Editor v4** (escalera, ST, bloques) y se carga al runtime.
   Si prefieres la versión clásica con página web propia: OpenPLC v3 (`github.com/thiagoralves/OpenPLC_v3`,
   `./install.sh linux`, entra a `http://localhost:8080`).
2. **Encender la planta**: `orion-lab planta cinta` (o pídelo a la IA). Queda como esclavo Modbus TCP en el puerto 5020.
3. **Agregarla al PLC** como *slave device* Modbus TCP: IP `127.0.0.1`, puerto `5020`, unidad 1. Rangos desde 0:
   entradas discretas (sensores), bobinas (actuadores), registros de entrada (medidas) y de retención (consignas),
   con las cantidades del mapa de la planta. OpenPLC v3 los deja en `%IX100.0…`, `%QX100.0…`, `%IW100…`, `%QW100…`.
4. **Cargar el programa** de ejemplo (`plc/cinta.st`, `estanque.st`, `brazo.st`) o el tuyo, y darle **Start**.
5. Mira la planta moverse en el HUD o con `orion-lab estado cinta`.
