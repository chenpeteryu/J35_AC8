from pathlib import Path
import bpy,math
from mathutils import Matrix
D=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
def box(x,y,z,l,w,h,bevel=.003):
 bpy.ops.mesh.primitive_cube_add(location=(x,y,z))
 o=bpy.context.object
 o.dimensions=(l,w,h)
 bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 m=o.modifiers.new("edge","BEVEL")
 m.width=bevel
 m.segments=2
 bpy.ops.object.modifier_apply(modifier=m.name)
for y in [0]:
 for x in [-.42,.42]:
    box(x,y,.40,.115,.082,.75)
    box(x,y,.58,.146,.104,.40)
    box(x,y,.08,.15,.11,.09)
 box(0,y,.027,1.54,.117,.024)
 box(0,y,0,1.47,.056,.044)
 for side in [-1,1]:
    box(0,y+side*.034,-.024,1.51,.024,.015)
    for x in [-.59,-.21,.21,.59]:
        box(x,y+side*.033,.001,.04,.027,.038)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12,radius=.012,depth=.008,location=(x,y+side*.047,0),rotation=(math.pi/2,0,0))
 for x in [-.51,.51]:
    box(x,y,-.039,.11,.104,.026)
    for side in [-1,1]:
        box(x,y+side*.05,-.058,.062,.018,.028)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.join()
o=bpy.context.object
o.name='SM_J35_SP_Rails'
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
o.data.materials.append(bpy.data.materials.new('Rail'))
o.data.transform(Matrix.Rotation(math.pi/2,4,"Z"))
bpy.ops.export_scene.fbx(filepath=str(D/(o.name+'.fbx')),use_selection=True,object_types={'MESH'},bake_anim=False,apply_scale_options='FBX_SCALE_ALL',apply_unit_scale=True,axis_forward='-Z',axis_up='Y',mesh_smooth_type='FACE')

