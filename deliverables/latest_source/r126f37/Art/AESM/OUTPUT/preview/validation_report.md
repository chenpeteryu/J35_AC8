# F36-H1 / 02_AESM 自检报告

结论：全部通过（40/40）

| 结果 | 检查项 |
|---|---|
| PASS | size(0.0) = 0.33333333 |
| PASS | magnitude(0.0) = 0.00000000 |
| PASS | size(0.5) = 0.34844898 |
| PASS | magnitude(0.5) = 1.00000000 |
| PASS | size(2.5) = 1.00000000 |
| PASS | magnitude(2.5) = 0.00000000 |
| PASS | size(3.0) = 1.00000000 |
| PASS | magnitude(3.0) = 0.00000000 |
| PASS | outer radius at 2.5 s = 15.120 m (preview convention) |
| PASS | peak ripple alpha = 0.7732 |
| PASS | alpha at magnitude 0 is exactly 0 |
| PASS | ripple centre alpha is exactly 0 |
| PASS | texture shape (8, 1024, 3) |
| PASS | texture rows are identical |
| PASS | ripple card Y=0 (no 19.88 cm offset) |
| PASS | ripple card radius = 2100.00 cm |
| PASS | ripple UV.y spans 0..1 (normalised radius) |
| PASS | ripple normals are +Y |
| PASS | face: t=0 frame equals background |
| PASS | face: t=2.5 frame equals background |
| PASS | face: t=3.0 frame equals background |
| PASS | face: t=2.5 and t=3.0 frames are identical |
| PASS | face: t=0.50 differs from background (26941 px) |
| PASS | face: t=1.10 differs from background (38395 px) |
| PASS | face: t=1.65 differs from background (65046 px) |
| PASS | face: t=2.05 differs from background (94518 px) |
| PASS | oblique: t=0 frame equals background |
| PASS | oblique: t=2.5 frame equals background |
| PASS | oblique: t=3.0 frame equals background |
| PASS | oblique: t=2.5 and t=3.0 frames are identical |
| PASS | oblique: t=0.50 differs from background (19187 px) |
| PASS | oblique: t=1.10 differs from background (27155 px) |
| PASS | oblique: t=1.65 differs from background (46174 px) |
| PASS | oblique: t=2.05 differs from background (66369 px) |
| PASS | field shell opacity at t=0 is exactly 0.18 |
| PASS | field pulse range is 0.1584..0.2016 |
| PASS | ring yaw at 2.4 s: A=28.8 deg, B=61.2 deg |
| PASS | ring A plane changes between t=0 and t=2.4 |
| PASS | field_toggle.png readable |
| PASS | no runtime files (.dll/.exe/.pak/.utoc/.ucas/.lua) in OUTPUT |

数值摘要：
```json
{
  "ripple_peak_alpha": 0.7732,
  "texture_shape": [
    8,
    1024,
    3
  ],
  "ripple_card_radius_cm": 2100.000005550057,
  "changed_px_face_0.50": 26941,
  "changed_px_face_1.10": 38395,
  "changed_px_face_1.65": 65046,
  "changed_px_face_2.05": 94518,
  "changed_px_oblique_0.50": 19187,
  "changed_px_oblique_1.10": 27155,
  "changed_px_oblique_1.65": 46174,
  "changed_px_oblique_2.05": 66369,
  "field_opacity_min": 0.15839999999999999,
  "field_opacity_max": 0.2016
}
```

说明：上述像素检查针对离线软件渲染帧；不是 UE/实机验证。
