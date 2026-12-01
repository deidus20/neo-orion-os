(* Neo Orión · laboratorio · ejemplo para la planta virtual «brazo» (OpenPLC, ST).
   Secuencia: ir a la mesa → cerrar pinza → ir a la caja de salida (base 90°) → abrir → volver. *)
PROGRAM brazo
  VAR
    en_posicion   AT %IX100.0 : BOOL;
    pieza_pinza   AT %IX100.1 : BOOL;
    pieza_mesa    AT %IX100.2 : BOOL;
    habilitar     AT %QX100.0 : BOOL;
    cerrar_pinza  AT %QX100.1 : BOOL;
    q1_act AT %IW100 : INT;
    q2_act AT %IW101 : INT;
    q3_act AT %IW102 : INT;
    q1 AT %QW100 : INT;
    q2 AT %QW101 : INT;
    q3 AT %QW102 : INT;
    vel AT %QW103 : INT := 60;
    paso : INT := 0;
    llego : BOOL;
  END_VAR
  (* «en_posicion» puede seguir en TRUE un ciclo después de cambiar la consigna: se confirma con la posición medida *)
  llego := en_posicion AND ABS(q1_act - q1) < 5 AND ABS(q2_act - q2) < 5 AND ABS(q3_act - q3) < 5;
  habilitar := TRUE;
  CASE paso OF
    0: q1 := 0;   q2 := -450; q3 := 900; IF llego AND pieza_mesa THEN paso := 1; END_IF;
    1: cerrar_pinza := TRUE;              IF pieza_pinza THEN paso := 2; END_IF;
    2: q1 := 900; q2 := -200; q3 := 600; IF llego THEN paso := 3; END_IF;
    3: cerrar_pinza := FALSE;             IF NOT pieza_pinza THEN paso := 4; END_IF;
    4: q1 := 0;   q2 := 0;    q3 := 0;   IF llego THEN paso := 0; END_IF;
  END_CASE;
END_PROGRAM

CONFIGURATION Config0
  RESOURCE Res0 ON PLC
    TASK tarea(INTERVAL := T#50ms, PRIORITY := 0);
    PROGRAM instancia WITH tarea : brazo;
  END_RESOURCE
END_CONFIGURATION
