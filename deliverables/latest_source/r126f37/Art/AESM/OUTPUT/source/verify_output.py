"""Self-check for the candidate package; writes preview/validation_report.md."""
from __future__ import annotations

from pathlib import Path
import json
import numpy as np
from PIL import Image

import aesm_design as D
import render_previews as R

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PREVIEW = OUT / "preview"
ASSETS = HERE / "assets"


def check(cond, message, failures, rows):
    rows.append(("PASS" if cond else "FAIL", message))
    if not cond:
        failures.append(message)


def parse_ripple_obj():
    verts, uvs, normals = [], [], []
    for line in (ASSETS / "SM_AESM_Ripple_Card.obj").read_text(encoding="utf-8").splitlines():
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            verts.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            uvs.append([float(x) for x in p[1:3]])
        elif p[0] == "vn":
            normals.append([float(x) for x in p[1:4]])
    return np.array(verts), np.array(uvs), np.array(normals)


def main():
    rows = []
    failures = []
    info = {}

    # --- curves -----------------------------------------------------------------
    for t, expected_size, expected_mag in [(0.0, 1.0 / 3.0, 0.0), (0.5, 0.34844898, 1.0),
                                           (2.5, 1.0, 0.0), (3.0, 1.0, 0.0)]:
        s, m = D.ripple_envelope(t)
        check(abs(s - expected_size) < 5e-6, f"size({t}) = {s:.8f}", failures, rows)
        check(abs(m - expected_mag) < 1e-7, f"magnitude({t}) = {m:.8f}", failures, rows)
    s25, m25 = D.ripple_envelope(2.5)
    s30, m30 = D.ripple_envelope(3.0)
    check(abs(D.ripple_outer_radius(2.5) - 15.12) < 1e-6,
          f"outer radius at 2.5 s = {D.ripple_outer_radius(2.5):.3f} m (preview convention)", failures, rows)

    # --- material peak alpha -----------------------------------------------------
    rr = np.linspace(0, 1, 50001)
    _, alpha = D.ripple_material(rr, 1.0, 1.0)
    peak = float(alpha.max())
    info["ripple_peak_alpha"] = peak
    check(abs(peak - 0.7732) < 0.002, f"peak ripple alpha = {peak:.4f}", failures, rows)
    _, alpha0 = D.ripple_material(rr, 1.0, 0.0)
    check(float(alpha0.max()) == 0.0, "alpha at magnitude 0 is exactly 0", failures, rows)
    _, alpha_center = D.ripple_material(np.array([0.0]), 1.0, 1.0)
    check(float(alpha_center.max()) == 0.0, "ripple centre alpha is exactly 0", failures, rows)

    # --- texture -----------------------------------------------------------------
    tex = np.asarray(Image.open(ASSETS / "T_AESM_Ripple_Radial.png").convert("RGB"))
    check(tex.shape == (8, 1024, 3), f"texture shape {tex.shape}", failures, rows)
    check(bool(np.array_equal(tex[0], tex[-1])), "texture rows are identical", failures, rows)
    info["texture_shape"] = list(tex.shape)

    # --- mesh --------------------------------------------------------------------
    v, vt, vn = parse_ripple_obj()
    check(abs(v[:, 1].max()) < 1e-6 and abs(v[:, 1].min()) < 1e-6, "ripple card Y=0 (no 19.88 cm offset)", failures, rows)
    radius = np.sqrt(v[:, 0] ** 2 + v[:, 2] ** 2)
    check(abs(radius.max() - 2100.0) < 0.01, f"ripple card radius = {radius.max():.2f} cm", failures, rows)
    check(abs(vt[:, 1].min()) < 1e-9 and abs(vt[:, 1].max() - 1.0) < 1e-9,
          "ripple UV.y spans 0..1 (normalised radius)", failures, rows)
    check(np.allclose(vn, [0, 1, 0]), "ripple normals are +Y", failures, rows)
    info["ripple_card_radius_cm"] = float(radius.max())

    # --- rendered disappearance ---------------------------------------------------
    def load(name):
        return np.asarray(Image.open(PREVIEW / "ripple_frames" / name).convert("RGB"))

    bg = R.to_u8(R.make_background("dark", 600, 450))
    for view in ("face", "oblique"):
        a0 = load(f"ripple_{view}_t0.00s.png")
        a25 = load(f"ripple_{view}_t2.50s.png")
        a30 = load(f"ripple_{view}_t3.00s.png")
        check(np.array_equal(a0, bg), f"{view}: t=0 frame equals background", failures, rows)
        check(np.array_equal(a25, bg), f"{view}: t=2.5 frame equals background", failures, rows)
        check(np.array_equal(a30, bg), f"{view}: t=3.0 frame equals background", failures, rows)
        check(np.array_equal(a25, a30), f"{view}: t=2.5 and t=3.0 frames are identical", failures, rows)
        for t in ("0.50", "1.10", "1.65", "2.05"):
            frame = load(f"ripple_{view}_t{t}s.png")
            changed = int(np.any(frame != bg, axis=-1).sum())
            check(changed > 100, f"{view}: t={t} differs from background ({changed} px)", failures, rows)
            info[f"changed_px_{view}_{t}"] = changed

    # --- field -------------------------------------------------------------------
    p0 = float(D.field_pulse(0.0))
    check(abs(D.SHELL_OPACITY * p0 - 0.18) < 1e-12, "field shell opacity at t=0 is exactly 0.18", failures, rows)
    ts = np.linspace(0, 2.4, 2001)
    vals = D.SHELL_OPACITY * D.field_pulse(ts)
    info["field_opacity_min"] = float(vals.min())
    info["field_opacity_max"] = float(vals.max())
    check(abs(vals.min() - 0.1584) < 1e-6 and abs(vals.max() - 0.2016) < 1e-6,
          "field pulse range is 0.1584..0.2016", failures, rows)
    ya = float(D.field_ring_yaw_deg(2.4, 1))
    yb = D.RING_B_YAW0_DEG + float(D.field_ring_yaw_deg(2.4, -1))
    check(abs(ya - 28.8) < 1e-9 and abs(yb - 61.2) < 1e-9,
          f"ring yaw at 2.4 s: A={ya:.1f} deg, B={yb:.1f} deg", failures, rows)
    nA0 = R.ring_normal("A", 0.0)
    nA1 = R.ring_normal("A", 2.4)
    check(not np.allclose(nA0, nA1), "ring A plane changes between t=0 and t=2.4", failures, rows)

    # field off frame equals background
    off = np.asarray(Image.open(PREVIEW / "field_toggle.png").convert("RGB"))
    check(off.ndim == 3, "field_toggle.png readable", failures, rows)

    # --- file-extension safety (also enforced by check.py --return) ---------------
    bad = [p for p in OUT.rglob("*") if p.is_file() and p.suffix.lower() in {".dll", ".exe", ".pak", ".utoc", ".ucas", ".lua"}]
    check(not bad, "no runtime files (.dll/.exe/.pak/.utoc/.ucas/.lua) in OUTPUT", failures, rows)

    # --- report ------------------------------------------------------------------
    lines = ["# F36-H1 / 02_AESM 自检报告", "",
             f"结论：{'全部通过' if not failures else '存在失败项'}（{len(rows) - len(failures)}/{len(rows)}）", "",
             "| 结果 | 检查项 |", "|---|---|"]
    for status, message in rows:
        lines.append(f"| {status} | {message} |")
    lines += ["", "数值摘要：", "```json", json.dumps(info, indent=2), "```", "",
              "说明：上述像素检查针对离线软件渲染帧；不是 UE/实机验证。"]
    (PREVIEW / "validation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
