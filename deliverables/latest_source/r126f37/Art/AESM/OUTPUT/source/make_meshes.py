"""Generate candidate OBJ meshes in UE units (1 unit = 1 cm).

Every clean mesh has:
  * pivot at the local origin (no legacy +19.88 cm Y offset),
  * documented local plane / front axis / outward normals,
  * a normalised radial UV channel where the material needs one.

Ripple card : local XZ plane, front +Y, radius 2100 cm (21 m), UV.x = angle/2pi,
              UV.y = radial distance / 2100 cm (0 at centre, 1 at rim).
Field sphere: local origin, radius 60000 cm (600 m), outward normals.
Field ring  : local XY plane, normal +Z, outer radius 60000 cm, width 600 cm,
              UV.x = angle/2pi, UV.y = 0 inner edge .. 1 outer edge.
"""
from __future__ import annotations

from pathlib import Path
import json
import math
import numpy as np

import aesm_design as D

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def _write_obj(path, lines):
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_ripple_card(segments=64):
    R = D.CARD_RADIUS_M * 100.0  # 2100 cm
    lines = [
        "# F36-H1 / 02_AESM candidate",
        "# units: 1 OBJ unit = 1 cm (UE 5.4)",
        "# local plane XZ, front axis +Y, pivot (0,0,0), radius 2100 cm",
        "# UV.x = angle/2pi, UV.y = normalised radius 0..1 (centre -> rim)",
        "o SM_AESM_Ripple_Card",
    ]
    verts = [(0.0, 0.0, 0.0)]
    uvs = [(0.5, 0.0)]
    for i in range(segments):
        a = 2 * math.pi * i / segments
        verts.append((R * math.cos(a), 0.0, R * math.sin(a)))
        uvs.append((i / segments, 1.0))
    for v in verts:
        lines.append("v %.5f %.5f %.5f" % v)
    for uv in uvs:
        lines.append("vt %.6f %.6f" % uv)
    lines.append("vn 0.000000 1.000000 0.000000")
    # Shared centre; rim i uses vertex i+2 / uv i+2.
    # Order (centre, next rim, current rim) gives +Y face normal (right-hand rule).
    for i in range(segments):
        cur = i + 2
        nxt = ((i + 1) % segments) + 2
        lines.append(f"f 1/1/1 {nxt}/{nxt}/1 {cur}/{cur}/1")
    _write_obj(ASSETS / "SM_AESM_Ripple_Card.obj", lines)

    # Verify the winding/normal convention numerically.
    c = np.array(verts[0])
    a = np.array(verts[2])
    b = np.array(verts[3])
    n = np.cross(b - c, a - c)
    assert n[1] > 0, "ripple card winding must produce +Y normal"
    return {
        "vertices": len(verts),
        "uvs": len(uvs),
        "triangles": segments,
        "radius_cm": R,
        "radius_m": D.CARD_RADIUS_M,
        "plane": "XZ",
        "front_axis": "+Y",
        "up_hint": "+Z",
        "pivot": "disc centre at local origin",
        "uv": "UV.x = angle/2pi; UV.y = radius/radius_max (centre 0 -> rim 1)",
        "normals": "+Y",
        "winding_verified": True,
    }


