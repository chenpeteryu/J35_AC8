from pathlib import Path
import bpy
from mathutils import Vector
root=Path("E:/AceCombat Programs/J35_AC8")
art=root/"cache/r126f5/art"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(art/"pl_10_missile.gltf"))
mesh, = [obj for obj in bpy.context.scene.objects if obj.type=="MESH"]
image=bpy.data.images.load(str(art/"T_PL10_D.png"))
for material in mesh.data.materials:
    nodes=material.node_tree.nodes
    principled=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    sample=nodes.new("ShaderNodeTexImage")
    sample.image=image
    material.node_tree.links.new(sample.outputs["Color"],principled.inputs["Base Color"])
    nodes.active=sample
def aim(obj,location,target):
    obj.location=location
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.world=bpy.data.worlds.new("Backdrop")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.17,0.2,0.26,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.6
for location,power,size in [((0,-3,4),500,4),((1,2,2),230,3)]:
    light=bpy.data.lights.new("Area","AREA")
    light.energy=power
    light.shape="DISK"
    light.size=size
    obj=bpy.data.objects.new("Area",light)
    scene.collection.objects.link(obj)
    aim(obj,location,(0,0,0))
camera=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera=camera
camera.data.type="ORTHO"
camera.data.ortho_scale=3.65
aim(camera,(1.3,-5,2.5),(0,0,0))
scene.render.resolution_x=1200
scene.render.resolution_y=480
scene.render.resolution_percentage=100
out=root/"deliverables/VisualAcceptance/PL10/J35-r126F5-Endfield.png"
out.parent.mkdir(exist_ok=True,parents=True)
scene.render.filepath=str(out)
bpy.ops.render.render(write_still=True)
