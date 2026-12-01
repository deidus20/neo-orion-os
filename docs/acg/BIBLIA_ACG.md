# ACG — La Biblia del mundo matemático selectivo

> Versión Markdown generada desde `Biblia_ACG.pdf` (edición 0.3, 01-12-2026) para que Claude y las personas la lean y busquen. El PDF es el original: ante cualquier diferencia de formato (tablas, diagramas, código), manda el PDF.

ACG.
La Biblia del mundo
matemático selectivo
DOCUMENTO MAESTRO / GUÍA PARA CLAUDE

Arquitectura robótica · percepción · simulación · control híbrido · aprendizaje ·
integración con sistema operativo.

«La realidad se procesa cuando es relevante.»
Se comprime cuando deja de ser necesaria, se predice cuando existe un objetivo
pendiente y se reconstruye cuando vuelve a ser observada.

EDICIÓN 0.3 · 01 DICIEMBRE 2026
Especificación de investigación y desarrollo
No constituye un sistema implementado o validado.

DOCUMENTO MAESTRO / ÍNDICE

El camino de reconstrucción
01 · Qué es ACG y por qué existe

23 · Estructura de repositorio y contratos de datos

02 · El camino completo y las tres señales

24 · Etapas de construcción: del mundo virtual al robot

03 · Componentes y responsabilidades

25 · Primer experimento ejecutable: SWE mínimo

04 · SWE: realidad matemática selectiva

26 · Pruebas, métricas y evidencia

05 · Burbujas, regiones y planificación de recursos

27 · Archivos de memoria para Claude

06 · Memoria temporal y eventos persistentes

28 · Prompts para Claude: copiar y ejecutar por etapas

07 · Percepción monocular y anclaje del mundo

29 · Decisiones, pendientes y referencias

08 · Surface Mesh: mallas adheridas a la realidad

30 · Glosario y criterio final

09 · MUT: origen corporal y coordenadas radiales

31 · Entorno oficial de trabajo: herramientas que ya
conocemos

10 · Lenguaje de acciones e interacción multicontacto

32 · Receta de laboratorio doméstico y transferencia de
control

11 · Navegación y reconstrucción al regresar

33 · Norma obligatoria: enseñar el código y la matemática

12 · Physics, Body y Sense: el gemelo físico

34 · Etapa 1 — Preparar PyCharm y calcular distancias

13 · Control híbrido: PID + redes neuronales + física

35 · Etapa 2 — Activar, comprimir y recordar una zona

14 · Laboratorio de simulación y redes neuronales

36 · Etapa 3 — Eventos temporales sin simular todo

15 · Conocimiento numérico, lenguaje y núcleo Rust

37 · Etapa 4 — MUT y selección radial de una superficie

16 · Mind, Behavior y Expression: personajes vivos

38 · Etapa 5 — De la planta al control P, PI y PID en
MATLAB

17 · Imagination, Storyboard y razonamiento mecánico

39 · Etapa 6 — PID digital explicado en Python

18 · Artist, Canvas y Blueprint

40 · Etapa 7 — Graficar las tres ondas y abrir MuJoCo

19 · Discovery y Collective: aprendizaje transferible

41 · Etapas siguientes y prompt obligatorio de
implementación

20 · Orchestrator: fábrica de perfiles y diseño paramétrico

42 · Evidencia real de los primeros scripts

21 · Integración con el sistema operativo anfitrión

43 · Fichas matemáticas que deben guiar las siguientes
etapas

22 · ACG Studio: un programa para desarrollo y control

Cómo usar esta Biblia. Entregar también la versión Markdown a Claude. El punto de partida es la auditoría
del sistema operativo (F0), no un despliegue físico. SWE es el eje central; los otros módulos son capacidades
conectadas.

## 01 · Qué es ACG y por qué existe

*Arquitectura*

El problema. Una máquina que intente interpretar cada imagen, simular todos los objetos, mantener una
conversación, aprender y controlar todos sus motores a la vez demanda demasiados recursos. Un robot
específico suele requerir además reconstruir gran parte del software al cambiar su cuerpo.
La respuesta. Un espacio matemático común donde convivan percepción, cuerpo, física, conocimiento,
imaginación y control. El motor de mundo selectivo mantiene únicamente el detalle necesario para cumplir
objetivos, y conserva el resto como fórmulas, anclas o eventos diferidos. Una IA puede solicitar acciones,
pero un motor determinista calcula, verifica y ejecuta. El resultado vuelve como medición para corregir el
error.
La meta. Fabricar desde casa una plataforma reutilizable para brazos artistas, robots móviles, cuadrúpedos,
personajes animatrónicos, automatización, lenguaje y dibujo técnico. El objetivo de portafolio es demostrar
capacidades físicas y artísticas verificables, con inspiración en Disney Imagineering, sin depender de sus
herramientas privadas. La aspiración de inteligencia general es experimental; ACG no debe presentarse como
una AGI demostrada.
Reglas rectoras. Matemática antes que interpretación; observación antes que confirmación; simulación antes
de una acción física nueva; control local antes que dependencia de internet; memoria compacta antes que
simulación permanente; conocimiento transferible antes que trayectorias atadas a un cuerpo.
Regla obligatoria de enseñanza. Aplicar el capítulo 33 a toda la implementación, incluyendo código anterior
que se amplíe. Los capítulos 34–41 constituyen el laboratorio paso a paso; 42 y 43 reúnen evidencia y
fórmulas de ampliación.
Para Claude. Este documento es la fuente de requisitos funcionales inicial. No confundir una maqueta del
chat con código implementado, ni afirmar que la máquina sabe algo que solamente estimó. Mantener abiertas
las decisiones que requieran datos del sistema operativo o del hardware.

## 02 · El camino completo y las tres señales

*Arquitectura*

La arquitectura conserva las tres etapas originales del proyecto y agrega un supervisor de recursos
transversal.
EXTERIOR / OBJETIVO / SENSORES
|
[1] TRADUCCIÓN -> estado matemático y referencia
|
[2] SWE -> conocimiento + imaginación + física
|
^
|
|
memoria / eventos / prioridades
v
[3] PLAN + CONTROL HÍBRIDO -> acción o lenguaje
|
RESULTADO MEDIDO -> error -> retroalimentación
+------------------------> [1] y [2]

La primera señal r(t) representa lo que se desea; la segunda p(t), la referencia físicamente planificada; la
tercera y(t), lo que se midió. El error de seguimiento es p(t)-y(t); la diferencia r(t)-p(t) indica si el plan se aparta
del objetivo. Deben usar la misma variable, unidad, marco y reloj. Registrar además mando u(t), saturación,
confianza, energía, estado del supervisor y versión del modelo. No confundir la tercera señal con una
predicción.
Ejemplo: objetivo de colocar la mano a 0,30 m de una referencia; plan realizable que evita obstáculos;
posición medida por encoders y visión. El error genera corrección y una decisión de continuar, replanificar o
detener.
Salida no física. Si la acción es verbal o digital, la salida pasa a un adaptador de lenguaje, dibujo o CAD. La
evaluación semántica debe ser distinta del PID mecánico: verdad, formato, cumplimiento y evidencia no son
automáticamente magnitudes continuas.
Criterio de término. Objetivo confirmado dentro de tolerancia durante un intervalo definido, o fallo explícito
por incertidumbre, imposibilidad, falta de permiso o agotamiento del presupuesto.

## 03 · Componentes y responsabilidades Componente

*Arquitectura*

Responsabilidad y producto

ACG Core

Tipos, unidades, reloj, estado, eventos, contratos; núcleo Rust protegido.

SWE / Adaptive Reality

Mundo selectivo, regiones, memoria, predicción y física por relevancia.

Spatial / Surface Mesh / MUT

Percepción, malla superficial, anclas, direccionamiento corporal y radial.

Scheduler

Presupuestos, prioridades, cadencias, activación y purga.

Physics / Body / Sense

Modelos físicos, gemelo del cuerpo, sensores y estimadores.

Imagination / Storyboard

Generación de poses, alternativas y protocolos geométricos.

Hybrid

PID, MPC, políticas neuronales y supervisor de recuperación.

Mind / Behavior / Expression

Personalidad, conocimiento, diálogo, gestos y estado idle.

Artist / Canvas / Blueprint

Arte vectorial, dibujo físico y planos normativos.

Discovery / Collective

Experiencias, pruebas, abstracción y habilidades transferibles.

Orchestrator

Investigación, ensamblaje de perfiles, simulación, compilación y validación.

Studio / Runtime

Entorno unificado de desarrollo y ejecución reducida en el robot.

Dependencias. SWE es el eje, no una aplicación aislada. Core suministra contratos a todos. Spatial publica
observaciones; SWE estima estados; Scheduler administra trabajo; Imagination consulta SWE; Physics valida
planes; Hybrid ejecuta; Discovery registra evidencia. Mind y Artist proponen, nunca escriben directamente
en actuadores. Studio visualiza el mismo estado que Runtime, no una copia ficticia.
Los nombres son lógicos: no es obligatorio crear una aplicación, servicio o repositorio por componente. Para
el MVP, implementar un monolito modular Python con interfaces claras y separar procesos solamente
cuando exista una razón medida.

## 04 · SWE: realidad matemática selectiva

*Mundo Selectivo*

Requisito central SWE-01. Mantener una representación espacio-temporal local activa centrada en el robot,
con zonas externas recordadas y anclas de eventos selectivos. El mundo observado no es equivalente al
mundo verdadero.
Estado

Datos retenidos

Cómputo

S0 Purgado

Sin geometría detallada; conservar índice mínimo si hace
falta navegar.

Ninguno por objeto.

S1 Anclado

ID, región, conexiones, última observación.

Bajo demanda.

S2 Comprimido

Primitivas, parámetros, límites, malla reducida y error.

Bajo demanda.

S3 Predictivo

Estado inicial, modelo, reloj, incertidumbre, evento
pendiente.

Por evento o cadencia.

S4 Activo

Malla, ocupación, contactos y dinámica pertinentes.

Según frecuencia y necesidad.

Los estados de memoria no son idénticos a los niveles físicos: un objeto activo puede usar física simplificada;
un objeto remoto puede requerir un modelo detallado por un objetivo crítico. El detalle físico L0–L4 va desde
archivo, geometría simple, predicción, colisión dinámica, hasta contacto detallado. Tratar ambos ejes por
separado.
Ciclo. Observar → identificar región → localizar robot → ajustar geometría → asignar prioridad → activar
detalle → ejecutar → medir → comprimir o purgar. Al regresar, comparar las observaciones nuevas con la
memoria y revalidar. Un objeto recordado no se da por presente. Espacio desconocido no se considera libre.
Política de salida. Antes de purgar, preservar objetivos pendientes, anclas de retorno, información de
seguridad, versiones y datos necesarios para explicar decisiones. La purga debe liberar recursos reales, no
solo ocultar un dibujo. Usar límites de RAM, TTL y caché con invalidación.
MAPA GLOBAL COMPRIMIDO / BURBUJA LOCAL Y EVENTO REMOTO

A · memoria

B · activa
O

Evento

Geometría compacta

C · anclada

Física relevante

Índice mínimo

## 05 · Burbujas, regiones y planificación de recursos

*Mundo Selectivo*

La burbuja principal acompaña al robot; otras burbujas se fijan a objetos, regiones o tareas. No tiene que ser
esférica: puede adaptarse al campo visible, alcance del brazo, velocidad, distancia de frenado y riesgo. Un
mapa global mínimo conecta zonas; el mapa local conserva resolución útil.
Prioridad ilustrativa (cada variable normalizada 0–1):
P_i = w_d D_i + w_o O_i + w_r R_i + w_t T_i
+ w_u U_i + w_s S_i
sum(w) = 1

D: proximidad/relevancia espacial; O: objetivo; R: riesgo; T: urgencia; U: incertidumbre relevante; S: interés
de personalidad. Pesos iniciales de ejemplo: 0.15, 0.25, 0.30, 0.10, 0.10, 0.10. No son ganancias PID ni
parámetros validados. La seguridad es una restricción obligatoria, no un término que pueda perder por
promedio. Incertidumbre alta puede exigir observar o parar, no necesariamente simular más.
Scheduler. Reservar recursos para lazos críticos; ordenar trabajo no crítico por prioridad, fecha límite y coste
estimado. Aplicar histéresis de entrada/salida y tiempo mínimo de residencia para evitar alternar niveles en
cada fotograma. Si falta presupuesto, reducir malla, frecuencia, horizonte o imaginación; nunca degradar
silenciosamente protecciones. Registrar motivo de activación, suspensión y descarte.
Trabajo

