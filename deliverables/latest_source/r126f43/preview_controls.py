from pathlib import Path
import bpy,json,struct,re,sys
from mathutils import Vector,Matrix,Quaternion
S=Path(__file__).resolve().parent
R=S.parents[2]
W=Path(sys.argv[-1])
b=next((W/'verify').rglob('A_PP0021_su57.uexp')).read_bytes()
k=b.index(b'AnimCompress_BitwiseCompressOnly')-4-struct.unpack_from('<i',b,len(b)-24)[0]
bones=json.loads((R/'donor_reference_poses.json').read_text())['S_PP0021_su57']['bones']
names=[x['name'] for x in bones]
mov={v['mesh'][13:]:v for v in json.loads((R/'art/ac8_mesh_exchange/hinge_surfaces.json').read_text())}
bpy.ops.wm.open_mainfile(filepath=str(R/'art/J35_rigid_skin.blend'),load_ui=False)
s=bpy.context.scene
s.frame_set(1)
graph=bpy.context.evaluated_depsgraph_get()
root=Quaternion((0.70710678,-0.70710678,0,0)).to_matrix().to_4x4()
basis=Matrix.Diagonal((1,-1,1,1))@root
count=0
for ob in list(s.objects):
 if ob.type!='MESH':continue
 ob.hide_render=True
 if re.match('gear_|wheel_|adapter_|aero_|apu_|bomb_pylon|gdj_|pl8_|rocket_|flare|jet_flame',ob.name):continue
 mesh=bpy.data.meshes.new_from_object(ob.evaluated_get(graph))
 for j,frame in enumerate([50,0]):
  a=bpy.data.objects.new('rig_'+ob.name,mesh)
  s.collection.objects.link(a)
  a.color=(.21,.31,.43,1)
  mat=ob.matrix_world.copy()
  if ob.name in mov:
   count+=1
   v=mov[ob.name]; i=names.index(v['bone'])
   t,n,q,m=struct.unpack_from('<4i',b,k-1344+i*16)
   x,y,z,w=struct.unpack_from('<4f',b,k+q+frame*16)
   turn=Quaternion((w,x,y,z))@Quaternion(v['bone_rest']).inverted()
   pivot=Vector(struct.unpack_from('<3f',b,k+t+12*(frame if n>1 else 0)))/100
   mat=basis@Matrix.Translation(pivot)@turn.to_matrix().to_4x4()@Matrix.Translation(-pivot)@basis.inverted()@mat
   a.color=(.04,.76,.85,1) if not j else (1,.38,.05,1)
  a.matrix_world=Matrix.Translation((0,6.7-13.4*j,0))@mat
assert count==16,count
bpy.ops.object.camera_add(location=(-22,0,18))
cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=27;s.camera=cam
s.render.engine='BLENDER_WORKBENCH'
h=s.display.shading
h.light='STUDIO';h.color_type='OBJECT';h.show_cavity=True;h.show_shadows=True;h.background_type='WORLD'
s.world.color=(.025,.04,.06)
s.render.resolution_x=2200;s.render.resolution_y=1120;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.filepath=str(S/'F43R-geometry.png')
bpy.ops.render.render(write_still=True)
