"""Verify the UE reference bone contract needed by the native gear driver."""
import json
import math
from pathlib import Path
import unreal

out = Path(__file__).resolve().parent
project = out.parents[2]
donor = json.loads((project/"donor_reference_poses.json").read_text())["S_PP0021_su57_GearOn"]["bones"]
component = unreal.SkeletalMeshComponent()
asset = unreal.EditorAssetLibrary.load_asset("/Game/Mods/AC8J35/GearNative/SK_J35_GearNative")
if not asset:
    raise RuntimeError("Missing J-35 gear native mesh")
component.set_skeletal_mesh_asset(asset)
indices = {str(component.get_bone_name(i)):i for i in range(component.get_num_bones())}
rows=[]
for row in donor:
    name=row["name"]
    expected_parent="None" if row["parent_index"] is None else donor[row["parent_index"]]["name"]
    index=indices[name]
    actual_parent=str(component.get_parent_bone(name))
    position=component.get_ref_pose_position(index)
    local=[position.x,position.y,position.z]
    error=math.dist(row["translation_xyz"],local)
    rows.append({"name":name,"expected_parent":expected_parent,"actual_parent":actual_parent,
                 "expected_local_cm":row["translation_xyz"],"actual_local_cm":local,"error_cm":error})
report={"count":len(rows), "parent_mismatches":sum(r["expected_parent"]!=r["actual_parent"] for r in rows),
        "max_translation_error_cm":max(r["error_cm"] for r in rows),"bones":rows}
(out/"native-gear-reference-contract.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print({key:value for key,value in report.items() if key!="bones"})
