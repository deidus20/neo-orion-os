%% etapa1_identificar.m — Etapa 1: identificar la planta con la regla del 63,2 %   % qué hace este script
clear; clc; close all;                                     % limpia variables, consola y figuras
datos = readmatrix('escalon.csv');                         % lee el CSV del escalón (columna 1 tiempo, 2 salida)  <-- CAMBIAR
t = datos(:,1); y = datos(:,2);                            % separa tiempo y salida
du = 1;                                                    % tamaño del escalón de entrada                        <-- CAMBIAR
yf = mean(y(end-9:end));                                   % valor final: promedio de los últimos 10 datos
i0 = find(y > 0, 1);                                       % primer dato que se mueve
theta = t(max(i0-1,1));                                    % retardo θ: el instante anterior a moverse
K = yf/du;                                                 % ganancia K = Δsalida/Δentrada
tau = t(find(y >= 0.632*yf, 1)) - theta;                   % τ: tiempo al 63,2 % menos el retardo
s = tf('s');                                               % variable de Laplace
G = K*exp(-theta*s)/(tau*s + 1)                            % el modelo identificado
ym = step(du*G, t);                                        % curva del modelo en los mismos tiempos
fprintf('K = %.4f  tau = %.2f s  theta = %.2f s  error max = %.2f %%\n', K, tau, theta, 100*max(abs(y-ym))/yf);   % resultado
plot(t, y, '.', t, ym, 'LineWidth', 1.3); grid on;          % datos vs modelo
xlabel('Tiempo (s)'); ylabel('Salida'); legend('Datos','Modelo');   % ejes y leyenda
