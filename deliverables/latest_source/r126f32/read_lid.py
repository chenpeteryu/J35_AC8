import unreal,json
from pathlib import Path
root=Path(__file__).resolve().parent
base="/Game/Mods/AC8J35/CanopyMotion/"
mesh=unreal.EditorAssetLibrary.load_asset(base+"SK_J35_CanopyLid")
clip=unreal.EditorAssetLibrary.load_asset(base+"A_J35_CanopyLid_Close")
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

print(angles); (root/"lid_angles.json").write_text(json.dumps(angles))
