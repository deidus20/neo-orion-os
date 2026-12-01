%% etapa2a4_lazo.m — Etapas 2 a 4: Kcr, Ziegler-Nichols, comparar P/PI/PID, pidtune y JSON para Python   % qué hace
clear; clc; close all;                                     % limpia todo
s = tf('s');                                               % variable de Laplace
Ga = {ga_k}/({ga_tau}*s + 1);                              % actuador                                              <-- CAMBIAR
Gp = {gp_k}/({gp_tau}*s + 1);                              % planta                                                <-- CAMBIAR
H  = {h_k}/({h_tau}*s + 1);                                % sensor                                                <-- CAMBIAR
Pmax = {pmax}; salto = {salto};                            % potencia máxima y salto de referencia                <-- CAMBIAR
%% Paso 1 · Kcr y Pcr
[Kcr, ~, wcr] = margin(Ga*Gp*H);                           % ganancia crítica y frecuencia donde oscila
Pcr = 2*pi/wcr;                                            % período de la oscilación sostenida
fprintf('Kcr = %.2f   Pcr = %.2f s\n', Kcr, Pcr);          % muestra el resultado
%% Paso 2 · Ziegler-Nichols
C_P   = pid(0.50*Kcr);                                     % P:   Kp = 0,5·Kcr
C_PI  = pid(0.45*Kcr, 0.45*Kcr/(Pcr/1.2));                 % PI:  Kp = 0,45·Kcr, Ti = Pcr/1,2
C_PID = pid(0.60*Kcr, 0.60*Kcr/(Pcr/2), 0.60*Kcr*(Pcr/8))  % PID: Kp = 0,6·Kcr, Ti = Pcr/2, Td = Pcr/8
%% Paso 3 · comparar P, PI y PID
t = (0:0.1:{t_fin})';                                      % vector de tiempo
T = {feedback(C_P*Ga*Gp, H), feedback(C_PI*Ga*Gp, H), feedback(C_PID*Ga*Gp, H)};   % los tres lazos cerrados
figure; hold on                                            % una figura para los tres
for k = 1:3                                                % recorre P, PI y PID
    plot(t, {t_amb} + salto*step(T{k}, t), 'LineWidth', 1.3);   % dibuja la respuesta sobre el ambiente
    i = stepinfo(salto*T{k});                            % Mp y ts
    fprintf('Mp = %.1f %%   ts = %.1f s   ess = %.3f\n', i.Overshoot, i.SettlingTime, salto*(1-dcgain(T{k})));   % consola
end                                                        % fin del ciclo
grid on; xlabel('Tiempo (s)'); ylabel('Salida ({unidad})'); legend('P','PI','PID');   % ejes y leyenda
writematrix([t, salto*step(T{3}, t) + {t_amb}], '../respuesta_matlab.csv');   % curva PID para comparar en Python
%% Paso 4 · pidtune
C_t = pidtune(Ga*Gp*H, 'PID')                              % sintonía automática de MATLAB
%% Paso 5 · variables para Simulink
Kp = C_PID.Kp; Ki = C_PID.Ki; Kd = C_PID.Kd;               % quedan en el Workspace para los bloques
%% Paso 6 · JSON para Python
datos = jsondecode(fileread('../ganancias.json'));         % parte del JSON del proyecto (trae "libre")
datos.Pmax = Pmax;                                         % potencia máxima
datos.zn = struct('Kp', C_PID.Kp, 'Ki', C_PID.Ki, 'Kd', C_PID.Kd);        % ganancias ZN
datos.pidtune = struct('Kp', C_t.Kp, 'Ki', C_t.Ki, 'Kd', C_t.Kd);         % ganancias pidtune
fid = fopen('../ganancias.json', 'w');                     % abre el archivo
fprintf(fid, '%s', jsonencode(datos, 'PrettyPrint', true)); % escribe el JSON ordenado
fclose(fid);                                               % lo cierra
