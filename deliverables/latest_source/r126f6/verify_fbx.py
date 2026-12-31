import bpy
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(Path("J35_AC8/cache/r126f6/art/SM_PL10.fbx").resolve()))
obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
attr = obj.data.color_attributes.active_color
assert attr and attr.domain == "CORNER"
materials = {}
for face in obj.data.polygons:
    name = obj.data.materials[face.material_index].name
    target = 1 if "glass_chrome" in name else 0
    assert all(abs(attr.data[i].color[0] - target) < 0.01 for i in face.loop_indices)
    materials[name] = target
assert set(materials.values()) == {0,1}
print(materials)
