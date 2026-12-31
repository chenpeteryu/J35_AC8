"""Build and round-trip the J-35 bay or landing-gear source clip."""
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix


out_dir = Path(__file__).resolve().parent
selector = r"blister"
expected_parts = 1
end_frame = 101
asset_name = "SK_J35_CanopyLid"
bone_prefix = "Canopy_"
unit_scale = 100
bpy.ops.wm.open_mainfile(filepath=str(out_dir / "J35-Canopy-r126F25.blend"), load_ui=False)
scene = bpy.context.scene
# Bake centimetres into geometry, bone heads and translation tracks.
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
scene.frame_set(1)
sources = [obj for obj in scene.objects if obj.type == "MESH" and re.fullmatch(selector, obj.name)]
assert len(sources) == expected_parts
rest = {obj.name: obj.matrix_world.copy() for obj in sources}
scene.frame_set(end_frame)
source_angles = {
    obj.name: (obj.matrix_world @ rest[obj.name].inverted()).to_quaternion().angle
    for obj in sources
}
scene.frame_set(1)
rig = bpy.data.objects.new("Armature", bpy.data.armatures.new("J35_Canopy"))
scene.collection.objects.link(rig)
bpy.ops.object.select_all(action="DESELECT")
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
base = rig.data.edit_bones.new("CanopyRoot")
base.tail.y = 0.1
for source in sources:
    bone = rig.data.edit_bones.new(bone_prefix + source.name)
    bone.head = rest[source.name].translation * unit_scale
    bone.tail = bone.head.copy()
    bone.tail.y += 0.1
    bone.parent = base
bpy.ops.object.mode_set(mode="OBJECT")
objects = []
for source in sources:
    data = source.data.copy()
    data.transform(Matrix.Diagonal((unit_scale, unit_scale, unit_scale, 1)) @ rest[source.name])
    obj = bpy.data.objects.new("Canopy_" + source.name, data)
    scene.collection.objects.link(obj)
    obj.parent = rig
    group = obj.vertex_groups.new(name=bone_prefix + source.name)
    group.add(list(range(len(data.vertices))), 1.0, "REPLACE")
    obj.modifiers.new("Canopy rigid skin", "ARMATURE").object = rig
    objects.append(obj)
for frame in range(1, end_frame + 1):
    scene.frame_set(frame)
    for source in sources:
        pose = rig.pose.bones[bone_prefix + source.name]
        reference = pose.bone.matrix_local
        delta = source.matrix_world @ rest[source.name].inverted()
        delta.translation *= unit_scale
        pose.matrix_basis = reference.inverted() @ delta @ reference
        for prop in ("location", "rotation_quaternion", "scale"):
            pose.keyframe_insert(data_path=prop, frame=frame)
rig.animation_data.action.name = "J35_Canopy_Close"
scene.frame_start, scene.frame_end = 1, end_frame
scene.frame_set(1)
# Match the existing body FBX import convention.
rig.matrix_world = Matrix.Rotation(-1.5707963267948966, 4, "Z")
for obj in objects:
    obj.select_set(True)
out = out_dir / (asset_name + ".fbx")
bpy.ops.export_scene.fbx(filepath=str(out), use_selection=True, object_types={"ARMATURE", "MESH"},
                         add_leaf_bones=False, bake_anim=True, bake_anim_use_nla_strips=False,
                         bake_anim_use_all_actions=False, bake_anim_simplify_factor=0.0)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 30
bpy.ops.import_scene.fbx(filepath=str(out), use_anim=True)
imported, = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
assert len(imported.data.bones) == expected_parts + 1
assert sum(obj.type == "MESH" for obj in bpy.context.scene.objects) == expected_parts
first, last = imported.animation_data.action.frame_range
assert abs(last - first - (end_frame - 1)) < 0.1
scene = bpy.context.scene
scene.frame_set(round(first))
start = {name: imported.pose.bones[bone_prefix + name].matrix.to_quaternion() for name in source_angles}
scene.frame_set(round(last))
for name, expected in source_angles.items():
    end = imported.pose.bones[bone_prefix + name].matrix.to_quaternion()
    angle = end.rotation_difference(start[name]).angle
    assert abs(min(angle, 6.283185307179586 - angle)
               - min(expected, 6.283185307179586 - expected)) < 0.01, name
print("Verified canopy FBX: one rigid mesh, two bones, 101 samples, matching terminal rotation")



