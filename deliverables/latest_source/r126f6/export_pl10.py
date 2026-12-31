import bpy
from pathlib import Path
from math import pi

art = Path("E:/AceCombat Programs/J35_AC8/cache/r126f6/art")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(art / "pl_10_missile.gltf"))
mesh, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
assert max(mesh.dimensions) > 3
mesh.name = "SM_PL10"
colors = mesh.data.color_attributes.new(name="SeekerMask", type="BYTE_COLOR", domain="CORNER")
glass, = [i for i,m in enumerate(mesh.data.materials) if "dynamic_glass_chrome" in m.name]
for face in mesh.data.polygons:
    mask = float(face.material_index == glass)
    for index in face.loop_indices:
        colors.data[index].color = (mask, mask, mask, 1.0)
mesh.data.color_attributes.active_color = colors
# glTF +X is the nose (the glass primitive occupies the positive end).
# Match the established FBX front-axis conversion for this weapon.
mesh.rotation_euler.rotate_axis("Z", pi / 2)
bpy.context.view_layer.objects.active = mesh
mesh.select_set(True)
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.export_scene.fbx(filepath=str(art/"SM_PL10.fbx"), use_selection=True,
    object_types={"MESH"}, bake_anim=False, apply_scale_options="FBX_SCALE_ALL",
    apply_unit_scale=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE")
