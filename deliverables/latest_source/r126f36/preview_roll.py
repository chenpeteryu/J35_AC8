import bpy,math
from mathutils import Vector
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(Path('art/pl10_integration/SM_PL10.fbx').resolve()))
scene=bpy.context.scene
obs=[o for o in scene.objects if o.type=='MESH']
pts=[o.matrix_world@v.co for o in obs for v in o.data.vertices]
lo=Vector(map(min,zip(*pts))); hi=Vector(map(max,zip(*pts)))
print('bounds',lo,hi)
axis=max(range(3),key=lambda i:(hi-lo)[i])
direction=Vector([int(i==axis) for i in range(3)])
w=max((hi-lo)[i] for i in range(3) if i!=axis)
center=(lo+hi)/2
from mathutils import Matrix
for o in obs:
 m=Matrix.Translation(-center)@o.matrix_world
 o.matrix_world=Matrix.Translation((-w*.77,0,0))@m
 c=o.copy();scene.collection.objects.link(c)
 c.matrix_world=Matrix.Translation((w*.77,0,0))@Matrix.Rotation(math.pi/4,4,direction)@m
bpy.ops.object.camera_add(location=-direction*(hi-lo).length*2)
cam=bpy.context.object;scene.camera=cam
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=w*3.35;cam.data.clip_start=.001;cam.data.clip_end=100000
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='SINGLE'
scene.display.shading.show_cavity=True
scene.display.shading.show_object_outline=True
scene.render.resolution_x=900;scene.render.resolution_y=430;scene.render.resolution_percentage=100
scene.render.filepath=str(Path('deliverables/latest_source/r126f34/PL10-roll.png').resolve())
bpy.ops.render.render(write_still=True)

