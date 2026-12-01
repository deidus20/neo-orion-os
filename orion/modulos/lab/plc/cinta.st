(* Neo Orión · laboratorio · programa de ejemplo para la planta virtual «cinta» (OpenPLC, IEC 61131-3 ST).
   Esclavo Modbus en 127.0.0.1:5020 → OpenPLC asigna %IX100.x (entradas), %QX100.x (bobinas), %IW100.. y %QW100..
   Lógica: la cinta corre; cuando una caja llega al empujador se para, empuja, espera a que el empujador salga del todo
   y vuelve. Parada de emergencia corta todo. *)
PROGRAM cinta
  VAR
    sensor_entrada   AT %IX100.0 : BOOL;
    sensor_empujador AT %IX100.1 : BOOL;
    empujador_afuera AT %IX100.2 : BOOL;
    parada_ok        AT %IX100.3 : BOOL;
    motor            AT %QX100.0 : BOOL;
    empujador        AT %QX100.1 : BOOL;
    luz_verde        AT %QX100.2 : BOOL;
    luz_roja         AT %QX100.3 : BOOL;
    velocidad        AT %QW100   : INT := 100;
    empujando : BOOL;
  END_VAR
  IF sensor_empujador AND NOT empujando THEN
    empujando := TRUE;
  END_IF;
  IF empujador_afuera THEN
    empujando := FALSE;
  END_IF;
  empujador := empujando AND parada_ok;
  motor := parada_ok AND NOT empujando AND NOT sensor_empujador;
  luz_verde := motor;
  luz_roja := NOT parada_ok;
END_PROGRAM

CONFIGURATION Config0
  RESOURCE Res0 ON PLC
    TASK tarea(INTERVAL := T#20ms, PRIORITY := 0);
    PROGRAM instancia WITH tarea : cinta;
  END_RESOURCE
END_CONFIGURATION
