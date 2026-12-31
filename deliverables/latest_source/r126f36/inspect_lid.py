from pathlib import Path
import bpy,math,json,csv
d=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
bpy.ops.import_scene.fbx(filepath=str(d/'SK_J35_CanopyLid.fbx'),use_anim=True)
a,=[o for o in s.objects if o.type=='ARMATURE']
m,=[o for o in s.objects if o.type=='MESH']
first,last=a.animation_data.action.frame_range
assert abs(last-first-100)<.01
data=[]
with (d/'frames.csv').open('w',newline='') as f:
 w=csv.writer(f)
 w.writerow(['frame','seconds','degrees','delta','max_vertex_step'])
 for i in range(201):
  s.frame_set(int(first)+i//2,subframe=(i%2)*.5)
  b=a.pose.bones[1].matrix.to_quaternion()
  if not i: start=b.copy()
  angle=math.degrees(start.rotation_difference(b).angle)
  angle=min(angle,360-angle)
  obj=m.evaluated_get(bpy.context.evaluated_depsgraph_get())
  mat=obj.matrix_world
  pts=[mat@v.co for v in obj.data.vertices]
  if not i: prev=pts; old=0; print('bounds',[(min(t),max(t)) for t in zip(*pts)])
  w.writerow([i,i/60,angle,angle-old,max((x-y).length for x,y in zip(prev,pts))])
  if i in [0,40,80,120,150,160,170,180,190,198,199,200]:
   data.append([i,angle,[list(v) for v in pts],[list(t.vertices) for t in obj.data.loop_triangles]])
  prev=pts;old=angle
(d/'projection.json').write_text(json.dumps(data))
