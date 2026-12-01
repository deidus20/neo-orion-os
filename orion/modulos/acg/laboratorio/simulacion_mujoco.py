import mujoco # Importa el motor de simulación.
modelo = mujoco.MjModel.from_xml_path("modelo.xml") # Lee MJCF.
datos = mujoco.MjData(modelo) # Crea el estado de simulación.
for paso in range(200): # Simula 2 segundos a dt=0.01 s.
    mujoco.mj_step(modelo,datos) # Avanza la física un paso.
print("Altura final (m):", datos.qpos[2]) # Mide Z simulada.
