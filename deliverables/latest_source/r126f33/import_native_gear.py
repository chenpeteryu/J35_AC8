"""Import the independent bay mesh and its baked opening animation."""
import json
import os
from pathlib import Path

import unreal


root = Path(__file__).resolve().parents[3]
gear = False
mesh_name = "SK_J35_GearNative"
clip_name = "A_J35_Gear_NativeDeploy"
folder = "GearNative"
options = unreal.FbxImportUI()
options.set_editor_property("automated_import_should_detect_type", False)
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
options.set_editor_property("import_as_skeletal", True)
options.set_editor_property("import_mesh", True)
options.set_editor_property("import_animations", False)
options.set_editor_property("import_materials", False)
options.set_editor_property("import_textures", False)
options.set_editor_property("create_physics_asset", False)
mesh_options = options.get_editor_property("skeletal_mesh_import_data")
mesh_options.set_editor_property("use_t0_as_ref_pose", True)
mesh_options.set_editor_property("update_skeleton_reference_pose", True)
for name in ("convert_scene", "convert_scene_unit", "force_front_x_axis", "import_meshes_in_bone_hierarchy"):
    mesh_options.set_editor_property(name, True)
mesh_options.set_editor_property("import_rotation", unreal.Rotator(0,0,90))
animation_options = options.get_editor_property("anim_sequence_import_data")
for name in ("convert_scene", "convert_scene_unit", "force_front_x_axis"):
    animation_options.set_editor_property(name, True)

task = unreal.AssetImportTask()
for name, value in {
    "filename": str(Path(__file__).resolve().with_name(mesh_name + ".fbx")),
    "destination_path": "/Game/Mods/AC8J35/" + folder,
    "automated": True,
    "replace_existing": True,
    "replace_existing_settings": True,
    "save": False,
    "options": options,
}.items():
    task.set_editor_property(name, value)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
objects = task.get_objects()
mesh, = [obj for obj in objects if isinstance(obj, unreal.SkeletalMesh)]
material = unreal.EditorAssetLibrary.load_asset("/Game/Mods/AC8J35/Materials/MI_J35_Default")
if not material:
    raise RuntimeError("Missing the shared J-35 paint material")
slots = [slot.copy() for slot in mesh.get_editor_property("materials")]
if not slots:
    raise RuntimeError("The bay mesh has no material slots")
for slot in slots:
    slot.set_editor_property("material_interface", material)
mesh.set_editor_property("materials", slots)
skeleton = mesh.get_editor_property("skeleton")
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
options.set_editor_property("import_mesh", False)
options.set_editor_property("import_animations", True)
options.set_editor_property("skeleton", skeleton)
task.set_editor_property("filename", str(Path(__file__).with_name(clip_name+".fbx")))
task.set_editor_property("destination_name", clip_name)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
clip, = [obj for obj in task.get_objects() if isinstance(obj, unreal.AnimSequence)]
if skeleton != clip.get_editor_property("skeleton"):
    raise RuntimeError("The bay mesh and opening clip must share their skeleton")
component = unreal.SkeletalMeshComponent()
component.set_skeletal_mesh_asset(mesh)
if component.get_num_bones() != 104 or abs(clip.get_play_length() - 80 / 30) > 0.06:
    raise RuntimeError(f"Unexpected {folder} skeleton or clip length")
native_data = json.loads((root / "donor_reference_poses.json").read_text(encoding="utf-8"))
native_names = {row["name"] for row in native_data["S_PP0021_su57_GearOn"]["bones"]}
names = {str(component.get_bone_name(index)) for index in range(104)}
if not native_names <= names:
    raise RuntimeError(f"Missing original contract bones: {sorted(native_names - names)}")
unreal.load_module("AnimationBlueprintLibrary")
poses = [unreal.AnimPoseExtensions.get_anim_pose_at_time(
    clip, clip.get_play_length() * phase / 4, unreal.AnimPoseEvaluationOptions()) for phase in range(5)]
samples = {}
for name in ("J35_Gear_wheel_c", "J35_Gear_wheel_l", "J35_Gear_wheel_r"):
    points = [pose.get_bone_pose(name, unreal.AnimPoseSpaces.WORLD).translation for pose in poses]
    delta = points[-1] - points[0]
    if not 75**2 < delta.x**2 + delta.y**2 + delta.z**2 < 800**2:
        raise RuntimeError(f"Missing J-35 wheel travel: {name} {points}")
    samples[name] = [[p.x, p.y, p.z] for p in points]
front, left, right = (samples[f"J35_Gear_wheel_{side}"][-1] for side in ("c","l","r"))
if not (front[0] > 300 and abs(front[1]) < 10 and left[0] < 0 and right[0] < 0
        and left[1] < -120 and right[1] > 120):
    raise RuntimeError(f"Unexpected UE aircraft axes or wheel sides: {front}, {left}, {right}")
for asset in (mesh, skeleton, clip):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {asset.get_path_name()}")
report = "ue_gear_motion_import_report.json" if gear else "ue_gear_native_import_report.json"
(root / "cache" / report).write_text(json.dumps({
    "mesh": mesh.get_path_name(),
    "animation": clip.get_path_name(),
    "skeleton": skeleton.get_path_name(),
    "bones": component.get_num_bones(),
    "duration_seconds": clip.get_play_length(),
    "intermediate_wheel_bone_cm": samples,
}, indent=2) + "\n", encoding="utf-8")




