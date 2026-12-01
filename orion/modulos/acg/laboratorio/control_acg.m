clear; clc; close all; % Limpia variables, consola y figuras.
s = tf('s');           % Crea la variable de Laplace.
Ga = 1;                % Actuador ideal de este ejemplo.
Gp = 1/(2*s+1);        % Planta de primer orden: tau = 2 s.
H = 1;                 % Sensor ideal, ganancia unitaria.
Kp = 2;                % Ganancia proporcional de ejemplo.
Ki = 1;                % Ganancia integral de ejemplo.
Kd = 0.2;              % Ganancia derivativa de ejemplo.
Tf = 0.05;             % Constante del filtro derivativo (s).
CP = pid(Kp);          % Control proporcional.
CPI = pid(Kp,Ki);      % Control proporcional-integral.
CPID = pid(Kp,Ki,Kd,Tf); % PID con derivada filtrada.
TP = feedback(CP*Ga*Gp,H); % Lazo cerrado P.
TPI = feedback(CPI*Ga*Gp,H); % Lazo cerrado PI.
TPID = feedback(CPID*Ga*Gp,H); % Lazo cerrado PID.
figure; step(TP,TPI,TPID,20); grid on; % Grafica 20 segundos.
title('ACG: control P, PI y PID'); % Nombre de la figura.
ylabel('Salida normalizada'); % Unidad de la salida.
legend('P','PI','PID'); % Identifica las tres curvas.
ess = 1-dcgain(TP)     % Error estacionario del control P.
stepinfo(TPID)         % Sobreimpulso y establecimiento del PID.
pole(TPID)             % Polos del lazo PID para analizar estabilidad.
