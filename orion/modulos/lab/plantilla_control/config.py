"""config.py — los datos del proyecto en un solo lugar (lo único que se cambia para otro proceso)."""   # qué es

NOMBRE = "{nombre}"                                            # nombre del proyecto (va en gráficos y tópicos)

# --- bloques del lazo: cada uno es K/(τ·s + 1) ---
GA = ({ga_k}, {ga_tau})                                        # actuador: ganancia K y constante τ (s)
GP = ({gp_k}, {gp_tau})                                        # planta: ganancia K y constante τ (s)
H = ({h_k}, {h_tau})                                           # sensor: ganancia K y constante τ (s)

# --- el proceso ---
T_AMBIENTE = {t_amb}                                           # valor de partida (ej. °C del ambiente)
SALTO = {salto}                                                # cuánto se quiere subir sobre el ambiente
REFERENCIA = T_AMBIENTE + SALTO                                # valor que se busca alcanzar
P_MAX = {pmax}                                                 # potencia máxima del actuador (kW)
UNIDAD = "{unidad}"                                            # unidad de la salida (°C, cm, rpm, bar)

# --- simulación ---
DT = 0.01                                                      # paso de cálculo (s), igual que el curso
T_FIN = {t_fin}                                                # duración de la simulación (s)

# --- IoT (MQTT) ---
BROKER = "{broker}"                                            # servidor MQTT (público de prueba o el tuyo)
PUERTO = 1883                                                  # puerto MQTT normal
BASE = "{topico}"                                              # raíz de los tópicos del proyecto
TOPICO_MEDIDA = BASE + "/temperatura"                          # donde la planta publica lo que mide
TOPICO_POTENCIA = BASE + "/potencia"                           # donde el controlador publica la potencia
TOPICO_DOCENTE = BASE + "/docente"                             # eventos: perturbación, referencia, retardo