def make_field_sphere(lon=48, lat=24, radius_m=D.FIELD_RADIUS_M):
    R = radius_m * 100.0
    lines = [
        "# F36-H1 / 02_AESM candidate field shell",
        "# units: 1 OBJ unit = 1 cm; local origin at sphere centre; radius 60000 cm",
        "# outward normals; low-poly UV sphere",
        "o SM_AESM_Field_Sphere",
    ]
    verts = []
    uvs = []
    for j in range(lat + 1):
        phi = -math.pi / 2 + math.pi * j / lat
        for i in range(lon + 1):
            th = 2 * math.pi * i / lon
            x = R * math.cos(phi) * math.cos(th)
            y = R * math.cos(phi) * math.sin(th)
            z = R * math.sin(phi)
            verts.append((x, y, z))
            uvs.append((i / lon, j / lat))
    for v in verts:
        lines.append("v %.5f %.5f %.5f" % v)
    for uv in uvs:
        lines.append("vt %.6f %.6f" % uv)
    for v in verts:
        n = np.array(v) / R
        lines.append("vn %.6f %.6f %.6f" % tuple(n))

    def idx(j, i):
        return j * (lon + 1) + i + 1

    faces = []
    for j in range(lat):
        for i in range(lon):
            a = idx(j, i)
            b = idx(j, i + 1)
            c = idx(j + 1, i)
            d = idx(j + 1, i + 1)
            n1 = np.cross(np.array(verts[c - 1]) - np.array(verts[a - 1]),
                          np.array(verts[b - 1]) - np.array(verts[a - 1]))
            if np.dot(n1, np.array(verts[a - 1]) + np.array(verts[b - 1]) + np.array(verts[c - 1])) < 0:
                tris = [(a, b, c), (b, d, c)]
            else:
                tris = [(a, c, b), (b, c, d)]
            for tri in tris:
                faces.append(tri)
    for a, b, c in faces:
        lines.append(f"f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}")
    _write_obj(ASSETS / "SM_AESM_Field_Sphere.obj", lines)
    return {
        "vertices": len(verts),
        "uvs": len(uvs),
        "triangles": len(faces),
        "radius_cm": R,
        "radius_m": radius_m,
        "pivot": "sphere centre at local origin",
        "normals": "outward",
    }


def make_field_ring(segments=256, radius_m=D.FIELD_RADIUS_M, width_m=D.RING_WIDTH_M):
    Ro = radius_m * 100.0
    Ri = (radius_m - width_m) * 100.0
    lines = [
        "# F36-H1 / 02_AESM candidate field ring",
        "# units: 1 OBJ unit = 1 cm; local XY plane; normal +Z; centre at origin",
        "# outer radius 60000 cm, inner radius 59200 cm (width 8 m)",
        "# UV.x = angle/2pi; UV.y = 0 at inner edge .. 1 at outer edge",
        "o SM_AESM_Field_Ring",
    ]
    verts = []
    uvs = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        for r, vv in ((Ri, 0.0), (Ro, 1.0)):
            verts.append((r * math.cos(a), r * math.sin(a), 0.0))
            uvs.append((i / segments, vv))
    for v in verts:
        lines.append("v %.5f %.5f %.5f" % v)
    for uv in uvs:
        lines.append("vt %.6f %.6f" % uv)
    lines.append("vn 0.000000 0.000000 1.000000")
    for i in range(segments):
        i0 = 2 * i + 1
        i1 = 2 * ((i + 1) % segments) + 1
        # Quad: inner_i, outer_i, outer_next, inner_next.  Winding gives +Z.
        lines.append(f"f {i0}/{i0}/1 {i0 + 1}/{i0 + 1}/1 {i1 + 1}/{i1 + 1}/1")
        lines.append(f"f {i0}/{i0}/1 {i1 + 1}/{i1 + 1}/1 {i1}/{i1}/1")
    _write_obj(ASSETS / "SM_AESM_Field_Ring.obj", lines)

    # Verify winding on the first quad.
    a = np.array(verts[0])
    b = np.array(verts[1])
    c = np.array(verts[2])
    n = np.cross(b - a, c - a)
    assert n[2] > 0, "field ring winding must produce +Z normal"
    return {
        "vertices": len(verts),
        "uvs": len(uvs),
        "triangles": segments * 2,
        "outer_radius_cm": Ro,
        "inner_radius_cm": Ri,
        "width_cm": Ro - Ri,
        "plane": "XY",
        "normal": "+Z",
        "uv": "UV.x = angle/2pi; UV.y = 0 inner .. 1 outer",
        "winding_verified": True,
    }


def main():
    meta = {
        "units": "centimetres (UE 5.4; 1 uu = 1 cm)",
        "SM_AESM_Ripple_Card": make_ripple_card(),
        "SM_AESM_Field_Sphere": make_field_sphere(),
        "SM_AESM_Field_Ring": make_field_ring(),
        "legacy_note": (
            "Legacy SM_AESM_Ripple was 6.257 cm across, with a +19.88 cm Y offset and "
            "UV.y only 0..0.049805.  None of that is reused by the candidate meshes."
        ),
    }
    (ASSETS / "mesh_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
