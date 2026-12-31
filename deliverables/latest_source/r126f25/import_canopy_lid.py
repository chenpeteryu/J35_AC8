"""Import the J-35 canopy clip and build its independent glass material."""
import json
from pathlib import Path

import unreal


root = next(parent for parent in Path(__file__).resolve().parents if (parent / "mesh_cook/Live.uproject").is_file())
mesh_name = "SK_J35_CanopyLid"
clip_name = "A_J35_CanopyLid_Close"
folder = "CanopyMotion"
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
for name in ("convert_scene", "convert_scene_unit", "force_front_x_axis", "import_meshes_in_bone_hierarchy"):
    mesh_options.set_editor_property(name, True)
animation_options = options.get_editor_property("anim_sequence_import_data")
for name in ("convert_scene", "convert_scene_unit", "force_front_x_axis"):
    animation_options.set_editor_property(name, True)

task = unreal.AssetImportTask()
for name, value in {
    "filename": str(Path(__file__).parent / (mesh_name + ".fbx")),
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
path = "/Game/Mods/AC8J35/CanopyMotion/M_J35_CanopyGlass"
glass = unreal.EditorAssetLibrary.load_asset(path) if unreal.EditorAssetLibrary.does_asset_exist(path) else None
editing = unreal.MaterialEditingLibrary
if glass is None:
    glass = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_J35_CanopyGlass", path.rsplit("/", 1)[0], unreal.Material, unreal.MaterialFactoryNew())
    glass.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    glass.set_editor_property("two_sided", True)
    tint = editing.create_material_expression(glass, unreal.MaterialExpressionConstant3Vector, -220, 0)
    tint.set_editor_property("constant", unreal.LinearColor(0.15, 0.26, 0.36, 1))
    editing.connect_material_property(tint, "", unreal.MaterialProperty.MP_BASE_COLOR)
    opacity = editing.create_material_expression(glass, unreal.MaterialExpressionConstant, -220, 120)
    opacity.set_editor_property("r", 0.2)
    editing.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY)
    editing.recompile_material(glass)

glass_slots = []
for index, slot in enumerate(slots):
    name = str(slot.get_editor_property("imported_material_slot_name"))
    is_glass = "dynamic_glass_chrome" in name.lower()
    slot.set_editor_property("material_interface", glass if is_glass else material)
    if is_glass:
        glass_slots.append(index)
if len(glass_slots) != 1:
    raise RuntimeError(f"Unexpected canopy glass material slots: {glass_slots}")
mesh.set_editor_property("materials", slots)
skeleton = mesh.get_editor_property("skeleton")
options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
options.set_editor_property("import_mesh", False)
options.set_editor_property("import_animations", True)
options.set_editor_property("skeleton", skeleton)
task.set_editor_property("destination_name", clip_name)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
clip, = [obj for obj in task.get_objects() if isinstance(obj, unreal.AnimSequence)]
if skeleton != clip.get_editor_property("skeleton"):
    raise RuntimeError("The bay mesh and opening clip must share their skeleton")
component = unreal.SkeletalMeshComponent()
component.set_skeletal_mesh_asset(mesh)
if component.get_num_bones() != 2 or abs(clip.get_play_length() - 100 / 30) > 0.06:
    raise RuntimeError("Unexpected canopy skeleton or clip length")
unreal.load_module("AnimationBlueprintLibrary")
poses = [unreal.AnimPoseExtensions.get_anim_pose_at_time(
    clip, clip.get_play_length() * fraction, unreal.AnimPoseEvaluationOptions())
    for fraction in (0, 0.25, 0.5, 0.75, 1)]
lid_bone = component.get_bone_name(1)
print(f"Canopy lid bone: {lid_bone}")
rotations = [pose.get_bone_pose(lid_bone, unreal.AnimPoseSpaces.WORLD).rotation
             for pose in poses]
import math
first = rotations[0]
angles = [math.degrees(2 * math.acos(min(1, abs(first.x*q.x + first.y*q.y + first.z*q.z + first.w*q.w))))
          for q in rotations]
if not (0 < angles[1] < angles[2] < angles[3] < angles[4] and 12 < angles[2] < 16 and 26 < angles[4] < 29):
    raise RuntimeError(f"Unexpected canopy closure sampling: {angles}")
for asset in (mesh, skeleton, clip, glass):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {asset.get_path_name()}")
report = "ue_canopy_lid_import_report.json"
(root / "cache" / report).write_text(json.dumps({
    "mesh": mesh.get_path_name(),
    "animation": clip.get_path_name(),
    "skeleton": skeleton.get_path_name(),
    "bones": component.get_num_bones(),
    "duration_seconds": clip.get_play_length(),
    "glass": glass.get_path_name(),
    "glass_slots": glass_slots,
    "degrees_from_open": angles,
}, indent=2) + "\n", encoding="utf-8")