Cadencia orientativa, no garantía

Control de actuadores / equilibrio

100–1000 Hz / según planta y hardware.

Percepción y seguimiento

5–30 Hz, si cumple latencia y seguridad.

Planificación y conducta

Bajo demanda o 1–20 Hz.

Predicción térmica y eventos

Al consultar, por plazo o sensor.

Entrenamiento y FEM

Preferentemente fuera del robot.

## 06 · Memoria temporal y eventos persistentes

*Mundo Selectivo*

Un acontecimiento puede representarse sin simularlo fotograma a fotograma. Conservar modelo F, estado
inicial x0, reloj t0, próxima revisión, límites de validez, incertidumbre y condición de comprobación. Evaluar
x_hat(t)=F(x0,t-t0) cuando se necesite. No existe procesamiento literalmente gratuito: almacenar y evaluar
tiene coste, aunque sea menor que simular de forma continua.
Ejemplos. Llegada de una persona: t_estimado=d/v si se aproxima directamente a velocidad constante. Si
cambia de rumbo o se pierde la observación, invalidar o aumentar incertidumbre. Enfriamiento:
T(t)=Ta+(T0-Ta) exp(-k t), válido bajo hipótesis de temperatura ambiente y coeficiente constantes. Máquina
encendida: estimar fin de ciclo con telemetría y plazo, no asumir finalización. Vehículo: modelo de trayectoria
y actualización de velocidad; no confiar en una predicción remota como protección anticollision.
{
"schema_version": 1, "anchor_id": "EVT-001",
"region_id": "A", "object_id": "MACHINE-03",
"model": "expected_completion", "t0_s": 0.0,
"due_s": 120.0, "ttl_s": 180.0,
"mode": "on_demand", "status": "predicted",
"verification_required": true
}

Usar reloj monotónico para intervalos y UTC para auditoría persistente. No mezclar relojes al reiniciar:
guardar fecha de pared y reconstruir plazos con política explícita. Implementar cola de prioridad por próxima
evaluación, cancelación, reintentos acotados y estados scheduled/due/verified/expired/failed. Un
temporizador nunca confirma que un proceso físico terminó; se requiere observación directa o telemetría
autorizada.

## 07 · Percepción monocular y anclaje del mundo

*Mundo Selectivo*

La primera versión de percepción externa debe aspirar a funcionar con una webcam RGB o teléfono, sin
LiDAR obligatorio. Mantener encoders, IMU y sensores internos si el cuerpo los requiere. Una cámara única
no garantiza profundidad absoluta ni geometría oculta: necesita calibración, referencias métricas,
movimiento conocido o modelos de profundidad con incertidumbre.
Pipeline: capturar → corregir distorsión → estimar profundidad → segmentar instancias → retroproyectar →
estimar pose de cámara → fusionar observaciones → ajustar superficies → publicar estado. YOLO es
candidato para detección/segmentación; Depth Anything V2, para profundidad; OpenCV, para calibración;
Open3D, para geometría. Ninguna detección por caja rectangular debe tratarse como malla exacta.
X = (u - cx) Z / fx
Y = (v - cy) Z / fy
p_C = [X, Y, Z, 1]^T
p_W = T_WB T_BC p_C

u,v son píxeles; fx,fy,cx,cy son intrínsecos; Z es profundidad sobre eje óptico. T_WB transforma cuerpo a
mundo y T_BC cámara a cuerpo. Definir un contrato de marcos (W mundo, B cuerpo, C cámara, E
herramienta), convenciones de ejes, quaterniones y timestamps. La distancia euclidiana a cámara no es
necesariamente Z.
Escala y observabilidad. Validar usando tablero de calibración, dimensiones medidas o marcadores; fusionar
vistas si existe paralaje y escala conocida. Superficies transparentes, brillantes, oscuras, ocluidas o fuera de
vista deben quedar inciertas. No inventar masa o material desde una imagen: usar estimaciones etiquetadas y
comprobación de fuerza/corriente si procede.

## 08 · Surface Mesh: mallas adheridas a la realidad

*Mundo Selectivo*

