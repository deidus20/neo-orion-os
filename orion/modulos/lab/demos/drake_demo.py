"""Demo de Drake: un péndulo doble simulado y visto en el navegador (MeshCat)."""
from pydrake.all import (AddMultibodyPlantSceneGraph, DiagramBuilder, MeshcatVisualizer, Parser, Simulator, StartMeshcat)
URDF = """<robot name="pendulo"><link name="base"/>
<link name="a"><inertial><origin xyz="0 0 -0.5"/><mass value="1"/><inertia ixx="0.01" iyy="0.01" izz="0.01" ixy="0" ixz="0" iyz="0"/></inertial>
<visual><origin xyz="0 0 -0.25"/><geometry><cylinder radius="0.03" length="0.5"/></geometry></visual></link>
<link name="b"><inertial><origin xyz="0 0 -0.5"/><mass value="1"/><inertia ixx="0.01" iyy="0.01" izz="0.01" ixy="0" ixz="0" iyz="0"/></inertial>
<visual><origin xyz="0 0 -0.25"/><geometry><cylinder radius="0.03" length="0.5"/></geometry></visual></link>
<joint name="j1" type="revolute"><parent link="base"/><child link="a"/><axis xyz="0 1 0"/></joint>
<joint name="j2" type="revolute"><parent link="a"/><child link="b"/><origin xyz="0 0 -0.5"/><axis xyz="0 1 0"/></joint></robot>"""
meshcat = StartMeshcat()
b = DiagramBuilder()
planta, escena = AddMultibodyPlantSceneGraph(b, time_step=0.0)
Parser(planta).AddModelsFromString(URDF, "urdf")
planta.WeldFrames(planta.world_frame(), planta.GetFrameByName("base"))
planta.Finalize()
MeshcatVisualizer.AddToBuilder(b, escena, meshcat)
d = b.Build()
sim = Simulator(d)
ctx = planta.GetMyMutableContextFromRoot(sim.get_mutable_context())
planta.SetPositions(ctx, [1.2, 0.5])
sim.set_target_realtime_rate(1.0)
print("Míralo en:", meshcat.web_url())
__import__("webbrowser").open(meshcat.web_url())
sim.AdvanceTo(60.0)
