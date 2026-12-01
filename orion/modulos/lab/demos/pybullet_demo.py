"""Demo de PyBullet: un robot R2D2 y un brazo KUKA cayendo sobre el piso, con la ventana de PyBullet."""
import time
import pybullet as p
import pybullet_data
p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.setGravity(0, 0, -9.81)
p.loadURDF("plane.urdf")
p.loadURDF("r2d2.urdf", [0, 0, 1])
brazo = p.loadURDF("kuka_iiwa/model.urdf", [1, 0, 0], useFixedBase=True)
t = 0
while p.isConnected():
    for j in range(p.getNumJoints(brazo)):
        p.setJointMotorControl2(brazo, j, p.POSITION_CONTROL, targetPosition=0.6 * __import__("math").sin(t + j))
    p.stepSimulation(); time.sleep(1 / 240); t += 1 / 240