Requisito visual del usuario. No dibujar una cuadrícula fija sobre la pantalla. Superponer líneas transparentes
sobre cada superficie tridimensional reconstruida: alineadas con piso, muros y mesa; curvadas sobre taza,
esfera o forma irregular; seguir a un objeto móvil. Solo las líneas cambian de color por distancia, el interior
permanece sin relleno. La geometría está anclada al mundo o a un objeto, no al píxel.
Cada parche se define como S(u,v)=[x(u,v),y(u,v),z(u,v)], con dominio acotado. Plano: S=o+u a+v b. Cilindro
local: S=(R cos u,R sin u,v), transformado al marco del objeto. Esfera: S=(R sin v cos u,R sin v sin u,R cos v).
Para formas libres usar malla triangular, superficies spline o parches ajustados; no obligar a que todo sea un
cuadrado perfecto. Subdividir cerca de objetivos, bordes, contactos o cuando el error lo exija.
La normal es n=normalize(S_u × S_v). Curvaturas principales k1,k2 (1/m) derivan de la geometría diferencial
local; en una curva plana k=|f''|/(1+f'^2)^(3/2). Normales orientadas coherentemente. La deformación visual
de la malla informa forma, no tensión mecánica: la tensión requiere material, cargas y modelo estructural.
Color. D(p)=||p_W-c_W||; C(p)=colormap(D). Interpolar color a lo largo de cada arista si la distancia cambia.
Ejemplo: rojo 0–0.25 m, naranja 0.25–0.5, amarillo 0.5–1, verde 1–2, turquesa 2–3, azul 3–5, violeta >=5.
Intervalos configurables; conservar distancia numérica e incertidumbre. Línea discontinua para zonas no
confirmadas, no falso detalle.
Prueba. Rotar cámara en escena simulada: mallas permanecen en superficies; mover taza: su malla la
acompaña; acercarse: cambia el color, no la identidad.
MALLAS DE SUPERFICIE / LAS ARISTAS CODIFICAN DISTANCIA

Cerca

Lejos
Plano anclado

Parche curvo + punto radial

## 09 · MUT: origen corporal y coordenadas radiales

*Mundo Selectivo*

MUT (nombre provisional: Matriz Universal de Transformaciones) expresa regiones de referencia alrededor
del cuerpo y coordenadas continuas internas. No sustituye la localización global: el robot necesita estimar
T_WB para saber dónde está en el mundo. Mantener origen en base del cuerpo, marcos independientes para
cabeza, brazos, manos y herramienta. En la convención ROS habitual x hacia delante, y hacia la izquierda, z
hacia arriba. Para sectores A–L en sentido horario, usar θ positivo hacia la derecha y el signo negativo de y.
A=0° frontal; B=30° frontal derecha; C=60°;
D=90° derecha; E=120°; F=150°; G=180° atrás;
H=210°; I=240°; J=270° izquierda; K=300°; L=330°.
x = r cos(phi) cos(theta)
y = -r cos(phi) sin(theta)
z = r sin(phi)

Los sectores son etiquetas, no posiciones articulares ni limitaciones de alcance. r es distancia radial, phi
elevación, theta azimut. Convertir grados a radianes antes de evaluar. Un brazo puede recibir una región
corporal como pose inicial y luego un objetivo en marco mundial, siempre comprobando alcance y colisiones.
Círculo local. En cada parche transparente hay un centro (uc,vc), radio normalizado rho, ángulo alfa y una
subregión seleccionable. u=uc+rho Ru cos alfa; v=vc+rho Rv sin alfa; P=S(u,v). R_u y R_v ajustan las escalas
locales. Validar pertenencia al dominio; el radio paramétrico no necesariamente equivale a distancia
geodésica. Para precisión métrica, usar la métrica local G=J_S^T J_S o parametrización apropiada. Incluir
altura/offset normal y orientación de herramienta en objetivos de contacto.
Ejemplo: brazo derecho → región B → objeto 17 → parche 6 → rho=0.7, alfa=60° → normal y curvatura →
aproximar/agarrar. Las coordenadas del parche se transforman a mundo y base; el controlador resuelve
articulaciones, no adivina grados de servo.
MUT / DIRECCIÓN CORPORAL
Y OBJETIVO SOBRE PARCHE
A
L

B

K

C

Transformar
J

D

F17.B06
rho / ángulo
normal / curva

I

E
H

F
G

## 10 · Lenguaje de acciones e interacción multicontacto

*Mundo Selectivo*

La IA online, local o incluso un programa sin IA pueden usar el mismo protocolo estructurado. Una orden
contiene objetivo, referencias versionadas y restricciones; no es una autorización directa para activar un
motor. A00 detener, A01 observar, A02 aproximar, A03 agarrar, A04 soltar, A05 levantar, A06 desplazar,
A07 girar, A08 inspeccionar, A09 simular: identificadores iniciales extensibles.
{
"schema_version":1, "request_id":"req-017",
"action":"A03", "effector":"ARM_R",
"body_region":"B", "object_id":"017",
"surface_id":"F17", "patch_id":"B06",
"rho":0.7, "angle_deg":60, "frame":"object:017",
"map_revision":12, "simulate_first":true,
"mode":"simulation_only"
}

Resolver identificadores en el snapshot vigente, rechazar si versión obsoleta, objeto incierto o marco
ausente; obtener posición, normal, curvatura, covarianza y precondiciones. Los límites de fuerza, velocidad,
temperatura, rango y zona de trabajo provienen de la configuración validada, no de la IA. Para contacto
múltiple, usar conjunto de objetivos P1...Pn y asignación coordinada de actuadores, sincronización,
estabilidad, equilibrio de fuerzas y límites de fricción. No asignar simultáneamente varios PID independientes
que compitan sobre la misma articulación.
Herramientas propuestas. read_world, inspect_surface, resolve_target, plan_action, simulate_action,
request_execution, cancel_action, get_feedback. Las llamadas de IA y MCP se ejecutan con permisos
mínimos, validación de esquemas y auditoría. La comunicación puede ser asíncrona, nunca en el lazo crítico.
Repetición de request_id no repite una acción física. La red no es necesaria para mantener estabilidad o
detener.

## 11 · Navegación y reconstrucción al regresar

*Mundo Selectivo*

Separar mapa global de conectividad (habitaciones, puertas y rutas) y mapa local de ocupación/colisión. Las
superficies matemáticas proporcionan detalle para interacción, pero una malla visible no garantiza volumen
libre por detrás. Mantener ocupación libre/ocupada/desconocida y márgenes según tamaño del robot,
incertidumbre y distancia de frenado.
La trayectoria p(t) conecta origen y objetivo, con restricciones de colisión y cinemática. Coste ilustrativo
J=w_d D+w_e E+w_t T+w_r R, con variables normalizadas para combinar metros, julios, segundos y riesgo. El
riesgo inadmisible es una restricción dura. A* sobre grafo o grilla para el MVP; planificador local y
replanificación ante obstáculos. La elección del método depende de cuerpo, entorno y frecuencia.
Al entrar en una zona nueva: estimar pose → cargar topología → observar → actualizar ocupación → activar
parches pertinentes. Al salir: comprimir primitivas, guardar último timestamp y descartar alta resolución
según presupuesto. Al regresar: relocalizar, verificar geometrías recordadas, corregir objetos movidos y
restablecer eventos pertinentes. En caso de pérdida de localización, parar o aplicar procedimiento validado
de recuperación.
Formato de región. Guardar ID, marco, caja delimitadora, conexiones, versión, última observación, modelo
geométrico, error de aproximación, referencias de objetos, estado de memoria y anclas pendientes. Un plano
ax+by+cz+d=0 requiere límites finitos; esfera y cilindro requieren radio, pose y dominio. Las formas
complejas pueden permanecer como mallas comprimidas o geometría aproximada.
Prueba de aceptación. Tres salas, un obstáculo desplazado mientras el robot está ausente y un evento
remoto. Debe regresar, detectar el cambio, no atravesar zona desconocida y conservar el evento pese a
purgar detalle.

## 12 · Physics, Body y Sense: el gemelo físico

*Motores Y Capacidades*

El robot debe conocer su cuerpo y estimar su estado, no solo la orden que envió a sus motores. Cada perfil
incluye URDF/MJCF o formato equivalente, árbol de articulaciones, transformaciones, masas, inercias,
geometrías de colisión, materiales, límites, centros de masa, actuadores, sensores, energía, refrigeración y
revestimiento. El disfraz modifica masa, fricción, movilidad y transferencia térmica: modelarlo por separado,
no solo como apariencia.
Dinámica de un robot articulado: M(q) q_ddot + C(q,q_dot) q_dot + g(q) = tau + J(q)^T F_ext. Cinemática
directa p=f(q); velocidad p_dot=J(q) q_dot. La matriz jacobiana permite convertir velocidades entre espacio
articular y herramienta; la cinemática inversa debe manejar singularidades, redundancia, límites y colisiones.
Trayectorias de posición, velocidad, aceleración y jerk (tercera derivada) ayudan a obtener movimientos
suaves. Rotaciones requieren representación consistente, no restar ángulos arbitrariamente.
Familia

Modelo inicial / medición

Gravedad, carga, equilibrio

F=mg; centro de masa; base de apoyo; IMU.

Torque, potencia, energía

tau=r × F; P=tau*omega; energía integral de potencia.

Fricción y contacto

F_t <= mu F_n (aproximación); fuerza, deslizamiento.

Térmica, humedad y ambiente

Termistores, IR externo, modelos de disipación y condensación.

Estructura

Elasticidad, tensión, fatiga, FEM y radios de unión.

Terreno y fluidos

Pendiente, adherencia, arrastre, flotabilidad si procede.

Sensores y desgaste

Ruido, latencia, sesgo, pérdida de señal, corriente y holgura.

Una carga externa puede estimarse por discrepancia entre torque esperado y observado. Corriente es una
señal indirecta; requiere calibración. El calor del chip no mide la temperatura de una taza. Humedad puede
afectar adherencia, electrónica y materiales absorbentes, no necesariamente aumentar el peso de toda la
máquina. Registrar cada propiedad como medida, especificada, estimada o desconocida, con fuente y
tolerancia.

## 13 · Control híbrido: PID + redes neuronales + física

*Motores Y Capacidades*

La regla es compartir el mismo estado matemático y asignar autoridad explícita. La red propone movimiento,
anticipación o corrección residual; PID/MPC estabilizan cuando su diseño es apropiado; la física valida y el
supervisor aplica restricciones. No basta cambiar a PID al caer: diseñar un controlador de recuperación para
cada planta y verificar el dominio recuperable.
e_k = r_k - y_k
I_k = I_(k-1) + e_k dt
D_k = filtro((e_k-e_(k-1))/dt)
u_pid = Kp e_k + Ki I_k + Kd D_k
u_cmd = supervisor(u_base + alpha delta_u_NN)
0 <= alpha <= 1

La salida u_cmd debe tener una unidad coherente (por ejemplo torque) y respetar límites. En control en
cascada, el lazo externo produce referencias para el interno; en espacio cartesiano usar Jacobiano o
cinemática inversa antes del servo. Para evitar windup, condicionar la integral o usar back-calculation sobre
la salida realmente aplicada; filtrar derivada, preferentemente sobre medición cuando proceda. Identificar
planta mediante ensayos controlados; estudiar estabilidad, saturación y retardo. Ziegler-Nichols y pidtune
son referencias de la Biblia PID, no una receta universal para cada robot.
Modo

Regla

M0 clásico

Control validado sin componente neuronal.

M1 neuronal

Política autorizada con límites y monitor.

M2 cooperativo

Base + residual neuronal acotado.

M3 recuperación

Disminuir autoridad neuronal y usar recuperación validada.

M4 protección

Llevar a estado seguro específico del robot.

Transiciones con histéresis, límites de variación, transferencia sin salto y seguimiento del integrador. Usar
confianza, error, margen de estabilidad, latencia y estado de sensores. No garantizar estabilidad por la simple
suma de controladores. La parada segura puede necesitar mantener equilibrio o descender, no cortar toda
energía instantáneamente.

## 14 · Laboratorio de simulación y redes neuronales

*Motores Y Capacidades*

El simulador es una herramienta de desarrollo y una fuente de predicciones, no una prueba suficiente de
seguridad. Separar simulación completa de escritorio (entrenamiento, ensayos múltiples, análisis estructural)
de modelo simplificado en Runtime (predicción de corto horizonte y comprobaciones locales).
Herramienta candidata

Rol

MuJoCo (Python/C)

Dinámica, contactos, actuadores, Jacobianos y escenas de prueba.

CoppeliaSim

Importación de robots y prototipos existentes.

PyTorch / Stable-Baselines3

Aprendizaje PPO/SAC y modelos compactos.

Isaac Lab / Newton / Kamino

Explorar entrenamiento masivo y mecanismos complejos.

NumPy, SciPy, SymPy

Álgebra numérica, optimización y ecuaciones.

FEM y modelos térmicos

Esfuerzos, deformación, fatiga y calor cuando sean pertinentes.

Blender / URDF / MJCF /
OpenUSD

Geometría, animación y descripción de cuerpos.

Implementar un adaptador de simulación común: load_scene, reset, step, read_state, apply_control,
clone_snapshot y close. Verificar equivalencia de unidades, integrador y límites. MuJoCo documenta
suspensión de cuerpos inmóviles en versiones compatibles; no equivale a la descarga de zonas SWE. La
optimización de escenas requiere medir qué sucede al cargar/descargar modelos, no asumir ahorro
automático. No simula toda la humedad, corrosión, materiales o fluidos por defecto.
Entrenamiento. Definir observaciones, acciones acotadas, recompensa, terminación y semillas. Ej.:
recompensa por error bajo, energía moderada y movimiento suave; penalizar colisión y sobrecarga, con
restricciones duras externas. PPO/SAC son candidatos, no obligación. Aleatorizar masa, fricción, terreno,
batería, latencia y ruido; probar condiciones fuera de entrenamiento. Guardar modelo, normalización,
dataset, hiperparámetros y resultados. Exportar políticas compactas (ONNX u otro formato compatible) solo
tras pruebas de paridad.

## 15 · Conocimiento numérico, lenguaje y núcleo Rust

*Motores Y Capacidades*

El concepto original de ondas negativas, neutras y positivas se conserva como representación
multidimensional. Un valor negativo puede significar retroceso, reducción o valencia negativa según la
dimensión; no implica maldad universal. Separar magnitudes SI, rasgos normalizados, identificadores
discretos, probabilidades y confianza. No reducir cada palabra a un único número. Para significado, usar
vectores, grafos, reglas y opcionalmente HDC/VSA; similitud no demuestra verdad.
Bibliotecas propuestas: física, ingeniería, mecánica, robótica, matemáticas, lenguaje, medicina, arte,
normativas y seguridad. Cada entrada contiene ID, tipo (hecho/regla/fórmula/protocolo), unidad,
parámetros, dominio de validez, procedencia, versión, licencia y estado de revisión. El orquestador puede
buscar información autorizada y sugerir cambios; el núcleo no se autoescribe. Medicina y normas requieren
fuentes verificadas y revisión especializada para aplicaciones reales.
Capa

Escritura permitida

Core compilado y política de
seguridad

Solo proceso autorizado de actualización.

Bibliotecas publicadas

Solo paquetes verificados y versionados.

Parámetros de operación

Configuración limitada y validada.

Experiencias y caché

Runtime, con cuotas y auditoría.

Rust no vuelve inmutables los archivos por sí mismo. Utilizar permisos, separación de procesos y memoria
cuando exista, validación de entrada, firma/hash, rollback y política de actualización. Diseñar núcleo portátil;
no_std es opción para perfiles embebidos, no garantía de ejecutar en cualquier chip. Usar adaptadores por
plataforma, punto fijo si se justifica y pruebas cruzadas. Para voz y texto permitir IA online/local
intercambiable; comandos físicos siempre pasan por la misma capa de validación.

## 16 · Mind, Behavior y Expression: personajes vivos

*Motores Y Capacidades*

La personalidad es un perfil exportable, no un cambio en las leyes físicas. Rasgos configurables: curiosidad,
sociabilidad, energía, seriedad, expresividad, independencia, iniciativa, cautela, rango de investigación e
imaginación. Rangos -1 a +1 donde exista oposición definida, 0–1 donde sea intensidad. Guardar también
reglas narrativas, voz, vocabulario, habilidades, temas, estilo de movimiento y preferencias. Los valores por
defecto se fijarán con pruebas; no representan emociones reales.
Comportamiento idle. Cuando no hay orden, seleccionar actividades permitidas: mirar alrededor, cambiar
postura, saludar cuando se aproxima alguien, gesticular, explorar con permiso, descansar o buscar recarga.
Usar máquina de estados, árbol de comportamiento o política ligera, con prioridades y tiempos de
enfriamiento. Evitar bucles repetitivos, movimientos inesperados peligrosos o consumir batería
innecesariamente. La personalidad puede variar la frecuencia y amplitud, pero no eliminar restricciones.
Biblioteca expresiva. Crear poses y expresiones vectoriales abstractas: apertura ocular, inclinación de
ceja/cabeza, curvatura de boca, postura, dirección de mirada, transición, duración, ritmo, anticipación,
seguimiento de movimiento y sonidos. Adaptar a cada morfología: un robot sin boca puede expresar sorpresa
mediante cabeza, ojos o sonido. Usar splines, poses clave, curvas de interpolación o perfiles de jerk limitado.
El artista define intención y el motor físico filtra lo ejecutable.
Ejemplo: misma habilidad saludar; perfil alegre propone amplitud y ritmo altos; reservado, gesto breve.
Habilidad H, personalidad P, cuerpo B y entorno E producen plan A=Phi(H,P,B,E). La seguridad y la
coherencia física son independientes del perfil. H.E.R.B.I.E. es una aplicación prevista con Ballbot y brazos; su
estabilidad y hardware aún no están validados. Olaf, BDX y H.E.R.B.I.E. de Disney son referentes de
expresividad, no prueba de que posean exactamente nuestras capacidades.

## 17 · Imagination, Storyboard y razonamiento mecánico

*Motores Y Capacidades*

Imaginar no consiste en producir una imagen bonita. Debe generar hipótesis estructuradas: poses, contactos,
secuencias, objetos y estados futuros. La misma geometría genera un storyboard 2D/3D inspeccionable y un
candidato matemático. Un dibujo es una representación, no una orden de motor validada.
Flujo para situación no registrada: detectar novedad → buscar habilidades comparables → generar N
candidatos (con presupuesto) → representar estados y contactos → comprobar cinemática → simular
dinámica → evaluar coste, seguridad e incertidumbre → seleccionar, reimaginar o abstenerse → ensayo físico
autorizado → verificar resultado. El motor puede generar SVG o trazos en un programa tipo Paint mediante
MCP, pero preferir coordenadas y poses como fuente de verdad. Una imagen de IA externa se utiliza como
referencia, nunca como medición.
Q = {q0, q1, ..., qn}
H = {objetivo, precondiciones, pasos, contactos,
restricciones, verificacion, recuperación}

El ejemplo de sentarse requiere soporte, altura, centro de masa, contacto, articulaciones y trayectoria de
descenso. La imaginación ligera en Runtime utiliza geometría simplificada y horizonte corto. La imaginación
avanzada en Studio utiliza simulación completa, varias alternativas y entrenamiento. Objetos imaginarios o
no observados se guardan como hipótesis, no se insertan en el mapa real como hechos.
Rango de imaginación. Configurar diversidad de candidatos, horizonte, detalle, número de intentos, tiempo y
coste computacional. En tareas creativas puede ampliarse; en control crítico se acota. Una simulación con
fallo, incertidumbre alta o parámetros ausentes debe impedir ejecución física nueva. Registrar también
resultados negativos para no repetir errores.

## 18 · Artist, Canvas y Blueprint

*Motores Y Capacidades*

El sistema artístico crea dibujos a base de geometría, no solo imágenes rasterizadas. Su lienzo matemático
admite líneas, curvas Bézier, splines, polígonos, círculos, transformaciones, proporciones, anatomía,
perspectiva, texturas, tramas, sombreado y presión. Una IA puede proponer operaciones vía API/MCP; el
motor conserva vectores editables y una secuencia de trazos.
Prueba de imaginación artística. Reinterpretar el Hombre de Vitruvio de Leonardo da Vinci para un
personaje, utilizando composición, proporciones y detalle ajustables. Otra prueba: retrato caricaturizado en
vivo, con exageraciones voluntarias de nariz, ojos o expresión. Libertad estética amplia, parámetros
maleables y consentimiento de la persona retratada; el diseño no depende de una moral estética rígida.
Mantener protecciones físicas y las reglas aplicables al proveedor de IA.
Proceso: instrucción → bocetos geométricos → selección → vectores → orden de trazos → conversión a
trayectoria → simulación del brazo → dibujo → comprobación por cámara o medición. Controlar
herramienta, presión, levantamiento, velocidad, orientación y tolerancia. Parámetros: detalle, realismo,
exageración, libertad creativa, simetría, densidad de trazos y sombreado.
Blueprint / CAD. Reutilizar el motor geométrico para planos: dimensiones exactas, unidades, capas,
simbología, restricciones, cálculo y validación normativa. CAD ya separa conversación de motor
determinista según su Biblia; conservar ese principio. Adaptador futuro para DXF/SVG/PDF y DWG si el
conversor está disponible. Las reglas RIC, DS 66 y RIDAA deben estar versionadas con fuente y verificador;
no duplicar ni modificar el motor existente sin revisar su repositorio. Un plano con apariencia correcta no
garantiza cumplimiento ni reemplaza revisión profesional.

## 19 · Discovery y Collective: aprendizaje transferible

*Motores Y Capacidades*

El objetivo es conservar experiencias nuevas y transformarlas en protocolos neutros utilizables por
generaciones de robots diferentes. Diferenciar hipótesis imaginada, simulación superada, ensayo físico y
habilidad validada. Un éxito aislado no demuestra robustez. El aprendizaje no puede sobrescribir
directamente leyes, límites o controladores protegidos.
knowledge/
core/
physics/
expressions/
interactions/
learned/
imagined/
simulated/
tested/
validated/
neutral/
rejected/

# solo lectura
# modelos y unidades
# plantillas de gestos
# habilidades publicadas
# candidatos sin validar
# resultados virtuales
# evidencia experimental
# aprobados para perfil y dominio
# abstraídos para reutilización
# fallos y motivos

Cada experiencia conserva ID, objeto y geometría, precondiciones, perfil corporal, sensores, comandos,
trayectoria, versión del simulador, semilla, mediciones, fallos, aprobación y límites de validez. Para
universalizar, extraer objetivo, relaciones de contacto, funciones, restricciones y verificación; retirar grados
de servo específicos. Un robot receptor vuelve a resolver cinemática, simular y validar. No copiar
directamente una política entrenada para otro cuerpo sin verificar compatibilidad.
Ejemplo: abrir una puerta se abstrae como localizar manilla, identificar mecanismo, verificar autorización,
contacto, aplicar fuerza admisible, mover, comprobar. Un brazo y un humanoide pueden implementar
trayectorias distintas. Registrar la procedencia de cada habilidad y evitar que datos contaminados o
experiencias no confiables pasen automáticamente a la biblioteca general. Actualización por paquetes con
aprobación, firma, versión y rollback.

## 20 · Orchestrator: fábrica de perfiles y diseño paramétrico

*Motores Y Capacidades*

El orquestador es agnóstico del proveedor de IA: puede usar Claude, otro modelo local/online o
herramientas especializadas. Se comunica con APIs y MCP con permisos acotados. No necesita estar en el
lazo de control. Sus tareas: investigar documentación, importar modelo o construir estimación CAD,
identificar articulaciones, seleccionar motores y sensores, definir masas, inercias, materiales y revestimiento;
generar personalidad y habilidades; simular; entrenar; comprobar; compilar paquete.
Para un robot comercial, preferir SDK, modelos autorizados y límites del fabricante. No asumir acceso a
control interno. Para fabricación propia, guardar catálogo de actuadores con voltaje, corriente, torque
continuo/pico, velocidad, reducción, encoder, temperatura, límites, protocolo y fuente. Un motor sin datos
no se considera apto. Medir fricción, holgura, respuesta y térmica en banco antes de certificar un perfil.
Incluir geometría de estructura y análisis de esfuerzo; no inferir resistencia a partir de una fotografía.
Paquete de robot. Manifest con versión de esquema, compatibilidad de Runtime, hash de archivos, modelo
del cuerpo, adaptadores, calibración, perfiles de personalidad, habilidades, políticas neuronales, parámetros
PID, límites, licencias y evidencias. Exportar inicialmente JSON/YAML y archivos de simulador; binario solo
cuando se conozca plataforma. Perfiles: nano (control específico), micro (sensores), edge (percepción/robot),
desktop (Studio), servidor (entrenamiento). No prometer que todos corren todas las funciones.
Salida de investigación. Clasificar información como comprobada, estimada o pendiente; no ejecutar código
descargado sin revisar; conservar fuentes y decisiones. El orquestador propone, el verificador comprueba y
una autorización humana habilita despliegues físicos nuevos.

## 21 · Integración con el sistema operativo anfitrión

*Implementación Y Reconstrucción*

No se conoce todavía el repositorio, lenguaje, kernel, scheduler ni permisos del sistema operativo del
usuario. Claude debe inspeccionarlos antes de elegir cómo integrar. No reemplazar el SO ni convertir SWE
en kernel por defecto. Proponer servicio/módulo de espacio de usuario primero, con adaptador explícito para
reloj, almacenamiento, IPC, sensores, aceleración, energía y permisos. Si el SO no admite Python o GPU,
mantener simulación en computador y Runtime nativo en destino.
SO ANFITRIÓN
adaptadores OS: reloj / IPC / archivos / energía / drivers
ACG Runtime: Core + SWE + Scheduler + Hybrid
servicio de percepción / inferencia (según recursos)
interfaz Studio / Orchestrator (local o equipo externo)
HAL -> microcontrolador / sensores / actuadores

Contrato de integración: get_capabilities(), read_sensor_batch(), monotonic_time(), publish_event(),
persist_snapshot(), apply_validated_command(), emergency_stop(), health(). Definir unidades SI, tipo de dato,
frecuencia, timeout, permisos, dueño de cada recurso y comportamiento al fallar. Para motores, preferir lazo
local con deadlines; nunca depender de una respuesta de red. Si se usa IPC, snapshots
inmutables/versionados y colas acotadas; evitar bloqueos del hilo crítico. La IA no tiene acceso directo a
drivers.
Inicio seguro. Autoprueba, identificar perfil y versiones, verificar límites y sensores, entrar en modo
simulación o desarmado, pedir autorización para modo físico. Ante desconexión, comando vencido o
watchdog, activar estado seguro validado. Registrar diagnósticos sin secretos ni video innecesario. Los
componentes pueden distribuirse en varios procesadores mediante adaptadores, sin cambiar contratos de
alto nivel.

## 22 · ACG Studio: un programa para desarrollo y control

*Implementación Y Reconstrucción*

Un único entorno instalable para desarrollar, visualizar, ajustar y probar, inspirado en MATLAB/Simulink y
herramientas de simulación de personajes. Internamente puede usar procesos y lenguajes diferentes. Separar
Studio (desarrollo) de Runtime (operación reducida) y mostrar de forma evidente cuándo se usa simulador o
robot real.
Pantalla

Contenido mínimo

Mundo

Malla transparente, líneas de profundidad, anclas, burbujas, mapa y estado de
memoria.

MUT

Origen, sectores, coordenadas radiales, alcance y contacto múltiple.

Física / Body

Articulaciones, masas, motores, disfraz, colisiones, fuerzas, terreno y térmica.

Control

Tres ondas con unidades; ganancias, saturación, supervisor y logs.

Neural

Entrenamiento, política, confianza, recompensa y métricas.

Canvas / Storyboard

Trazos, poses, expresiones y simulación de nuevas acciones.

Mind / Discovery

Perfiles, idle, candidatos, evidencias y exportación neutra.

Recursos

CPU, RAM, cadencias, cola de eventos, coste y energía medida.

Código

Editor, bloques conectables, validación, diff, compilación y tests.

La edición desde el panel permite cambiar configuración y código de desarrollo, no parchear en vivo el núcleo
protegido sin proceso de actualización. El grafo de bloques debe producir una representación versionada;
validar tipos, unidades y ciclos. Telemetría de solo lectura por defecto. Tauri/Three.js/OpenGL son
candidatos; elegir tras inspeccionar el SO. No exigir render en Runtime: la representación matemática
funciona sin pantalla.

## 23 · Estructura de repositorio y contratos de datos

*Implementación Y Reconstrucción*

Estructura propuesta, adaptar a repositorio real sin duplicar componentes existentes.
acg/
CLAUDE.md CONTINUAR.md BITACORA.md LEEME.md
docs/architecture/ docs/adr/ docs/evidence/
schemas/
# contratos JSON y versiones
core/
# Rust, tipos y seguridad
world/
# SWE, Spatial, MUT, memoria, eventos
physics/ control/ perception/ simulation/
mind/ imagination/ artist/ discovery/
knowledge/
# fuentes, reglas, paquetes
orchestrator/
# proveedores IA y herramientas
studio/ runtime/
# desarrollo / robot
adapters/os/ adapters/hardware/ adapters/simulator/
profiles/ examples/ tests/ benchmarks/

Entidades mínimas: RobotState (pose, joints, velocities, health, timestamp), Region, SurfacePatch,
ObjectState, TemporalAnchor, ActionRequest, ActionPlan, ControlSample, Skill, RobotProfile. Cada mensaje
requiere schema_version, id, frame, timestamp, unidades, revisión y procedencia si corresponde. Los objetos
dinámicos llevan última observación y covarianza; los planes referencian snapshot y caducidad. Guardar
estado persistente separado de caché, nunca usar secretos en mensajes o repositorio.
Regla de interoperabilidad. Cualquier implementación puede sustituirse si respeta los contratos y pasa
pruebas. Versionar migraciones; IDs de objeto son persistentes solo dentro de la política de asociación y no
se deben reciclar silenciosamente. Los paquetes de habilidades referencian versiones de biblioteca y cuerpo.
Cualquier salida de IA se valida como entrada no confiable.

## 24 · Etapas de construcción: del mundo virtual al robot Fase

*Implementación Y Reconstrucción*

Qué construir / evidencia de aceptación

F0 · Auditoría

Leer SO y repo, inventario de recursos y ADR de integración. No cambiar aún.

F1 · Contratos

Tipos, marcos, reloj simulado, snapshots, tests de unidades.

F2 · SWE puro

Tres zonas, compresión/purga, evento remoto, navegación simplificada.

F3 · Spatial/MUT

Planos, cilindro, malla de líneas, sector y selector radial.

F4 · MuJoCo

Brazo virtual, taza y trayectoria validada con colisiones.

F5 · Control

P, PI, PID, saturación, perturbaciones y tres señales.

F6 · Neural

Política entrenada, residual acotado y recuperación comparada.

F7 · Cámara

Calibrar webcam, profundidad y anclas; medir error métrico.

F8 · Imaginación

Storyboard de habilidad nueva, simulación y evidencia.

F9 · Personalidad

Dos perfiles, misma habilidad y idle seguro.

F10 · Artist

Dibujo vectorial, trayectoria de lápiz, verificación.

F11 · Runtime / SO

Adaptadores, pruebas de fallo, presupuesto y despliegue virtual.

F12 · Hardware

Banco de servos, límites, parada, ensayo supervisado y gradual.

F13 · Collective

Abstracción y transferencia a otro perfil, pruebas de regresión.

Orden de trabajo. No saltar F2 para crear primero un humanoide. Priorizar SWE como demostración central
y medir su ventaja antes de ampliar. Cada fase define entrada, salida, código, prueba, resultado real,
evidencia y próximo paso, siguiendo el formato de Bajo Control. Si no existe evidencia, marcar pendiente.
Mantener modo simulation_only hasta autorización explícita para hardware.

## 25 · Primer experimento ejecutable: SWE mínimo

*Implementación Y Reconstrucción*

Qué pide. Demostrar que un mundo puede activar objetos cercanos, conservar memoria y mantener un
evento remoto sin simularlo todo. El ejemplo es Python estándar; no necesita GPU ni MuJoCo. Es un
esqueleto didáctico, no un robot ni un benchmark de consumo. Guardar como examples/swe_min.py.
from math import dist

# Calcula la distancia entre dos puntos.

objetos = [ # Lista de objetos con posición (m) y memoria.
{"nombre": "taza", "pos": (1., 0.), "ancla": False}, # Sin evento.
{"nombre": "maquina", "pos": (0., 0.), "ancla": True}, # Con evento.
{"nombre": "mesa", "pos": (8., 0.), "ancla": False}, # Sin evento.
] # Cada diccionario representa un objeto del mundo.
for objeto in objetos: # Recorre todos los objetos registrados.
objeto["estado"] = "comprimido" # Estado inicial de memoria.
def actualizar(robot, entrada=2., salida=2.5): # Radios en metros.
for objeto in objetos: # Evalúa la distancia de cada objeto.
d = dist(objeto["pos"], robot) # Distancia real del modelo.
limite = entrada # Radio para ingresar a la burbuja.
if objeto["estado"] == "activo": # Si ya estaba activo...
limite = salida # Usa otro radio para evitar parpadeos.
if d <= limite: # Objeto dentro del rango permitido.
objeto["estado"] = "activo" # Activa su representación.
elif objeto["ancla"]: # Si existe un evento pendiente...
objeto["estado"] = "predictivo" # Conserva la predicción.
else: # Fuera de rango y sin evento pendiente.
objeto["estado"] = "comprimido" # Reduce su detalle.
actualizar((0., 0.)) # Robot en la primera ubicación.
assert objetos[0]["estado"] == "activo" # Comprueba la taza.
actualizar((8., 0.)) # Robot en la segunda ubicación.
assert objetos[0]["estado"] == "comprimido" # Taza en memoria.
assert objetos[1]["estado"] == "predictivo" # Conserva el evento.
assert objetos[2]["estado"] == "activo" # Activa la mesa.
for objeto in objetos: # Recorre resultados para mostrarlos.
print(objeto["nombre"], objeto["estado"]) # Evidencia en consola.

Qué falta. Geometría 3D, percepción, cola real de eventos, incertidumbre, liberación de memoria, física,
prioridades y protección. El ejemplo no pretende demostrar ahorro real. Extender a mapa de tres salas, reloj
virtual, snapshots reproducibles y comparación contra simulación siempre activa. No usar hardware en esta
etapa.

## 26 · Pruebas, métricas y evidencia Prueba

*Implementación Y Reconstrucción*

Criterio inicial (a acordar según equipo)

SWE-01 carga y descarga

Objetos fuera de región pierden detalle; ancla persiste.

SWE-02 retorno

Detectar objeto movido; no tratar memoria como observación.

SWE-03 temporal

Evento vence y solicita verificación; maneja cancelación.

GEO-01 malla

Persiste al girar cámara; color solo en aristas.

GEO-02 MUT

Transformación ida/vuelta consistente; sectores sin discontinuidad.

CTRL-01 seguimiento

Error RMS, sobreimpulso, tiempo de asentamiento y saturación.

CTRL-02 híbrido

Comparar clásico, neuronal, residual y recuperación con misma planta.

SAFE-01 fallos

Sensor vencido, motor saturado, pérdida red, reloj y parada.

ART-01 dibujo

Error geométrico del trazo y repetibilidad.

LEARN-01 transferencia

Habilidad adaptada a otro cuerpo, revalidada.

PERF-01 recursos

RAM pico, CPU, latencia p50/p95/p99, deadlines y energía si medible.

Comparar siempre-activo contra SWE selectivo en escena idéntica, misma semilla, duración, hardware y
objetivo. Medir también coste de reconstrucción y latencia al despertar regiones. Reportar trade-offs, no solo
mejoras. Guardar CSV, gráficos, versión, configuración, comando, logs, capturas y test reproducible en
docs/evidence/. No presentar una maqueta como una captura de software funcionando ni simular cifras de
rendimiento como datos medidos.
Para el primer brazo, elegir tolerancias después de conocer alcance, precisión de sensores, resolución y
actuadores. Medir latencia extremo a extremo, errores en condiciones difíciles y tasa de fallos. Probar límites
en simulación antes de ensayos físicos; presencia de personas solo tras evaluación de riesgos y autorización.

## 27 · Archivos de memoria para Claude

*Implementación Y Reconstrucción*

Inspirado en la Biblia de CAD, se mantienen archivos pequeños de continuidad separados de la
especificación extensa. Crear o adaptar dentro del proyecto, sin pisar archivos existentes. El documento
Markdown de esta Biblia puede quedar en docs/architecture/BIBLIA_ACG.md.
Archivo

Contenido

CLAUDE.md

Reglas de trabajo, arquitectura, restricciones y orden de lectura.

CONTINUAR.md

Estado comprobado, rama, tareas y próximo paso exacto.

BITACORA.md

Fecha, decisión, motivo, fuente, alternativa y consecuencias.

LEEME.md / README.md

Carpetas, dependencias, cómo instalar, ejecutar y probar.

docs/adr/

Decisiones técnicas que requieren justificación.

docs/evidence/

Resultados reproducibles y fallos reales.

Reglas Claude: leer primero CONTINUAR.md, esta Biblia y el README existente. Explicar en español de
Chile, con instrucciones paso a paso. Inspeccionar antes de cambiar; no inventar características del SO,
motores, mediciones ni APIs. Trabajar en rama de desarrollo si existe Git, revisar diff, no publicar ni fusionar
automáticamente sin autorización. Secretos fuera de chat y repo. Usar herramientas abiertas verificando
versiones y licencias. Registrar decisiones y evidencia al cerrar cada etapa. No introducir cambios silenciosos
en contratos, seguridad o núcleo.
Estado inicial real de esta Biblia. Arquitectura conceptual definida en el diálogo. No se ha inspeccionado el
código del SO, no se ha ejecutado una simulación MuJoCo, no hay hardware elegido ni métricas reales. El
siguiente paso es F0: inventario del SO y plan de integración sin cambios, seguido de F1/F2 en modo virtual.

## 28 · Prompts para Claude: copiar y ejecutar por etapas

*Implementación Y Reconstrucción*

P0 — Arranque e integración (primero). Lee esta Biblia completa y el repositorio de mi sistema operativo. No
escribas código todavía. Identifica estructura, lenguaje, runtime, scheduler, IPC, reloj, almacenamiento,
hardware, permisos y pruebas. Distingue lo que existe de lo propuesto. Diseña integración de ACG como
módulo sin alterar el kernel innecesariamente. Presenta mapa de dependencias, riesgos, archivos que tocarías
y plan por fases. Si no puedes verificar algo, márcalo pendiente.
P1 — Memoria y contratos. Tras aprobar el plan, crea o adapta CLAUDE.md, CONTINUAR.md,
BITACORA.md y README. Define esquemas de estado, marcos, unidades, timestamps, región, objeto,
evento, acción y feedback. Agrega tests y ejemplos. No conectes actuadores.
P2 — SWE. Implementa un MVP reproducible de tres salas con regiones activas, ancladas, comprimidas,
predictivas y purgadas; prioridad, histéresis, reloj virtual y eventos. Conserva mapa global mínimo. Compara
contra baseline siempre activo; registra CPU, memoria y latencia. No inventes métricas.
P3 — Spatial y MUT. Implementa mallas adheridas a planos y cilindros en un mundo virtual; líneas coloreadas
por distancia, sin relleno; círculo local, coordenadas y sectores corporales. Prueba cambio de cámara y
movimiento del objeto. A continuación integra webcam calibrada y cuantifica incertidumbre.
P4 — Física y control. Usa MuJoCo para brazo virtual, calcula cinemática y trayectoria hacia parche, registra
tres señales. Implementa PID con saturación, anti-windup, filtro derivativo y supervisor. Compara con política
neuronal y residual solo cuando exista una base validada.
P5 — Imaginación, personalidad y aprendizaje. Genera storyboard vectorial y plan estructurado para
habilidad nueva; simula, evalúa y conserva evidencias. Crea dos perfiles de personalidad y un idle seguro.
Abstrae una habilidad neutra y vuelve a validarla en otro cuerpo.
P6 — Arte, Runtime y SO. Construye Canvas con trazos editables y exportación de trayectoria. Integra
Runtime mediante adaptadores aprobados. Mantén modo virtual y comprueba fallos, recursos y
recuperación antes de cualquier ensayo físico. Al cerrar, registra estado, tests, limitaciones y siguiente paso
exacto.

## 29 · Decisiones, pendientes y referencias

*Referencia*

Decisiones consolidadas del diálogo. SWE es eje; mapa matemático local con descarga selectiva; eventos
remotos y memoria diferida; superficies ajustadas al objeto con líneas coloreadas y radio interno; MUT
centrado en máquina; control híbrido con feedback; núcleo protegido y portable; personalidad y habilidades
independientes; imaginación geométrica; aprendizaje colectivo validado; arte y CAD; Studio unificado,
Runtime ligero.
Pendientes críticos. Nombre definitivo y arquitectura del SO; hardware, consumo objetivo, presupuesto y
plazos; representación de mapa y resolución; elección de modelos monoculares y licencias; umbrales de
incertidumbre; dominio de estabilidad; límites de fuerza y temperatura; contratos de actualización; normativa
y seguridad de cada aplicación; validación de datos, pruebas en hardware y evaluación de privacidad. No hay
garantía de AGI, precisión métrica monocular, estabilidad universal ni ahorro hasta medir.
Fuentes del diseño. Diálogo ACG del usuario (fuente principal de requisitos). Bajo Control: La Biblia del
Control Automático, edición 30-11-2026, pp. 3–7 y sección 16 (etapas, ecuaciones, plantilla y evidencia). La
Biblia de CAD, edición 14-10-2026, pp. 1–6, 75–76 y 122 (documento maestro, motor determinista,
memoria y prompts). Ambas aportan método y formato; sus resultados no se atribuyen a ACG.
Referencias técnicas verificadas para esta edición:
- MuJoCo, simulación y sleeping: https://mujoco.readthedocs.io/en/stable/programming/simulation.html
- Nav2 Costmap 2D, rolling window: https://docs.nav2.org/rolling/configuration_and_development/configur
ation_guide/core_servers/costmap_2d/
- Depth Anything V2, profundidad métrica:
https://github.com/DepthAnything/Depth-Anything-V2/tree/main/metric_depth
- Johannink et al., Residual Reinforcement Learning for Robot Control: https://arxiv.org/abs/1812.03201
Referencias de inspiración aportadas por el usuario, pendientes de verificar individualmente antes de
incorporarlas como dependencias: canales Kayan/Kavan y Jdex/ShayDex; Training AI to Backflip in C++
Python; Simulating Tesla FSD in C++; Making a Black Hole in C++; Simulating Rockets in C++; I Simulated a
Galaxy in Python; Draft: A Parametric Tool for Robot Design Exploration. Disney Imagineering, Olaf, BDX,
H.E.R.B.I.E. y diseño de disfraces físicos. No asumir acceso a su software ni datos internos.

## 30 · Glosario y criterio final

*Referencia*

Término

Definición

SWE

Motor que administra realidad espacial y temporal selectiva.

MUT

Direccionamiento corporal y transformaciones entre marcos.

Parche

Región de superficie parametrizada, con ID y dominio.

Ancla

Referencia espacial o evento persistente.

Vóxel / octree

Celda 3D / jerarquía de ocho subdivisiones.

SLAM

Localización y mapeo simultáneos.

Covarianza

Representación de incertidumbre de una estimación.

PID

Corrección proporcional, integral y derivativa.

MPC

Control predictivo basado en modelo y horizonte.

Residual RL

Aprendizaje de una corrección sobre controlador base.

Gemelo físico

Modelo del cuerpo con parámetros, sensores y límites.

Sim-to-real

Transferencia de simulación a sistema físico.

Jerk

Derivada temporal de la aceleración.

Habilidad neutra

Protocolo abstraído de un cuerpo concreto, sujeto a revalidación.

HAL / IPC

Abstracción de hardware / comunicación entre procesos.

Runtime

Núcleo de ejecución local optimizado.

Cierre. El éxito no será que ACG simule la mayor cantidad posible de cosas. Será que pueda conservar
suficiente información para cumplir un objetivo, reconocer cuándo no sabe, elegir la representación y el
controlador adecuados, actuar dentro de límites y comprobar su resultado, con menos recursos que un
sistema que procesa todo permanentemente. Cada afirmación de desempeño debe poder rastrearse a una
prueba.

## 31 · Entorno oficial de trabajo: herramientas que ya conocemos

*Referencia*

Base documentada, no supuesta. Bajo Control, edición 30-11-2026, sección 01 y capítulo 11 (Steam Deck),
registra MATLAB Online + Simulink en navegador, PyCharm OSS instalado desde Discover en
SteamOS/Linux, Python 3.14 en .venv, Matplotlib, Paho MQTT, PyQt6 y el broker público HiveMQ. El
capítulo 02 documenta el puente de ganancias JSON y respuestas CSV entre MATLAB y Python. Claude fue
apoyo de trabajo. Son antecedentes del laboratorio de control, no pruebas de ACG. La versión de Python
usada allí no obliga a usarla para ACG: comprobar compatibilidad de paquetes antes de fijarla.
Herramienta

Uso oficial recomendado en ACG

PyCharm (OSS ya instalado o
núcleo gratuito actual)

IDE principal; ejecutar, depurar, probar y administrar .venv.

MATLAB Online + Simulink

Banco de referencia: identificación de planta, P/PI/PID, Kcr/Pcr, Ziegler-Nichols,
pidtune, saturación y Scope. Según acceso y licencia.

Python

Primer SWE, MUT, mallas, scheduler, controlador, pruebas y adaptadores del SO.

MuJoCo

Motor físico libre; instalar bindings oficiales mujoco, modelos MJCF, contactos,
articulaciones y perturbaciones.

NumPy / SciPy / SymPy / control

Vectores, integración, optimización, derivadas y análisis de control.

Matplotlib / PyQt6

Ondas, osciloscopio, paneles y herramientas gráficas de laboratorio. Revisar licencia
de PyQt6 para distribución.

PyTorch / OpenCV

Incorporar por etapas redes neuronales y cámara; no son requisitos del SWE
mínimo.

Paho MQTT

Telemetría y ensayos IoT opcionales; no usar broker público para control de
actuadores reales ni secretos.

JSON / CSV

Contratos de parámetros y trazas para comparar herramientas.

Rust

Runtime protegido y portable, una vez que la lógica Python esté validada.

Alternativas libres. GNU Octave con paquete control, o Python con python-control, para funciones de
transferencia, polos y respuestas; Scilab/Xcos para diagramas de bloques. No se promete compatibilidad
directa con archivos .slx, pidtune ni todos los toolboxes. MuJoCo es el simulador físico principal;
CoppeliaSim puede complementar el modelado, previa revisión de licencia. MATLAB/Simulink son
instrumentos de desarrollo y contraste, no dependencias obligatorias del sistema operativo ni del robot.
Referencias oficiales: https://www.jetbrains.com/help/pycharm/unified-pycharm.html ·
https://mujoco.readthedocs.io/en/stable/python.html · https://python-control.readthedocs.io/en/stable/ ·
https://github.com/gnu-octave/pkg-control · https://www.scilab.org/software/xcos ·
https://www.mathworks.com/products/matlab-online.html

## 32 · Receta de laboratorio doméstico y transferencia de control

*Referencia*

Primero: utilizar la Steam Deck en modo escritorio o el computador disponible. Abrir el repositorio existente
en PyCharm, comprobar el intérprete y crear un entorno aislado de ACG con Python compatible con las
dependencias (3.11 o 3.12 como candidatos iniciales, no requisito fijo). No modificar la instalación del
laboratorio EV3 ni el entorno del SO anfitrión. En Linux, desde la carpeta nueva:
python3 --version # Comprueba la versión de Python disponible.
python3 -m venv .venv # Crea un entorno aislado para ACG.
.venv/bin/python -m pip install numpy scipy sympy matplotlib control pytest
# Instala las bibliotecas matemáticas, de gráficos y pruebas.
.venv/bin/python -m pip install mujoco # Instala el simulador físico.
.venv/bin/python -c "import mujoco; print(mujoco.__version__)"
# Comprueba que MuJoCo se puede importar y muestra su versión.
.venv/bin/python -m pip freeze > requirements-lock.txt # Guarda versiones.

Si faltan paquetes compatibles o falla la ventana gráfica, registrar el error y seleccionar un intérprete
compatible. En el laboratorio original se solucionó el gráfico interactivo mediante PyQt6 y
MPLBACKEND=QtAgg; si se requiere, probar esa solución en el entorno ACG, sin imponerla a MuJoCo (su visor
usa su propia infraestructura gráfica). Priorizar CPU y simulación sin visor para pruebas automatizadas; medir
rendimiento antes de intentar entrenamiento neuronal masivo en Steam Deck.
Paso

Trabajo y evidencia requerida

1 · SWE en PyCharm

Ejecutar F1/F2, tres zonas, purga y ancla temporal. Guardar tests y trazas.

2 · Referencia de control

Identificar una planta simulada, comparar P, PI y PID en MATLAB/Simulink u
opciones libres. Kcr solo en simulación si existe oscilación crítica; no forzar
inestabilidad física.

3 · Puente

Exportar ganancias, unidades, periodo de muestreo, límites, filtro y anti-windup a
JSON; exportar tiempo, referencia, medición y mando a CSV.

4 · Python + MuJoCo

Ejecutar el mismo controlador con planta equivalente antes de pasar al brazo;
después medir error espacial, torque, contacto y perturbaciones.

5 · Panel

Graficar las tres señales de ACG, error, saturación y autoridad neuronal; conservar
capturas y resultados reales.

6 · Integración SO

Claude audita el repositorio, diseña adaptadores y mantiene modo virtual. Rust y
hardware solo después de pruebas.

Prompt adicional para Claude. Usa como entorno principal PyCharm, Python y MuJoCo; aprovecha MATLAB
Online y Simulink para análisis y validación cuando estén disponibles. Extrae el método de Bajo Control
(identificación, P, PI, PID, saturación, anti-windup, JSON/CSV y pruebas), pero no reutilices ganancias del
estanque para un robot. Crea una ruta equivalente sin licencias comerciales con Python, python-control y, si
es útil, Octave o Xcos. Antes de instalar, verifica intérprete, dependencias, recursos y permisos. Documenta
comandos, versiones, resultados y fallos. No declares compatibilidad con mi SO o Steam Deck hasta probarla.
No uses MQTT público para control físico. No alteres SWE como eje central.

## 33 · Norma obligatoria: enseñar el código y la matemática

*Laboratorio Didáctico*

Origen del método. Bajo Control, páginas 6–8 (fórmulas y script comentado), 12 (P y Kcr), 18
(Ziegler-Nichols), sección 09 (mi_pid.py) y sección 16 (plantilla para otro equipo). En esa guía el
procedimiento se puede repetir cambiando los datos de entrada. La Biblia de CAD aporta la continuidad de
Claude y los prompts. Esta edición aplica ambas ideas a ACG; los ejercicios siguientes son nuevos, no
resultados del Grupo 14.
Regla ACG-DOC-01, obligatoria para Claude. Escribir en español técnico claro, de Chile. Mantener la
nomenclatura conocida: referencia, medicion, error, integral, derivada, Kp, Ki, Kd, dt, u, u_saturada. Si una
interfaz existente exige nombres en inglés, conservar el contrato y explicar su equivalencia. No renombrar
archivos o variables del SO sin motivo. Usar primero asignaciones, operaciones, if/else, for, print, funciones y
clases sencillas ya presentes en Bajo Control. No introducir una abreviatura, comando, biblioteca o estructura
sin definirla. No usar puntos suspensivos en lugar de código ejecutable, funciones inexistentes ni
dependencias ocultas.
Comentarios. Toda línea ejecutable debe tener su explicación al lado; MATLAB usa %, Python y terminal de
Linux usan #, Rust y C++ usan //. En JSON no se permiten comentarios: explicar cada campo en una tabla
contigua; en XML/MJCF utilizar comentarios XML o una explicación por línea numerada fuera del archivo.
No romper la sintaxis para cumplir el formato. Las líneas de cierre o separadores también deben explicarse
cuando su función no sea evidente. Mantener comentarios cortos, específicos y unidades visibles.
Cada etapa debe traer

Qué se debe entregar

1 · Qué pide

Problema, objetivo, entradas y salidas.

2 · Fórmula

Ecuación, símbolos, unidades, hipótesis y ejemplo calculado a mano.

3 · Preparación

Programa, archivo, carpeta, dependencias y dónde escribir.

4 · Código

Script íntegro, comentado línea por línea, comandos nuevos explicados.

5 · Montaje

Bloques, parámetros y conexiones si corresponde Simulink o MuJoCo.

6 · Ejecución

Botón Run/F5 o comando de terminal, en orden.

7 · Resultado

Esperado antes de probar; medido después de probar.

8 · Evidencia

Captura de código, consola, gráfico, datos CSV y prueba.

9 · Corrección

Qué cambiar, qué no cambiar, error y forma de resolverlo.

10 · Defensa

Poder explicar cada número y comando sin ayuda de IA.

Puerta de avance. No dar una etapa por terminada si no se puede ejecutar de principio a fin y explicar sus
resultados. Separar los datos de entrada del algoritmo. Mantener un ejemplo sencillo y después una
implementación optimizada; si cambian los algoritmos, actualizar fórmula, código, pruebas y documentación
juntos. No reutilizar las ganancias del estanque en los motores. Las fórmulas de los capítulos 04–13 son
modelos de partida: antes de programar cada una, convertirla a una ficha con estas diez partes. Los ejemplos
34–40 enseñan el formato, no implementan toda la arquitectura.

## 34 · Etapa 1 — Preparar PyCharm y calcular distancias

*Laboratorio Didáctico*

Qué pide. Ejecutar la primera ecuación del SWE sin cámara, motor ni simulador. El robot O está en (0,0) y la
taza en (3,4), en metros. Usar el teorema de Pitágoras: d = sqrt((x_obj-x_robot)^2 + (y_obj-y_robot)^2). dx y
dy son diferencias de coordenadas en m; d es distancia en m. A mano: sqrt(9+16)=5 m. Esto supone un plano
sin obstáculos; no es distancia de recorrido.
Paso 1. Abrir PyCharm en modo escritorio. File → New Project (o abrir una carpeta de laboratorio dentro del
proyecto sin modificar el SO). Seleccionar el intérprete de Python del entorno virtual descrito en capítulo 32.
Crear distancia.py con el siguiente código. No instalar bibliotecas externas para esta etapa.
from math import sqrt # Importa la función raíz cuadrada.
x_robot = 0.0 # Posición X del robot, en metros.
y_robot = 0.0 # Posición Y del robot, en metros.
x_obj = 3.0 # Posición X del objeto, en metros.
y_obj = 4.0 # Posición Y del objeto, en metros.
dx = x_obj - x_robot # Diferencia horizontal, en metros.
dy = y_obj - y_robot # Diferencia vertical, en metros.
d = sqrt(dx**2 + dy**2) # Distancia recta por Pitágoras.
print("Distancia (m):", d) # Muestra el resultado en consola.
assert d == 5.0 # Comprueba el resultado del ejemplo.

Comandos nuevos. from math import sqrt trae solo la raíz cuadrada de la biblioteca estándar; **2 eleva al
cuadrado; assert detiene el script si la condición es falsa; print muestra un resultado. No confundir =
(asignar) con == (comparar).
Paso 2. Clic derecho sobre el archivo → Run 'distancia'. Alternativamente escribir python distancia.py en la
terminal con el entorno activo. Esperado: Distancia (m): 5.0. Cambiar solo x_obj e y_obj a 0 y 2; cambiar el
valor esperado del assert a 2.0. Guardar captura del archivo y consola. La ubicación real necesitará
calibración de cámara y referencia métrica; aquí conocemos las posiciones exactas.

## 35 · Etapa 2 — Activar, comprimir y recordar una zona

*Laboratorio Didáctico*

Qué pide. Utilizar swe_min.py del capítulo 25. Distinguir una taza cercana, una mesa lejana y una máquina
con evento pendiente. Radio de entrada = 2 m; radio de salida = 2,5 m. La diferencia es histéresis: evita que
un objeto situado justo en el límite se active y desactive repetidamente.
Fórmula. Si d ≤ radio, estado activo; si no y existe ancla, predictivo; en otro caso, comprimido. d es distancia
euclidiana en m. El radio se selecciona según el estado anterior. Las tres posiciones son datos sintéticos. No
se ejecutan todavía cálculos de física real.
Paso a paso. 1. Crear swe_min.py en PyCharm y copiar íntegramente el script del capítulo 25. 2. Ejecutar
Run. 3. Leer consola: taza comprimido, maquina predictivo, mesa activo. 4. Cambiar el punto final a (1,0) y
ajustar las comprobaciones al nuevo resultado. 5. Restaurar el caso original y guardar evidencia. 6. Agregar
una habitación más y probar retorno. No confundir cambiar una etiqueta de estado con liberar realmente
memoria; eso se mide después al cargar/descargar geometría.
Comando nuevo

Para qué sirve

[]

Lista ordenada de objetos.

{}

Diccionario con campos nombre, posición, ancla y estado.

objeto["estado"]

Lee o cambia un campo de un objeto.

def actualizar(...)

Define la función que ejecuta las reglas.

for objeto in objetos

Recorre cada objeto de la lista.

elif

Comprueba otra condición si la anterior fue falsa.

dist(a,b)

Distancia euclidiana entre dos coordenadas.

Resultado esperado. Tres comprobaciones de estados superadas al final, sin errores de consola. Para el
siguiente ensayo introducir dos posiciones separadas por pocos centímetros cerca del radio y verificar que la
histéresis mantiene el estado. La prueba de rendimiento exige crear y liberar mallas reales y medir RAM/CPU
con el mismo escenario de comparación.

## 36 · Etapa 3 — Eventos temporales sin simular todo

*Laboratorio Didáctico*

Qué pide. Conservar una tarea pendiente aunque el robot abandone la habitación. Ejemplo: una máquina
inició en t0=0 s y debería acabar en 120 s. t_fin=t0+duracion. El tiempo restante es max(0,t_fin-t). Los
tiempos son segundos de reloj simulado. max elige el mayor de dos valores; no permite mostrar tiempo
restante negativo.
t0 = 0.0 # Tiempo inicial de la tarea, en segundos.
duracion = 120.0 # Tiempo previsto de trabajo, en segundos.
t_fin = t0 + duracion # Instante en que se debe verificar.
for t in [0.0, 119.0, 120.0]: # Tres instantes de prueba.
restante = max(0.0, t_fin-t) # Segundos que faltan.
if t >= t_fin: # Llegó el momento de comprobar la máquina.
estado = "verificar" # No significa que ya terminó.
else: # Todavía falta tiempo para la revisión.
estado = "pendiente" # Mantiene el ancla de memoria.
print(t, restante, estado) # Registra las tres variables.

Ejecución. Crear eventos.py; Run. Esperado: (0,120,pendiente), (119,1,pendiente) y (120,0,verificar).
Cambiar duración a 60 s y observar. No esperar dos minutos reales: la lista representa un reloj virtual.
Posteriormente sustituirla por una cola de eventos y un reloj monotónico, explicando cada función nueva.
Guardar ancla, hora, modelo, incertidumbre y condición de verificación como capítulo 06.
Otra fórmula del mismo módulo. Persona en trayectoria directa: t_llegada=d/v; d en m, v en m/s, t en s. Con
15 m y 1,2 m/s, t=12,5 s. Si v≤0 no hay estimación válida de llegada; si cambia la trayectoria, actualizar. La
temperatura estimada usa T=Ta+(T0-Ta)*exp(-k*t); T y Ta en °C, k en 1/s, t en s. Requiere medir T0, Ta y
ajustar k; no asignar k sin datos. Estos modelos son predicciones, no mediciones ni alarmas de seguridad.

## 37 · Etapa 4 — MUT y selección radial de una superficie

*Laboratorio Didáctico*

Qué pide. Transformar una orden de dirección B (30°), distancia 0,65 m y elevación 15° en coordenadas. Se
conserva la convención del capítulo 09: X hacia delante, Y hacia la izquierda y Z hacia arriba, θ positivo a la
derecha. Fórmulas: x=r cos(phi) cos(theta); y=-r cos(phi) sin(theta); z=r sin(phi). Los ángulos de las funciones
trigonométricas están en radianes: rad=grados*pi/180. La región B es una etiqueta, no una articulación.
from math import pi, sin, cos # Constante pi y trigonometría.
r = 0.65 # Distancia radial en metros.
theta = 30*pi/180 # Azimut de B, convertido a radianes.
phi = 15*pi/180 # Elevación, convertida a radianes.
x = r*cos(phi)*cos(theta) # Coordenada frontal en metros.
y = -r*cos(phi)*sin(theta) # Coordenada lateral en metros.
z = r*sin(phi) # Coordenada vertical en metros.
print("XYZ (m):", x, y, z) # Coordenadas del objetivo.

Paso a paso. Crear mut.py, Run, comparar con calculadora o MATLAB (cosd, sind si se conservan grados;
documentar esos comandos antes de usarlos). Esperado aproximadamente X=0,544 m, Y=-0,314 m, Z=0,168
m. Cambiar θ a 90° y comprobar X cercano a cero y Y negativo. No interpretar estos resultados como una
trayectoria alcanzable: faltan articulaciones y colisiones.
Parche de taza. Para un cilindro de radio R=0,04 m, S(u,v)=(R cos u,R sin u,v). u es el ángulo alrededor de la
taza en rad; v la altura en m. La curvatura circunferencial es 1/R=25 m⁻¹; la longitudinal es cero. Una
selección de radio normalizado rho y ángulo alfa dentro de un parche usa u=uc+rho*Ru*cos(alfa),
v=vc+rho*Rv*sin(alfa); Ru en rad y Rv en m. No equivale a distancia geodésica. El color de la línea representa
distancia y no modifica la geometría.
from math import pi, sin, cos # Funciones geométricas.
R = 0.04 # Radio conocido de la taza, en metros.
uc = 0.0 # Centro angular del parche, en radianes.
vc = 0.05 # Centro vertical del parche, en metros.
Ru = 0.20 # Semiancho angular, en radianes.
Rv = 0.02 # Semialto vertical, en metros.
rho = 0.70 # Radio normalizado, entre cero y uno.
alfa = 60*pi/180 # Dirección interna, en radianes.
u = uc + rho*Ru*cos(alfa) # Ángulo local de contacto.
v = vc + rho*Rv*sin(alfa) # Altura local de contacto.
x = R*cos(u) # Coordenada X en marco de la taza.
y = R*sin(u) # Coordenada Y en marco de la taza.
z = v # Coordenada Z en marco de la taza.
k = 1/R # Curvatura del cilindro, en 1/m.
print("Punto local (m):", x, y, z) # Punto seleccionado.
print("Curvatura (1/m):", k) # Muestra la curvatura.

Guardar como parche.py. Esperado: punto (0,03990; 0,00280; 0,06212) m y curvatura 25 m⁻¹. Este punto
sigue la superficie matemática, no una cuadrícula de cámara. Falta transformar el marco local a mundo y
cuerpo; no sumar coordenadas de marcos distintos sin transformación. La curvatura no prueba tensión ni
resistencia del material.

## 38 · Etapa 5 — De la planta al control P, PI y PID en MATLAB

*Laboratorio Didáctico*

Qué pide. Repetir el método de Bajo Control con una planta virtual sencilla, independiente de los motores
reales. Datos nuevos ilustrativos: Ga=1, Gp=1/(2s+1), H=1; referencia unitaria. Entrada y salida normalizadas.
K=1, tau=2 s, theta=0 s. G(s) representa la relación salida/entrada en Laplace; s es variable compleja. Con P y
Kp=2, T(s)=2/(2s+3); valor final 2/3 y ess=1/3. Una planta de primer orden sin retardo con P positivo no
tiene Kcr finita: no forzar una oscilación para aplicar Ziegler-Nichols.
MATLAB Online. Crear control_acg.m y ejecutar Run. Los comandos tf, feedback, pid, step, stepinfo,
pole, dcgain corresponden al método de la Biblia de Control; requieren las herramientas de control
disponibles en la licencia.
clear; clc; close all; % Limpia variables, consola y figuras.
s = tf('s');
% Crea la variable de Laplace.
Ga = 1;
% Actuador ideal de este ejemplo.
Gp = 1/(2*s+1);
% Planta de primer orden: tau = 2 s.
H = 1;
% Sensor ideal, ganancia unitaria.
Kp = 2;
% Ganancia proporcional de ejemplo.
Ki = 1;
% Ganancia integral de ejemplo.
Kd = 0.2;
% Ganancia derivativa de ejemplo.
Tf = 0.05;
% Constante del filtro derivativo (s).
CP = pid(Kp);
% Control proporcional.
CPI = pid(Kp,Ki);
% Control proporcional-integral.
CPID = pid(Kp,Ki,Kd,Tf); % PID con derivada filtrada.
TP = feedback(CP*Ga*Gp,H); % Lazo cerrado P.
TPI = feedback(CPI*Ga*Gp,H); % Lazo cerrado PI.
TPID = feedback(CPID*Ga*Gp,H); % Lazo cerrado PID.
figure; step(TP,TPI,TPID,20); grid on; % Grafica 20 segundos.
title('ACG: control P, PI y PID'); % Nombre de la figura.
ylabel('Salida normalizada'); % Unidad de la salida.
legend('P','PI','PID'); % Identifica las tres curvas.
ess = 1-dcgain(TP)
% Error estacionario del control P.
stepinfo(TPID)
% Sobreimpulso y establecimiento del PID.
pole(TPID)
% Polos del lazo PID para analizar estabilidad.

Interpretación. pid construye el controlador; con cuatro argumentos agrega filtro derivativo Tf; feedback
cierra el lazo con retroalimentación negativa; step aplica escalón; stepinfo mide respuesta; dcgain evalúa
ganancia estática; pole muestra polos. Verificar polos de parte real negativa para este modelo lineal
continuo. Para PI/PID se espera error estacionario cero si el lazo es estable y no hay saturación persistente.
Los números son ejemplos y no ganancias de motor. No se ha ejecutado MATLAB en esta edición.
Simulink, paso a paso. Crear modelo en blanco. En Library Browser agregar Step, Sum (signos +−), PID
Controller, Transfer Fcn y Scope. Conectar Step → Sum → PID Controller → Transfer Fcn → Scope.
Ramificar salida de planta al puerto negativo de Sum. Step: tiempo 0, inicial 0, final 1. Transfer Fcn:
numerador [1], denominador [2 1]. Sensor ideal directo. En el bloque controlador seleccionar P, luego PI y
luego PID; usar Kp, Ki, Kd de arriba y para el PID filtro N=1/Tf=20 s⁻¹ en forma paralela. Stop Time=20 s.
Registrar cada gráfica y comparar con MATLAB. Agregar Saturation o límites del bloque PID en un ensayo
separado y comprobar anti-windup. No afirmar equivalencia exacta si solver, filtro o inicialización difieren.

## 39 · Etapa 6 — PID digital explicado en Python

*Laboratorio Didáctico*

Qué pide. Implementar el mismo principio que mi_pid.py de Bajo Control en una planta virtual, sin utilizar el
verificador _revisar_huecos que pertenece a la guía del docente. Error e=referencia-medicion;
integral_nueva=integral+e*dt; derivada=(e-e_anterior)/dt; u=Kp*e+Ki*integral_nueva+Kd*derivada. La planta
2*dy/dt+y=u se aproxima con Euler: y_nueva=y+dt*(u-y)/2. dt=0,01 s; entrada y salida normalizadas;
ganancias de ejemplo. Mantener límites de mando [0,2]. Este ensayo usa PI (Kd=0) para aislar la integral;
después se puede introducir D filtrada, sin equiparar la D sin filtro con MATLAB.
Kp = 2.0 # Ganancia proporcional de la planta virtual.
Ki = 1.0 # Ganancia integral de la planta virtual.
Kd = 0.0 # Derivada desactivada para la prueba PI.
dt = 0.01 # Intervalo de muestreo en segundos.
referencia = 1.0 # Objetivo normalizado del ensayo.
medicion = 0.0 # Salida inicial normalizada.
integral = 0.0 # Error acumulado inicial.
error_anterior = referencia-medicion # Error inicial.
u_min = 0.0 # Mando mínimo permitido.
u_max = 2.0 # Mando máximo permitido.
for paso in range(2000): # 2000 pasos: 20 segundos.
error = referencia-medicion # Diferencia objetivo-salida.
integral_nueva = integral+error*dt # Acumulación del error.
derivada = (error-error_anterior)/dt # Cambio del error/s.
u = Kp*error+Ki*integral_nueva+Kd*derivada # Mando PI/PID.
u_saturada = min(max(u,u_min),u_max) # Limita el mando.
if u_saturada == u: # Clamping sencillo de Bajo Control.
integral = integral_nueva # Integra solo sin saturar.
medicion = medicion+dt*(u_saturada-medicion)/2 # Planta.
error_anterior = error # Guarda el error para el paso siguiente.
print("Salida final:", medicion) # Resultado del último paso.
print("Error final:", referencia-medicion) # Error residual.
assert abs(referencia-medicion) < 0.01 # Tolerancia del ejemplo.

Comandos y datos. range(2000) produce índices de 0 a 1999; min(max(...)) recorta el mando; abs calcula
magnitud del error. Kp convierte error a mando; Ki convierte integral de error a mando y Kd convierte
cambio de error por segundo a mando. La integral conserva unidades de error·s. La derivada tiene unidades
de error/s. El clamping reproduce la convención didáctica del documento de control; para ACG real debe
permitir descargar la integral cuando corresponda y tratar el filtro D, ruido y transferencia entre
controladores.
Ejecución y comparación. Guardar control_pi.py; Run. Probar Ki=0, retirando o ajustando el assert: el
control P deja error ≈1/3. Restaurar Ki=1; comprobar la reducción de error. Luego registrar las tres señales
de ACG: objetivo r, referencia planificada p y salida y; en este ensayo p=r. Guardar datos CSV y gráficos
antes de cambiar Kd, dt o límites. El script prueba una planta sencilla, no la estabilidad de un brazo real.

## 40 · Etapa 7 — Graficar las tres ondas y abrir MuJoCo

*Laboratorio Didáctico*

Qué pide. Construir el panel de medición antes de añadir redes neuronales. En PyCharm instalar Matplotlib
en el entorno ACG (ver capítulo 32). El siguiente código genera un gráfico de trayectoria ilustrativa, no
mediciones. linspace crea tiempos equiespaciados; exp calcula exponencial; plot dibuja; savefig guarda
evidencia; show abre la ventana. np y plt son nombres cortos de bibliotecas, no comandos de MATLAB.
import numpy as np # Biblioteca para vectores y funciones.
import matplotlib.pyplot as plt # Biblioteca para gráficos.
t = np.linspace(0, 10, 101) # Tiempo (s), 101 puntos.
r = np.ones(101) # Objetivo normalizado igual a uno.
p = 1-np.exp(-t) # Referencia planificada ilustrativa.
y = 1-np.exp(-t/2) # Salida hipotética, no una medición.
plt.plot(t,r,label="Objetivo") # Dibuja la primera onda.
plt.plot(t,p,label="Plan") # Dibuja la segunda onda.
plt.plot(t,y,label="Salida hipotetica") # Tercera onda ilustrativa.
plt.xlabel("Tiempo (s)") # Nombra el eje horizontal.
plt.ylabel("Posicion normalizada") # Nombra el eje vertical.
plt.title("ACG: demostracion de tres ondas") # Título.
plt.grid(True) # Agrega cuadrícula.
plt.legend() # Identifica cada curva.
plt.savefig("ondas_acg.png") # Guarda el gráfico como PNG.
plt.show() # Abre la ventana si hay entorno gráfico.

Guardar ondas.py; Run. Las dos curvas exponenciales se aproximan a 1; la de constante de tiempo 2 s tarda
más. Sustituir después p e y por datos de simulación o medición registrados; no reutilizar estas curvas como
evidencia física. Si en SteamOS falla la ventana, seguir la solución PyQt6/QtAgg de Bajo Control únicamente
cuando sea compatible; el PNG puede guardarse sin visor.
Primer paso MuJoCo. Instalar el paquete en el entorno aislado según capítulo 32. Crear modelo.xml y pegar
el siguiente MJCF (formato de escena de MuJoCo). Cada comentario explica la línea inmediata; no usar
comentarios dentro de atributos XML.
<!-- Modelo de prueba ACG, no robot definitivo. -->
<mujoco model="acg_prueba">
<!-- Gravedad terrestre y paso de simulacion de 0.01 s. -->
<option timestep="0.01" gravity="0 0 -9.81"/>
<!-- Inicio de los elementos del mundo. -->
<worldbody>
<!-- Suelo horizontal, dimensiones en metros. -->
<geom type="plane" size="2 2 0.1"/>
<!-- Cuerpo libre, centro inicial a 0.5 m del suelo. -->
<body name="pelota" pos="0 0 0.5">
<!-- Permite traslacion y rotacion libres. -->
<freejoint/>
<!-- Esfera de radio 0.05 m y masa 0.1 kg. -->
<geom type="sphere" size="0.05" mass="0.1"/>
</body><!-- Termina cuerpo de la pelota. -->
</worldbody><!-- Termina la escena. -->
</mujoco><!-- Termina el modelo. -->

Crear simulacion_mujoco.py en la misma carpeta. MjModel guarda las propiedades del modelo, MjData su
estado dinámico y mj_step avanza un intervalo físico. qpos contiene las coordenadas generalizadas: para esta
única articulación libre, los primeros tres valores son la posición X,Y,Z.
import mujoco # Importa el motor de simulación.
modelo = mujoco.MjModel.from_xml_path("modelo.xml") # Lee MJCF.
datos = mujoco.MjData(modelo) # Crea el estado de simulación.

for paso in range(200): # Simula 2 segundos a dt=0.01 s.
mujoco.mj_step(modelo,datos) # Avanza la física un paso.
print("Altura final (m):", datos.qpos[2]) # Mide Z simulada.

Esperado. La esfera cae por gravedad y se apoya cerca de z=0,05 m; el contacto numérico puede permitir
una pequeña penetración. Validar el resultado en el equipo antes de incorporar brazos, articulaciones y
sensores. Este ejercicio MuJoCo no pudo ejecutarse en el entorno de elaboración de esta Biblia porque el
paquete no está instalado; no hay captura ni resultado medido. No conecte motores físicos.

## 41 · Etapas siguientes y prompt obligatorio de implementación

*Laboratorio Didáctico*

Etapa

Paso reproducible y condición de avance

8 · Malla y cámara

Primero cilindro virtual de capítulo 37; crear aristas sin relleno, comparar distancias
al mover cámara; después calibrar webcam con patrón conocido, medir error en m.

9 · Navegación SWE

Tres salas virtuales con obstáculos, un evento remoto y mapa simplificado.
Comparar CPU/RAM contra siempre-activo y retorno a región modificada.

10 · Brazo y PID

Importar MJCF o URDF comprobado, listar articulaciones, masas y límites; resolver
cinemática y verificar una referencia de posición antes del contacto.

11 · Redes e híbrido

Definir entradas, salidas, recompensa, límites y semilla. Entrenar política en
simulación, comparar M0/M2 y recuperación con perturbaciones iguales.

12 · Imaginación

Generar puntos de storyboard, convertir a trayectoria, simular, guardar evidencia de
éxito o rechazo.

13 · Personalidad/arte

Dos perfiles, mismos límites; producir gesto y dibujo con trazos editables, medir
error.

14 · SO y hardware

Inventariar repo y permisos, adaptar contratos; verificar Runtime virtual, luego
ensayos físicos supervisados con límites independientes.

15 · Colectivo

Guardar habilidad validada y su versión neutra; probar en un segundo cuerpo antes
de publicar.

Prompt de trabajo para Claude (copiar junto a esta Biblia).
Lee primero Bajo Control y la Biblia ACG completa. Respeta la norma ACG-DOC-01. Quiero aprender y
defender el programa, no solamente recibir código. Usa el vocabulario y los comandos de mi trabajo de
Control Automático cuando sirvan. Para cada etapa, empieza por qué pide y la fórmula con todas las
variables y unidades; resuelve un ejemplo a mano. Después indica el programa, la carpeta, el archivo, las
dependencias y los botones o comandos exactos. Escribe el código completo y comentado línea por línea en
español claro (% en MATLAB, # en Python, // en Rust/C++). Explica cada comando nuevo antes de utilizarlo.
No me entregues pseudocódigo como código real, ni omitas líneas con puntos suspensivos. Conserva las
convenciones de JSON/XML sin introducir comentarios inválidos. Luego explica el montaje de Simulink o
MuJoCo, cómo ejecutar, qué debería salir y qué realmente salió. Si no lo puedes ejecutar, dilo. Guarda
pruebas, CSV, gráficos y capturas reales; no inventes evidencia. Al cerrar, incluye errores, correcciones, qué
cambiar para repetirlo y preguntas de defensa. No pases a hardware ni modifiques el SO sin autorización. Si
existe otra herramienta que simplifica el proceso, explica por qué y enseña su sintaxis. Mantén SWE como
centro y no elimines ningún requisito anterior.
Estado de la edición 0.3. Conserva la arquitectura y añade un método de implementación didáctico
obligatorio. Los scripts Python pequeños de estas etapas pueden ejecutarse independientemente; la
integración completa, MATLAB/Simulink, MuJoCo, entrenamiento neuronal y el SO siguen pendientes de
comprobación. No se presentan mediciones inventadas. Las etapas 8–15 son guías de trabajo, no
implementaciones terminadas; Claude debe desarrollar sus fórmulas y scripts completos con la misma
plantilla antes de avanzar.

## 42 · Evidencia real de los primeros scripts

*Laboratorio Didáctico*

Los siguientes resultados se obtuvieron al ejecutar los scripts Python de esta edición el 1 de diciembre de
2026, en el entorno de elaboración del documento, no en la Steam Deck. Se ejecutaron de manera
independiente. Los datos de entrada son sintéticos y conocidos; no se midió un robot.
Archivo

Resultado observado

swe_min.py

taza comprimido; maquina predictivo; mesa activo. Las comprobaciones assert
pasaron.

distancia.py

5.0 m. Comprobación assert superada.

eventos.py

0 s: pendiente, 120 s restantes; 119 s: pendiente, 1 s restante; 120 s: verificar.

mut.py

X=0.5437355974 m; Y=-0.3139258935 m; Z=0.1682323793 m.

parche.py

(0.0399020400, 0.0027977139, 0.0621243557) m; k=25.0 1/m.

control_pi.py

Salida final 0.9999990586; error 0.0000009414; comprobación de tolerancia
superada.

ondas.py

Se generó PNG usando backend Agg sin ventana interactiva. El gráfico es hipotético.

control_acg.m / Simulink

Pendiente. No se ejecutó MATLAB ni Simulink.

simulacion_mujoco.py

Pendiente. El entorno utilizado no tiene MuJoCo instalado.

Qué entregar en tu computador. Para cada archivo ejecutado, captura código y consola; conserva el PNG
original y registra versión de Python y bibliotecas. Para MATLAB, captura Command Window, gráfica y
diagrama Simulink. Para MuJoCo, guarda el XML, script, salida y una captura del visor si está disponible. Si un
resultado difiere, registra el dato de entrada, el comando, el error y la corrección antes de avanzar. No uses
estas cifras como resultados del SO ni como garantía de rendimiento en hardware.

## 43 · Fichas matemáticas que deben guiar las siguientes etapas

*Laboratorio Didáctico*

Esta tabla amplía la explicación de los capítulos de arquitectura. Los modelos simples no sustituyen la
validación física. Convertir cada ficha a un script comentado y a un experimento de la norma ACG-DOC-01
antes de integrarla.
Fórmula / cálculo

Qué representa y ejemplo

P = suma(w_i*valor_i)

Prioridad adimensional; w_i son pesos, valores entre 0 y 1. Con pesos
0,15/0,25/0,30/0,10/0,10/0,10 y valores 0,8/0,9/0,2/0,4/0,6/0,7, P=0,575. Riesgo
inadmisible obliga a protección independientemente de P.

D = sqrt(dx²+dy²+dz²)

Distancia en m desde cámara o cuerpo (indicar cuál). El color de arista se calcula con
D, no con los colores de la fotografía.

X=(u-cx)*Z/fx; Y=(v-cy)*Z/fy

Retroproyección: u,v,cx,cy,fx,fy en píxeles; Z en m. Con u=420,cx=320,fx=500,Z=1,
X=0,20 m. Profundidad estimada no es medición garantizada.

p_W = T_WB*T_BC*p_C

Transformaciones homogéneas 4×4; p_C=[X,Y,Z,1]. T_BC lleva cámara a cuerpo;
T_WB lleva cuerpo a mundo. No confundir orden ni marcos.

n = (S_u × S_v)/norm(S_u × S_v)

Normal unitaria de un parche; S_u y S_v son derivadas de posición respecto a
coordenadas locales. Para un plano horizontal S=(u,v,0), n=(0,0,1). No normalizar un
vector nulo.

k = abs(f'')/(1+f'^2)^(3/2)

Curvatura de perfil plano en 1/m; f' es pendiente, f'' cambio de pendiente. En línea
recta k=0. No mide tensión del material.

F=m*g; tau=r×F

Fuerza gravitacional N; masa kg y g m/s². Torque Nm por brazo de palanca m. Con
m=1 kg y brazo horizontal de 0,1 m, torque gravitacional=0,981 Nm.

P=tau*omega

Potencia mecánica W; omega rad/s; 1 Nm a 2 rad/s = 2 W. Potencia eléctrica
requiere medir corriente y voltaje y considerar pérdidas.

p_dot=J(q)*q_dot

J es la matriz de derivadas parciales de la posición respecto de las articulaciones; q
en rad o m según articulación. Transformar velocidad cartesiana en movimientos
articulares requiere invertir o resolver el sistema con restricciones.

u_cmd=u_base+alpha*delta_u_NN

Residual neuronal con misma unidad que el mando base; alpha entre 0 y 1. Con 1
Nm, residual 0,2 Nm y alpha=0,5, propuesta=1,1 Nm antes de limitar. No es una
prueba de estabilidad.

T=Ta+(T0-Ta)*exp(-k*t)

Enfriamiento estimado, °C, k en 1/s. En t=0 se obtiene T0; a largo plazo se aproxima
a Ta. Calibrar k y verificar temperatura antes de contacto.

Defensa obligatoria. Para cada ficha, explicar qué se conoce, qué se estima, en qué unidad se calcula, cuándo
deja de ser válida y cómo se verifica con simulación o medición. No sustituir las variables por símbolos
nuevos sin explicar equivalencias. Si la planta o modelo cambia, identificar nuevamente sus parámetros antes
de ajustar las ganancias.

