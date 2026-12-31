"""Bake J-35 gear motion while retaining the AC8 socket/control bone contract."""
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

out = Path(__file__).resolve().parent
root = out.parents[2]
sys.path.insert(0, str(root))
from build_ac8_components import build_meshes, donor_armature, select

bpy.ops.wm.open_mainfile(filepath=str(root / "art/J35_rigid_skin.blend"), load_ui=False)
scene = bpy.context.scene
mapping = json.loads((root / "component_bone_map.json").read_text())["gear"]
sources = [scene.objects[name] for name in mapping]
scene.frame_set(81)
source_rig = scene.objects["J35_Armature"]
reference = {obj.name:(source_rig.matrix_world @ source_rig.pose.bones[obj.name].matrix).copy() for obj in sources}
axis = Matrix.Rotation(-math.pi/2, 4, "Z")
inverse_axis = axis.inverted()
rig = donor_armature("S_PP0021_su57_GearOn", "GearNative")
native_names = [bone.name for bone in rig.data.bones]
assert len(native_names) == 50
weights = {name: "J35_Gear_" + name for name in mapping}
bpy.ops.object.mode_set(mode="EDIT")
for bone in rig.data.edit_bones:
    bone.head *= 0.01
    bone.tail *= 0.01
for obj in sources:
    bone = rig.data.edit_bones.new(weights[obj.name])
    bone.head = axis @ reference[obj.name].translation
    bone.tail = bone.head + Vector((0, 0.06, 0))
    bone.parent = rig.data.edit_bones[mapping[obj.name]]
bpy.ops.object.mode_set(mode="OBJECT")
meshes = build_meshes(sources, "_Native", rig, weights)
assert len(meshes) == len(weights) == 54
assert [bone.name for bone in rig.data.bones if bone.name in native_names] == native_names
for frame in range(1, 82):
    scene.frame_set(frame)
    for obj in sources:
        pose = rig.pose.bones[weights[obj.name]]
        bind = pose.bone.matrix_local
        source_pose = source_rig.matrix_world @ source_rig.pose.bones[obj.name].matrix
        delta = axis @ source_pose @ reference[obj.name].inverted() @ inverse_axis
        pose.matrix_basis = bind.inverted() @ delta @ bind
        for prop in ("location","rotation_quaternion","scale"):
            pose.keyframe_insert(data_path=prop, frame=frame)
scene.frame_start, scene.frame_end = 1, 81
scene.render.fps = 30
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.01
rig.animation_data.action.name = "A_J35_Gear_NativeDeploy"
for frame in (1, 21, 41, 61, 81):
    scene.frame_set(frame)
    for source, mesh in zip(sources, meshes, strict=True):
        idx = len(source.data.vertices)//2
        source_eval = source.evaluated_get(bpy.context.evaluated_depsgraph_get())
        expected = axis @ source_eval.matrix_world @ source_eval.data.vertices[idx].co
        actual_obj = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        actual = actual_obj.matrix_world @ actual_obj.data.vertices[idx].co
        assert (actual-expected).length<0.001, (frame,source.name,(actual-expected).length)
# Bake the final component axes into the data instead of rotating the
# armature object, whose transform the UE animation importer may strip.
orientation = Matrix.Rotation(math.pi/2, 4, "Z")
select([rig], rig)
bpy.ops.object.mode_set(mode="EDIT")
frames = {bone.name: (bone.matrix.copy(), bone.length) for bone in rig.data.edit_bones}
for bone in rig.data.edit_bones:
    matrix, length = frames[bone.name]
    matrix = orientation @ matrix
    matrix.translation *= 100
    bone.matrix = matrix
    bone.length = length * 100
bpy.ops.object.mode_set(mode="OBJECT")
for mesh in meshes:
    mesh.data.transform(Matrix.Scale(100,4) @ orientation)
for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for curve in strip.channelbag(rig.animation_data.action_slot).fcurves:
            if curve.data_path.endswith(".location"):
                for key in curve.keyframe_points:
                    key.co[1] *= 100
                    key.handle_left[1] *= 100
                    key.handle_right[1] *= 100
rig.name = "Armature"
select([rig,*meshes], rig)
path = out / "SK_J35_GearNative_UnitsCandidate.fbx"
bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={"ARMATURE","MESH"},
                         add_leaf_bones=False,bake_anim=True,bake_anim_use_nla_strips=False,
                         bake_anim_use_all_actions=False,bake_anim_simplify_factor=0.0)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps=30
bpy.ops.import_scene.fbx(filepath=str(path),use_anim=True)
imported=next(obj for obj in bpy.context.scene.objects if obj.type=="ARMATURE")
start,end=imported.animation_data.action.frame_range
assert len(imported.data.bones)==104
assert {bone.name for bone in imported.data.bones}==set(native_names)|set(weights.values())
assert abs(end-start-80)<0.001
assert sum(obj.type=="MESH" for obj in bpy.context.scene.objects)==54
report={"native_bones_preserved":len(native_names),"independent_deformation_bones":len(weights),
        "meshes":len(meshes),"frame_count":round(end-start)+1,
        "shared_old_targets":sum(n>1 for n in Counter(mapping.values()).values()),
        "representative_vertices_checked":len(meshes)*5}
(out/"j35-gear-native-units-candidate-report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(report)






