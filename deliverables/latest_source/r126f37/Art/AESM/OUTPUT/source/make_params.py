"""Write the machine-readable parameter tables for the AESM candidate."""
from __future__ import annotations

from pathlib import Path
import csv
import json

import aesm_design as D

HERE = Path(__file__).resolve().parent
PARAMS = HERE / "params"
PARAMS.mkdir(parents=True, exist_ok=True)


def vec(v):
    return [round(float(x), 8) for x in v]


def main():
    key_times = [0.0, 0.5, 1.1, 1.65, 2.05, 2.5, 3.0]
    keyframes = []
    for t in key_times:
        s, m = D.ripple_envelope(t)
        keyframes.append({
            "t_s": t,
            "ripple_size": round(s, 6),
            "ripple_magnitude": round(m, 6),
            "outer_radius_preview_m": round(D.CARD_RADIUS_M * D.OUTER_RING_FRACTION * s, 3),
            "visible": bool(m > 0),
        })

    params = {
        "task": "F36-H1 / 02_AESM",
        "target_resources": ["BP_AESM_Ripple", "BP_AESM_Field"],
        "units": {
            "UE": "1 uu = 1 cm",
            "source": "metres in Python; OBJ meshes in centimetres",
        },
        "preview": {
            "exposure_ev": D.EXPOSURE_EV,
            "ripple_world_width_m": 40.0,
            "ripple_world_height_m": 30.0,
            "field_world_width_m": 1800.0,
            "field_world_height_m": 1350.0,
            "projection": "orthographic",
            "composition": "linear-light alpha blend, then sRGB display; no bloom, no auto exposure",
            "note": "offline software preview, not a UE render and not an in-game capture",
        },
        "ripple": {
            "material": "M_AESM_Ripple",
            "mesh": "SM_AESM_Ripple_Card",
            "texture": "T_AESM_Ripple_Radial",
            "lifetime_s": 3.0,
            "curve_source": "reference/r73_curve.lua.txt (unchanged)",
            "keyframes": keyframes,
            "geometry": {
                "card_radius_m": D.CARD_RADIUS_M,
                "card_radius_cm": D.CARD_RADIUS_M * 100.0,
                "local_plane": "XZ",
                "front_axis": "+Y",
                "pivot": "centre (0,0,0)",
                "uv": "UV.x = angle/2pi; UV.y = normalised radius 0..1",
                "two_sided": True,
                "legacy_center_offset_cm": 19.88,
                "legacy_uv_v_max": 0.049805,
            },
            "outer_ring_fraction": D.OUTER_RING_FRACTION,
            "preview_outer_radius_formula": "21 m * RippleSize * 0.72",
            "world_radius_contract": "visible outer ring radius = actor_uniform_scale * 21 m * 0.72 * RippleSize",
            "material_mode": {
                "blend": "Translucent",
                "shading": "Unlit",
                "two_sided": True,
                "shadow_cast": False,
                "emissive_output": "RippleRadial custom node",
                "opacity_output": "RippleOpacity custom node",
            },
            "parameters": {
                "Tint": {"type": "vector3 linear", "default": vec(D.TINT), "srgb_hex": D.TINT_HEX},
                "TintInner": {"type": "vector3 linear", "default": vec(D.TINT_INNER), "srgb_hex": D.TINT_INNER_HEX},
                "InkTint": {"type": "vector3 linear", "default": vec(D.INK_TINT), "srgb_hex": D.INK_TINT_HEX},
                "Opacity": {"type": "scalar", "default": 1.0, "range": [0, 1]},
                "RippleMagnitude": {"type": "scalar", "default": 1.0, "range": [0, 1], "animated": True},
                "RippleSize": {"type": "scalar", "default": 1.0, "range": [0.001, 4], "animated": True,
                               "note": "dimensionless envelope 0.333..1.0; do not pass a metre value"},
                "Pulse": {"type": "scalar", "default": 1.0, "range": [0, 1], "note": "visibility multiplier included in opacity"},
                "UvRadialSpan": {"type": "scalar", "default": 1.0,
                                 "note": "1.0 for the candidate mesh; 0.049805 only for the legacy mesh"},
                "RippleTex": {"type": "texture2d", "default": "T_AESM_Ripple_Radial"},
            },
            "profile": {
                "texture_size": [1024, 8],
                "channels": ["R core", "G glow", "B ink"],
                "colorspace": "linear, sRGB OFF",
                "masks": {
                    "outer_core": "smoothstep(0.665,0.695,r)*(1-smoothstep(0.745,0.785,r))",
                    "inner_core": "smoothstep(0.385,0.405,r)*(1-smoothstep(0.450,0.480,r))",
                    "outer_glow": "smoothstep(0.585,0.665,r)*(1-smoothstep(0.780,0.930,r))",
                    "inner_glow": "smoothstep(0.290,0.385,r)*(1-smoothstep(0.510,0.600,r))",
                    "outer_ink": "smoothstep(0.640,0.675,r)*(1-smoothstep(0.775,0.820,r))",
                    "inner_ink": "smoothstep(0.360,0.388,r)*(1-smoothstep(0.472,0.510,r))",
                    "combine": "core=max(outer_core,0.78*inner_core); glow=max(outer_glow,0.55*inner_glow); ink=max(outer_ink,0.80*inner_ink)",
                },
                "opacity": {
                    "peak_alpha": 0.7732,
                    "formula": "1-(1-0.64*core*m)*(1-0.10*glow*m)*(1-0.30*ink*m), m=saturate(Magnitude*Pulse*Opacity)",
                    "center_alpha": 0.0,
                },
                "emissive_formula": "hot=lerp(Tint,TintInner,1-smoothstep(0.40,0.56,r)); col=lerp(InkTint,hot,saturate(1.15*core+0.35*glow)); col*=0.90+0.55*core",
            },
        },
        "field": {
            "actor": "BP_AESM_Field",
            "independent": True,
            "toggle": "component visibility or FieldOpacityScale=0; never coupled to BP_AESM_Ripple",
            "radius_m": D.FIELD_RADIUS_M,
            "radius_cm": D.FIELD_RADIUS_M * 100.0,
            "mesh": {"shell": "SM_AESM_Field_Sphere", "rings": "SM_AESM_Field_Ring"},
            "materials": {
                "shell": "M_AESM_Field_Shell",
                "ring": "M_AESM_Field_Ring (two instances with different RingTint/RingOpacity)",
            },
            "pulse": {
                "period_s": D.SHELL_PULSE_PERIOD,
                "amplitude_relative": D.SHELL_PULSE_AMPLITUDE,
                "formula": "1 + 0.12*sin(2*pi*t/2.4)",
                "t0_value": 1.0,
                "shell_opacity_range": [round(D.SHELL_OPACITY * (1 - D.SHELL_PULSE_AMPLITUDE), 5),
                                         round(D.SHELL_OPACITY * (1 + D.SHELL_PULSE_AMPLITUDE), 5)],
                "note": "opacity pulse only; radius fixed at 600 m",
            },
            "shell": {
                "parameters": {
                    "ShellTint": {"type": "vector3 linear", "default": vec(D.SHELL_TINT), "srgb_hex": D.SHELL_TINT_HEX},
                    "ShellOpacity": {"type": "scalar", "default": D.SHELL_OPACITY, "note": "initial 0.18"},
                    "PulseAmplitude": {"type": "scalar", "default": D.SHELL_PULSE_AMPLITUDE},
                    "PulsePeriod": {"type": "scalar", "default": D.SHELL_PULSE_PERIOD},
                    "PulsePhase": {"type": "scalar", "default": 0.0},
                    "FieldOpacityScale": {"type": "scalar", "default": 1.0, "range": [0, 1]},
                },
                "opacity_formula": "saturate(ShellOpacity * (1 + PulseAmplitude*sin(2*pi*Time/PulsePeriod + PulsePhase)) * FieldOpacityScale)",
                "preview_note": "preview displays one shell surface at 0.18; UE material is TwoSided and adds a faint rear surface when seen from outside",
            },
            "rings": {
                "count": 2,
                "rotation_about": "field local Z",
                "angular_speed_deg_s": D.RING_ANGULAR_SPEED_DEG,
                "direction": {"A": "+12 deg/s", "B": "-12 deg/s"},
                "initial_tilt_roll_deg": {"A": D.RING_A_ROLL_DEG, "B": D.RING_B_ROLL_DEG},
                "initial_yaw_deg": {"A": 0.0, "B": D.RING_B_YAW0_DEG},
                "ring_width_m": D.RING_WIDTH_M,
                "ring_outer_radius_m": D.FIELD_RADIUS_M,
                "ring_inner_radius_m": D.FIELD_RADIUS_M - D.RING_WIDTH_M,
                "ring_local_plane": "XY, normal +Z",
                "transform_order": "Rz(Yaw(t)) * Rx(Roll) applied to the ring plane",
                "opacity": {"A": D.RING_A_OPACITY, "B": D.RING_B_OPACITY},
                "tints": {
                    "A": {"linear": vec(D.RING_A_TINT), "srgb_hex": D.RING_A_TINT_HEX},
                    "B": {"linear": vec(D.RING_B_TINT), "srgb_hex": D.RING_B_TINT_HEX},
                },
                "pulse": "same 2.4 s opacity pulse as the shell",
                "parameters": {
                    "RingTint": "vector3 linear (per instance)",
                    "RingOpacity": "scalar (0.34 A / 0.26 B)",
                    "PulseAmplitude": 0.12,
                    "PulsePeriod": 2.4,
                    "PulsePhase": 0.0,
                    "FieldOpacityScale": 1.0,
                },
            },
        },
        "legacy_reference": {
            "assets": ["BP_AESM_Ripple", "M_AESM_Ripple", "SM_AESM_Ripple", "T_AESM_Ripple"],
            "old_mesh_uv_v": [0.0, 0.049805],
            "old_texture_size": [256, 512],
            "old_bounds_origin_cm": [-1.3113021850585938e-06, 19.876883506774902, -9.5367431640625e-07],
            "note": "analysis reference only; candidate material has its own normalised UV mesh",
        },
    }
    (PARAMS / "aesm_params.json").write_text(json.dumps(params, indent=2, ensure_ascii=False), encoding="utf-8")

    # 20 fps ripple timeline 0..3.0 s
    with (PARAMS / "ripple_timeline_20fps.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame", "t_s", "ripple_size", "ripple_magnitude", "outer_radius_preview_m", "visible"])
        for i in range(61):
            t = i / 20.0
            s, m = D.ripple_envelope(t)
            w.writerow([i, f"{t:.2f}", f"{s:.8f}", f"{m:.8f}",
                        f"{D.CARD_RADIUS_M * D.OUTER_RING_FRACTION * s:.4f}", int(m > 0)])

    with (PARAMS / "ripple_keyframes.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["t_s", "ripple_size", "ripple_magnitude", "outer_radius_preview_m", "visible"])
        w.writeheader()
        for row in keyframes:
            w.writerow(row)

    # field timeline 0..4.8 s (two pulse periods) at 20 fps
    with (PARAMS / "field_timeline_20fps.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame", "t_s", "pulse_factor", "shell_opacity", "ring_opacity_a", "ring_opacity_b",
                    "ring_yaw_a_deg", "ring_yaw_b_deg"])
        for i in range(97):
            t = i / 20.0
            p = float(D.field_pulse(t))
            w.writerow([i, f"{t:.2f}", f"{p:.8f}", f"{D.SHELL_OPACITY * p:.8f}",
                        f"{D.RING_A_OPACITY * p:.8f}", f"{D.RING_B_OPACITY * p:.8f}",
                        f"{float(D.field_ring_yaw_deg(t, 1)):.3f}",
                        f"{D.RING_B_YAW0_DEG + float(D.field_ring_yaw_deg(t, -1)):.3f}"])

    print("wrote", PARAMS / "aesm_params.json")
    print("wrote timelines")


if __name__ == "__main__":
    main()
