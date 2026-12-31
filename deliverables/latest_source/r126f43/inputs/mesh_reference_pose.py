"""Restore the donor poses and align the three wheel pivots in cooked meshes."""
import argparse
import json
from pathlib import Path
import re
import struct


ROOT = Path(__file__).resolve().parent
RELATIVE = Path("Live/Content/Mods/AC8J35/Meshes")
MESHES = {"SK_J35_Body": "S_PP0021_su57", "SK_J35_Gear": "S_PP0021_su57_GearOn"}
# Frame 81 J-35 wheel bounds centers, converted to the donor parent bones' local cm.
WHEEL_PIVOTS = {
    "BN_F_Tire_01": (0.0, 53.49386, -87.39432),
    "BN_L_Tire_01": (25.97928, 93.22006, 42.80325),
    "BN_R_Tire_01": (-25.99775, -93.21798, -42.80454),
}

def pose_offset(data, bones):
    count = len(bones)
    count_bytes = struct.pack("<I", count)
    parents = [-1 if bone["parent_index"] is None else bone["parent_index"] for bone in bones]
    matches = []
    for match in re.finditer(re.escape(count_bytes), data):
        start = match.start()
        transforms = start + 4 + 12 * count
        if transforms + 4 + 80 * count > len(data) or data[transforms:transforms + 4] != count_bytes:
            continue
        indices = [struct.unpack_from("<i", data, start + 12 + 12 * i)[0] for i in range(count)]
        if indices == parents:
            matches.append(transforms + 4)
    if len(matches) != 1:
        raise ValueError(f"Expected one reference pose, found {len(matches)}")
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fix", action="store_true", help="Patch staging exports before IoStore packing")
    args = parser.parse_args()
    directory = ROOT / ("registration_staging" if args.fix else "cache/registration_roundtrip") / RELATIVE
    donors = json.loads((ROOT / "donor_reference_poses.json").read_text(encoding="utf-8"))
    for mesh, donor in MESHES.items():
        path = directory / (mesh + ".uexp")
        data = path.read_bytes()
        bones = donors[donor]["bones"]
        start = pose_offset(data, bones)
        donor_pose = b"".join(struct.pack("<10d", *bone["rotation_xyzw"], *bone["translation_xyz"],
                                          *bone["scale_xyz"]) for bone in bones)
        changed = set()
        expected = bytearray(donor_pose)
        pivots = WHEEL_PIVOTS if mesh == "SK_J35_Gear" else {}
        for index, bone in enumerate(bones):
            name = bone["name"]
            if name in pivots:
                struct.pack_into("<3d", expected, 80 * index + 32, *pivots[name])
                changed.add(name)
        if changed != pivots.keys():
            raise ValueError(f"{mesh}: missing expected pivot bones")
        end = start + len(expected)
        if data[start:end] != expected:
            if not args.fix:
                raise ValueError(f"{mesh}: cooked reference pose differs from expected pose")
            root = struct.unpack_from("<10d", data, start)
            if data[start:end] != donor_pose and not all(99.9 < scale < 100.1 for scale in root[7:]):
                raise ValueError(f"{mesh}: unexpected FBX root scale {root[7:]}")
            path.write_bytes(data[:start] + expected + data[end:])
        print(f"{mesh}: verified {len(bones) - len(changed)} donor transforms and {len(changed)} J-35 pivots")


if __name__ == "__main__":
    main()
