from pathlib import Path
import bpy
root=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(root/'input/XSWL_ElectricBeam.blend'),load_ui=False)
s=bpy.context.scene
s.render.engine='CYCLES'
s.cycles.samples=4
s.render.resolution_percentage=60
s.render.image_settings.file_format='PNG'
(root/'work').mkdir(exist_ok=True)
for n in ['side','oblique','rolled']:
 s.camera=bpy.data.objects[n]
 s.render.filepath=str(root/'work'/(n+'.png'))
 bpy.ops.render.render(write_still=True)
