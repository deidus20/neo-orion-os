# Neo Orión Plus · la interfaz en una terminal

Neo Orión Plus es la misma interfaz de Neo Orión dibujada con **letras de colores** dentro de una terminal. Es un solo
ejecutable de ~1 MB (`neo-orion-plus`), sin navegador ni tarjeta de video, pensado para:

- placas Linux de bajo consumo: Raspberry Pi Zero 2 W, Luckfox Pico (RV1103), Milk-V Duo, Orange Pi Zero;
- usar el sistema por SSH, sin pantalla conectada;
- cualquier PC viejo.

> **ESP32:** el ESP32 normal no corre Linux completo (el ESP32-S3 solo en pruebas y con muy poca memoria). En Neo Orión
> el ESP32 va como **sensor o controlador de motores** conectado a una de las placas de arriba, que corre Plus.

## Cómo funciona (motor de escena por celdas)

Cada celda guarda **profundidad, normal, color y luz** (un buffer de escena, como el de los juegos, pero de letras):

1. **Entorno con un rayo por celda:** piso de baldosas, muros de bloques, ventanas, lomas del terreno, rocas y árboles.
   Hay luz principal, sombra bajo los cuerpos, haz de luz volumétrico del proyector y niebla por distancia.
2. **Cuerpos:** Emily, el humanoide y el robot son ~6000 puntos con su normal que se suman con prueba de profundidad.
3. **Pasada final:** donde la profundidad o la normal saltan hay un **borde** (`| / - \` según su dirección). En las
   superficies inclinadas, **trazos que siguen la forma**: el piso en perspectiva queda con rayas horizontales y los
   muros con verticales. En las superficies de frente se usa una **rampa de 70 letras** según la luz.
4. **El color dice qué es:** teal→violeta = Emily, rojo→azul = distancia del LiDAR, verde = suelo, ámbar = seleccionado.

**Conciencia del espacio:** esa grilla de profundidad es también un mapa. En la pestaña TERRENO, una máquina con
esqueleto y cuerpo de maqueta camina por las lomas, escanea con su LiDAR (12 haces × 150 pasos), detecta obstáculos
(lo que sobresale más de 25 cm del suelo), mide la pendiente bajo sus pies y arma un **mapa de celdas de 0,5 m**.
Es la base para que el sistema de una máquina entienda su cuerpo y su entorno.

## Cómo funcionaba antes (figuras sueltas)


1. Cada escena 3D (Emily, el humanoide, la nube LiDAR) se calcula **en el procesador**: el cuerpo de Emily son ~6000
   puntos con su normal, que se proyectan a una grilla de celdas (por ejemplo 160 × 45 = 7200 celdas).
2. Cada celda guarda la distancia del punto más cercano (búfer de profundidad) y **qué objeto** hay ahí (para
   seleccionar con el mouse).
3. La letra sale del brillo (` .:-=+*#%@`) y el **color dice qué es**: teal→violeta = Emily, rojo→azul = distancia del
   LiDAR, verde = suelo, ámbar = lo seleccionado.
4. A la terminal **solo se mandan las celdas que cambiaron**. Si nada se mueve, no se manda nada; las pestañas quietas
   despiertan 2 veces por segundo. Máximo 15 cuadros por segundo (tecla `f` → 8 para ahorrar más).

## Pestañas

| Pestaña | Qué hace | Controles |
|---|---|---|
| EMILY | Emily hecha de letras: holograma, malla o esqueleto | `m` capa · `s` saludar · `c` celebrar · `p` pensar · `g` girar · `h` hablar · ←→ caminar |
| HUMANOIDE | Cuerpo con 16 articulaciones que se eligen y giran | clic en una articulación · ↑↓ eje x · ←→ eje z · `,` `.` eje y · `r` volver |
| LIDAR | Sala simulada de 8 × 6 m con LiDAR de 16 haces, o un RPLIDAR real | arrastrar = girar · `c` color por altura/distancia · clic = medir un punto |
| TERRENO | Robot de maqueta en lomas con rocas y árboles: LiDAR, obstáculos, pendiente y mapa | `a` automático/manual · ↑ caminar · ←→ girar · arrastrar = cámara |
| BRAZO | Brazo de 2 eslabones con cinemática inversa | clic = nuevo objetivo |
| PROYECTOS | Registro de proyectos (versión privada) | ↑↓ |
| IDEAS | Escribes una idea y busca coincidencias en lo guardado | `/` escribir · Enter buscar |
| SISTEMA | Carga, memoria, temperatura, **CPU de Plus**, cuadros y celdas enviadas | — |

En todas: `1`–`8` o clic en la barra para cambiar de pestaña, rueda para acercar, `q` para salir.

**Seguridad:** todo lo físico es simulación. Con `--lidar /dev/ttyUSB0` solo **lee** un RPLIDAR (no mueve nada).

## Uso

```bash
neo-orion-plus                        # Abre la interfaz (detecta si la terminal tiene color real)
neo-orion-plus --256                  # Fuerza 256 colores (terminales antiguas o placas)
neo-orion-plus --fps 8                # Máximo 8 cuadros por segundo (menos consumo)
neo-orion-plus --lidar /dev/ttyUSB0   # Muestra un RPLIDAR real en la pestaña LIDAR
neo-orion-plus --guion demo.txt --captura cuadros.jsonl --tam 160x45   # Graba una demostración sin terminal
```

El guion es texto: `segundo acción datos`, por ejemplo `2.0 tecla s`, `5.0 clic 80 20`,
`6.0 arrastre 80 20 110 22 1.5`, `9.0 texto músculos de gelatina`, `12.0 fin`.

## Compilar para una placa

```bash
cd nucleo
cargo build --release -p orion-plus                                   # Para el mismo equipo
rustup target add aarch64-unknown-linux-gnu                           # Raspberry Pi Zero 2 W / Orange Pi (64 bits)
cargo build --release -p orion-plus --target aarch64-unknown-linux-gnu   # Necesita el enlazador aarch64 (gcc-aarch64-linux-gnu)
```

Pendiente de verificación local: medir el consumo real en una Raspberry Pi Zero 2 W (no hay una en la nube).
