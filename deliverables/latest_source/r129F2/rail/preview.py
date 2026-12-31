import bpy,math,json
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(Path('E:/AceCombat Programs/J35_AC8/parallel_development/F36-H1/04_Mounts/deliverables')/'input/J35-BayCycle-Preview.blend'),load_ui=False)
s=bpy.context.scene
for o in list(s.objects):
 if o.name.startswith(('Loaded ','Launched ','Stowed ','Rack ')):bpy.data.objects.remove(o,do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.import_scene.fbx(filepath=str(D/'SM_J35_SP_Rails.fbx'))
rail,=bpy.context.selected_objects
rail.color=(.89,.51,.13,1)
s.frame_set(31)
bpy.ops.object.camera_add(location=(1.1,-4,-2.35))
c=bpy.context.object
s.camera=c
c.rotation_euler=(Vector((.2314,0,-.39))-c.location).to_track_quat('-Z','Y').to_euler()
c.data.type='ORTHO'
c.data.ortho_scale=3.2
s.render.engine='BLENDER_WORKBENCH'
s.display.shading.color_type='OBJECT'
s.display.shading.show_cavity=True
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1000,600,100
s.render.use_stamp=False
s.render.filepath=str(D/'rails.png')
bpy.ops.render.render(write_still=True)

A=Path(r'E:/AceCombat Programs/J35_AC8/parallel_development/F36-H1/04_Mounts/deliverables')
poses=json.loads((A/'poses.json').read_text())
rail.hide_render=True
for k in poses:
 objrail=rail.copy()
 bpy.context.collection.objects.link(objrail)
 objrail.hide_render=False
 bpy.ops.object.select_all(action='DESELECT')
 bpy.ops.import_scene.fbx(filepath=str(A/'SM_PL10.fbx'))
 obj,=bpy.context.selected_objects
 p=poses[k]['poses'][6]
 x,y,z=p['cm']
 obj.matrix_world=Matrix.Translation((x/100,-y/100,(z+10)/100))@Matrix(p['matrix']).to_4x4()
 objrail.matrix_world=Matrix.Translation((x/100,-y/100,(z+22)/100))@Matrix.Rotation(-math.pi/2,4,'Z')
 obj.color=(.33,.49,.61,1)
c.data.ortho_scale=4.4
s.render.filepath=str(D/'loaded.png')
bpy.ops.render.render(write_still=True)

