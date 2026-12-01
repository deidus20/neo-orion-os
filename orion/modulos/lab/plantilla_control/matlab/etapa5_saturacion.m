%% etapa5_saturacion.m — Etapa 5: el actuador satura (0..Pmax); sin anti-windup vs clamping   % qué hace
% Requiere haber corrido etapa2a4_lazo.m (deja Kp, Ki, Kd, Pmax en el Workspace).          % antes de esto
% Modelo Simulink sugerido: Step → Sum → PID(Kp,Ki,Kd, límites 0..Pmax, anti-windup) → Ga → Gp → H (realimenta).   % qué armar
% En el bloque PID: pestaña "Output saturation" → Upper = Pmax, Lower = 0; "Anti-windup method" = none / clamping.  % dónde se cambia
modelo = 'lazo_saturado';                                  % nombre del .slx                                       <-- CAMBIAR
for metodo = ["none", "clamping"]                          % prueba los dos métodos
    set_param([modelo '/PID Controller'], 'AntiWindupMode', metodo);   % cambia el anti-windup del bloque
    r = sim(modelo);                                       % simula
    y = r.yout{1}.Values;                                % salida registrada (To Workspace / Outport)
    i = stepinfo(y.Data, y.Time);                          % Mp y ts
    fprintf('%-9s Mp = %.1f %%   ts = %.1f s\n', metodo, i.Overshoot, i.SettlingTime);   % consola
end                                                        % fin del ciclo
