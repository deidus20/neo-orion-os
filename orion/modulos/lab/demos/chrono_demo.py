"""Demo de Project Chrono: un péndulo con una caja que cae, en la ventana de Chrono (Irrlicht)."""
import pychrono as chrono
import pychrono.irrlicht as irr
sis = chrono.ChSystemNSC()
sis.SetGravitationalAcceleration(chrono.ChVector3d(0, -9.81, 0))
piso = chrono.ChBodyEasyBox(4, 0.2, 4, 1000, True, True); piso.SetFixed(True); piso.SetPos(chrono.ChVector3d(0, -1, 0)); sis.Add(piso)
caja = chrono.ChBodyEasyBox(0.4, 0.4, 0.4, 500, True, True); caja.SetPos(chrono.ChVector3d(0.3, 2, 0)); sis.Add(caja)
vis = irr.ChVisualSystemIrrlicht(); vis.AttachSystem(sis); vis.SetWindowSize(1000, 700); vis.SetWindowTitle("Neo Orión · Chrono")
vis.Initialize(); vis.AddSkyBox(); vis.AddCamera(chrono.ChVector3d(0, 1, -4)); vis.AddTypicalLights()
while vis.Run():
    vis.BeginScene(); vis.Render(); vis.EndScene(); sis.DoStepDynamics(1 / 240)
