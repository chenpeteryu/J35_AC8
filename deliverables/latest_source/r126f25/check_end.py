import unreal as u,json
from pathlib import Path
p=Path(__file__).parent
clip=u.EditorAssetLibrary.load_asset('/Game/Mods/AC8J35/GearNative/A_J35_Gear_NativeDeploy')
m=u.EditorAssetLibrary.load_asset('/Game/Mods/AC8J35/GearNative/SK_J35_GearNative')
c=u.SkeletalMeshComponent()
c.set_skeletal_mesh_asset(m)
pose=u.AnimPoseExtensions.get_anim_pose_at_time(clip,clip.get_play_length(),u.AnimPoseEvaluationOptions())
out={}
for i in range(c.get_num_bones()):
 n=str(c.get_bone_name(i))
 t=pose.get_bone_pose(n,u.AnimPoseSpaces.WORLD)
 ref=pose.get_ref_bone_pose(n,u.AnimPoseSpaces.WORLD)
 out[n]=[list(t.translation.to_tuple()),list(ref.translation.to_tuple()),list(t.rotation.to_tuple()),list(ref.rotation.to_tuple())]
(p/'gear_world_diagnostic.json').write_text(json.dumps(out))

