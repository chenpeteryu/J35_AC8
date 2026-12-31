import unreal as u,json
from pathlib import Path
p=Path(__file__).parent
clip=u.EditorAssetLibrary.load_asset('/Game/Mods/AC8J35/GearNative/A_J35_Gear_NativeDeploy')
m=u.EditorAssetLibrary.load_asset('/Game/Mods/AC8J35/GearNative/SK_J35_GearNative')
c=u.SkeletalMeshComponent()
c.set_skeletal_mesh_asset(m)
pose=u.AnimPoseExtensions.get_anim_pose_at_time(clip,clip.get_play_length(),u.AnimPoseEvaluationOptions())
world={}
out={}
for i in range(c.get_num_bones()):
 n=str(c.get_bone_name(i))
 t=pose.get_bone_pose(n,u.AnimPoseSpaces.LOCAL)
 ref=pose.get_ref_bone_pose(n,u.AnimPoseSpaces.LOCAL)
 world[n]=[list(a.translation.to_tuple()) for a in (pose.get_bone_pose(n,u.AnimPoseSpaces.WORLD),pose.get_ref_bone_pose(n,u.AnimPoseSpaces.WORLD))]
 out[n]=[list(t.translation.to_tuple()),list(ref.translation.to_tuple()),list(t.rotation.to_tuple()),list(ref.rotation.to_tuple())]
(p/'gear_local.json').write_text(json.dumps(out))


(p/'gear_end.json').write_text(json.dumps(world))
assert all(str(c.get_parent_bone(k))=="BN_Body" for k in out if k.startswith("J35_Gear_"))
