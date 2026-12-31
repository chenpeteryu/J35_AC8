"""Render the PL10 asset against the J-35 native MSL rack positions."""
import json
from pathlib import Path

import bpy
from math import pi
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[3]/"parallel_development/F36-H1/04_Mounts/deliverables"
paths = json.loads((root / "input/j35_bay_donor_travel.json").read_text())
out = Path(__file__).resolve().parents[2]/"archive/r129F4"
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root / "input/J35-BayCycle-Preview.blend"), load_ui=False)
scene = bpy.context.scene
objects = set(scene.objects)
bpy.ops.import_scene.fbx(filepath=str(root / "SM_PL10.fbx"))
missile, = [obj for obj in scene.objects if obj not in objects and obj.type == "MESH"]
for obj in objects:
    if obj.name.startswith(("Loaded ", "Launched ", "Stowed ")):
        bpy.data.objects.remove(obj, do_unlink=True)
missile.matrix_world = Matrix.Rotation(-pi/2, 4, "Z") @ missile.matrix_world
missile.color = (0.95, 0.64, 0.21, 1)
other = missile.copy()
scene.collection.objects.link(other)
camera_data = bpy.data.cameras.new("PL10 underside")
camera = bpy.data.objects.new("PL10 underside", camera_data)
scene.collection.objects.link(camera)
camera.location = (3.5, -4.0, -6.8)
camera.rotation_euler = (Vector((0.1, 0, -0.8)) - camera.location).to_track_quat("-Z", "Y").to_euler()
camera_data.type = "ORTHO"
camera_data.ortho_scale = 7.9
scene.camera = camera
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "OBJECT"
scene.display.shading.show_cavity = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 720
scene.render.resolution_percentage = 100
scene.render.use_stamp = False
from mathutils.bvhtree import BVHTree
poses=json.loads((root/"poses.json").read_text())
basis=Matrix.Identity(4)
def bvh(o):
 m=o.data
 return BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[p.vertices[:] for p in m.polygons])
report={}

rounds=[missile,other]
for i in range(2):
 o=missile.copy()
 scene.collection.objects.link(o)
 rounds.append(o)
import re
from mathutils import Quaternion
samples=(root/"input/stock_rack_samples.log").read_text()
for frame in (1,31):
 scene.frame_set(frame)
 targets={o.name:bvh(o) for o in scene.objects if o.type=="MESH" and o not in rounds and not o.hide_render and not o.name.startswith("Rack ")}
 for step in [22]:
    trees=[]
    hits=[]
    for i,o in enumerate(rounds):
        pose=poses["SOC_Msl_0"+str(i%2+1)]["poses"][0 if frame==1 else 6]
        rows=re.findall("BN_MissileCover_"+str(18-i%2)+r"=\(([^)]*)\)\(([^)]*)\)",samples)
        def bone(j):
            a,b=rows[j]
            q=list(map(float,b.split(",")))
            return Vector(map(float,a.split(","))),Quaternion([q[3],*q[:3]]).normalized()
        origin,r=bone(0)
        local=r.inverted()@(Vector((23.14+(step if i>=2 else 0),(1 if i%2 else -1)*(23 if i<2 else 58.5),-58))-origin)
        print("SOCKET",i,tuple(local))
        origin,r=bone(0 if frame==1 else 6)
        x,y,z=origin+r@local
        o.matrix_world=Matrix.Translation((x/100,-y/100,z/100))@Matrix(pose["matrix"]).to_4x4()
        bpy.context.view_layer.update()
        tree=bvh(o)
        hits.append([k for k,t in targets.items() if tree.overlap(t)]+["other" for t in trees if tree.overlap(t)])
        trees.append(tree)
    print("FIT",frame,step,hits)

    assert not any(hits)
    if frame==1:
        for obj in scene.objects:
            if obj.type=="MESH" and obj not in rounds: obj.hide_render=True
        camera.location=(.34,0,-6)
        camera.rotation_euler=(0,pi,0)
        camera_data.ortho_scale=4
        scene.render.filepath=str(out/"row.png")
        bpy.ops.render.render(write_still=True)
        for obj in scene.objects:
            if obj.name in targets:obj.hide_render=False
