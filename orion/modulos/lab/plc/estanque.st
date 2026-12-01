(* Neo Orión · laboratorio · ejemplo para la planta virtual «estanque» (OpenPLC, ST).
   Llena con la bomba entre los sensores de nivel (histéresis), deja la válvula de vaciado al 40 % y da alarma
   si hay rebalse o salta el térmico de la bomba. *)
PROGRAM estanque
  VAR
    nivel_bajo     AT %IX100.0 : BOOL;
    nivel_alto     AT %IX100.1 : BOOL;
    rebalse        AT %IX100.2 : BOOL;
    termico_ok     AT %IX100.3 : BOOL;
    bomba          AT %QX100.0 : BOOL;
    valvula        AT %QX100.1 : BOOL;
    alarma         AT %QX100.2 : BOOL;
    nivel_mm       AT %IW100   : INT;
    apertura_pct   AT %QW100   : INT;
    llenando : BOOL;
  END_VAR
  IF NOT nivel_bajo THEN llenando := TRUE; END_IF;
  IF nivel_alto THEN llenando := FALSE; END_IF;
  bomba := llenando AND termico_ok AND NOT rebalse;
  valvula := TRUE;
  apertura_pct := 40;
  alarma := rebalse OR NOT termico_ok;
END_PROGRAM

CONFIGURATION Config0
  RESOURCE Res0 ON PLC
    TASK tarea(INTERVAL := T#50ms, PRIORITY := 0);
    PROGRAM instancia WITH tarea : estanque;
  END_RESOURCE
END_CONFIGURATION
