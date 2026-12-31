"""Offline candidate previews for F36-H1 / 02_AESM.

This is a software preview, NOT a UE render and NOT an in-game capture.
Fixed exposure (0 EV), fixed orthographic world scale, linear-light alpha
compositing, then the sRGB display transfer function.
"""
from __future__ import annotations

from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import aesm_design as D

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PREVIEW = OUT / "preview"
PREVIEW.mkdir(parents=True, exist_ok=True)

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
PANEL_W, PANEL_H = 600, 450
RIPPLE_WORLD_WIDTH = 40.0      # metres, fixed for every ripple view/frame
FIELD_WORLD_WIDTH = 1800.0     # metres, fixed for every field external frame


def _font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REG, size)


def to_u8(srgb):
    return (np.clip(srgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def display(linear, exposure_ev=D.EXPOSURE_EV):
    return to_u8(D.linear_to_srgb(np.clip(linear, 0.0, None) * (2.0 ** exposure_ev)))


# ----------------------------------------------------------------------------
# Backdrops
# ----------------------------------------------------------------------------
def make_background(kind, w=PANEL_W, h=PANEL_H):
    """Return an sRGB float image (h, w, 3) used as a readability backdrop."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)
    x = xx / max(w - 1, 1)
    y = yy / max(h - 1, 1)
    if kind == "dark":
        top = np.array([0.016, 0.027, 0.050])
        bottom = np.array([0.055, 0.083, 0.125])
        img = top[None, None, :] * (1 - y)[..., None] + bottom[None, None, :] * y[..., None]
        # faint horizon haze
        img += (0.018 * np.exp(-((y - 0.94) / 0.12) ** 2))[..., None] * np.array([0.4, 0.7, 1.0])
        rng = np.random.default_rng(20261218)
        for _ in range(160):
            sx = int(rng.integers(0, w))
            sy = int(rng.integers(0, int(h * 0.78)))
            v = float(rng.uniform(0.10, 0.42))
            img[sy, sx] += v * np.array([0.75, 0.88, 1.0])
        return np.clip(img, 0, 1)
    if kind == "day":
        top = np.array([0.47, 0.70, 0.89])
        bottom = np.array([0.91, 0.96, 0.99])
        img = top[None, None, :] * (1 - y)[..., None] + bottom[None, None, :] * y[..., None]
        # sun glow
        d2 = ((x - 0.78) ** 2 + (y - 0.20) ** 2)
        img += (0.22 * np.exp(-d2 / 0.022))[..., None] * np.array([1.0, 0.96, 0.86])
        # soft cloud bands
        for cx, cy, sx, sy, amp in [(0.22, 0.34, 0.22, 0.035, 0.10),
                                    (0.60, 0.48, 0.30, 0.040, 0.08),
                                    (0.85, 0.66, 0.20, 0.030, 0.06)]:
            img += (amp * np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2)))[..., None]
        return np.clip(img, 0, 1)
    if kind == "snow":
        top = np.array([0.65, 0.78, 0.89])
        bottom = np.array([0.90, 0.95, 0.98])
        img = top[None, None, :] * (1 - y)[..., None] + bottom[None, None, :] * y[..., None]
        # bright overcast ground below a soft horizon
        horizon = 0.58
        # restrained, high-frequency snow variation; keep it bright and even
        ground = (0.915 + 0.010 * np.sin(x * 23.0 + np.sin(y * 13.0))
                  + 0.008 * np.sin(x * 47.0 + y * 29.0)
                  + 0.006 * np.sin(x * 11.0 - y * 37.0))
        tint = np.array([0.97, 0.99, 1.0])
        ground_img = np.clip(ground, 0.88, 0.97)[..., None] * tint
        mask = np.clip((y - horizon) / 0.035, 0, 1)
        mask = mask * mask * (3 - 2 * mask)
        img = img * (1 - mask[..., None]) + ground_img * mask[..., None]
        return np.clip(img, 0, 1)
    raise ValueError(kind)


# ----------------------------------------------------------------------------
# Ripple renderer
# ----------------------------------------------------------------------------
def ripple_plane_radius_card(view, w, h):
    """Normalised radial coordinate (rho / 21 m) on the ripple card."""
    world_w = RIPPLE_WORLD_WIDTH
    world_h = world_w * h / w
    u = ((np.arange(w) + 0.5) / w - 0.5) * world_w
    v = (0.5 - (np.arange(h) + 0.5) / h) * world_h
    U, V = np.meshgrid(u, v)
    if view == "face":
        X, Z = U, V
    elif view == "oblique":
        elevation = math.radians(45.0)
        X, Z = U, V / math.cos(elevation)
    else:
        raise ValueError(view)
    rho = np.sqrt(X * X + Z * Z)
    return rho / D.CARD_RADIUS_M


def render_ripple_frame(age, view="face", bg="dark", w=PANEL_W, h=PANEL_H, legacy=False):
    bg_srgb = make_background(bg, w, h)
    size, magnitude = D.ripple_envelope(age)
    if magnitude <= 0.0:
        return to_u8(bg_srgb)
    r_card = ripple_plane_radius_card(view, w, h)
    if legacy:
        col, alpha = D.legacy_ripple_material(r_card, size, magnitude)
    else:
        col, alpha = D.ripple_material(r_card, size, magnitude, opacity=1.0, pulse=1.0)
    bg_lin = D.srgb_to_linear(bg_srgb)
    out_lin = bg_lin * (1.0 - alpha[..., None]) + col * alpha[..., None]
    return display(out_lin)


def ripple_label(age, view="face"):
    size, magnitude = D.ripple_envelope(age)
    radius = D.CARD_RADIUS_M * D.OUTER_RING_FRACTION * size
    view_cn = "正面" if view == "face" else "斜视 45°"
    return (f"t={age:.2f} s   size={size:.3f}   外环约 {radius:.1f} m   "
            f"强度 {magnitude * 100:.0f}%   {view_cn}")


def save_ripple_frames():
    times = [0.0, 0.5, 1.1, 1.65, 2.05, 2.5, 3.0]
    for view in ("face", "oblique"):
        for t in times:
            img = render_ripple_frame(t, view=view, bg="dark")
            Image.fromarray(img).save(PREVIEW / "ripple_frames" / f"ripple_{view}_t{t:.2f}s.png")
    return times


def save_contact_sheet(panels, labels, cols, title, subtitle, path, panel_w, panel_h,
                       label_h=34, header_h=66, gap=12, margin=14, label_size=18):
    rows = int(math.ceil(len(panels) / cols))
    width = margin * 2 + cols * panel_w + (cols - 1) * gap
    height = header_h + rows * (panel_h + label_h + gap) + margin - gap
    sheet = Image.new("RGB", (width, height), (16, 22, 33))
    draw = ImageDraw.Draw(sheet)
    draw.text((margin, 10), title, font=_font(24, True), fill=(240, 245, 252))
    draw.text((margin, 40), subtitle, font=_font(15), fill=(168, 184, 205))
    for idx, (panel, label) in enumerate(zip(panels, labels)):
        r, c = divmod(idx, cols)
        x = margin + c * (panel_w + gap)
        y = header_h + r * (panel_h + label_h + gap)
        if panel.size != (panel_w, panel_h):
            panel = panel.resize((panel_w, panel_h), Image.Resampling.LANCZOS)
        sheet.paste(panel, (x, y))
        draw.text((x + 2, y + panel_h + 5), label, font=_font(label_size), fill=(214, 224, 238))
    sheet.save(path)
    return path


def save_ripple_sheets(times):
    # main face sheet: 7 face frames + oblique key at 1.1 s
    panels, labels = [], []
    for t in times:
        panels.append(Image.fromarray(render_ripple_frame(t, "face", "dark")))
        labels.append(ripple_label(t, "face"))
    panels.append(Image.fromarray(render_ripple_frame(1.1, "oblique", "dark")))
    labels.append("t=1.10 s  size=0.423  外环约 6.4 m  强度 43%  斜视 45°")
    save_contact_sheet(
        panels, labels, 4,
        "AESM 拦截涟漪 · 固定正交尺度 40 m × 30 m · 固定曝光 0 EV",
        "原版 r73 时间曲线未改；外环 = 21 m × size × 0.72（旧预览口径，非实机实测）；0 / 2.5 / 3 s 帧与背景像素相同。",
        PREVIEW / "ripple_face_frames.png", 600, 450)

    # all-oblique sheet
    panels, labels = [], []
    for t in times:
        panels.append(Image.fromarray(render_ripple_frame(t, "oblique", "dark")))
        labels.append(ripple_label(t, "oblique"))
    save_contact_sheet(
        panels, labels, 4,
        "AESM 拦截涟漪 · 斜视 45°（同一世界尺度、同一曝光）",
        "平面局部 XZ，正面 +Y；只改变观察仰角，不改变 RippleSize / RippleMagnitude。",
        PREVIEW / "ripple_oblique_frames.png", 600, 450)


def save_readability_sheet():
    backgrounds = [("day", "日光"), ("snow", "雪地"), ("dark", "暗背景")]
    ages = [0.5, 1.1, 1.65]
    panels, labels = [], []
    for age in ages:
        for bg, name in backgrounds:
            panels.append(Image.fromarray(render_ripple_frame(age, "face", bg)))
            labels.append(f"{name}  ·  " + ripple_label(age, "face"))
    save_contact_sheet(
        panels, labels, 3,
        "AESM 涟漪可辨性 · 日光 / 雪地 / 暗背景（固定曝光、固定尺度）",
        "青蓝双环 + 深蓝分离边（ink）；中心与两环之间透明，峰值合成不透明度约 0.77，避让 HUD 中心区。",
        PREVIEW / "ripple_readability_day_snow_dark.png", 600, 450)


def save_hud_mock():
    bg = "day"
    panels, labels = [], []
    for age in (0.5, 1.65):
        frame = Image.fromarray(render_ripple_frame(age, "face", bg)).convert("RGBA")
        overlay = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        green = (125, 255, 170, 235)
        dark = (6, 28, 18, 180)
        # heading tape
        d.line([(190, 38), (410, 38)], fill=green, width=2)
        for i in range(0, 11):
            x = 190 + i * 22
            d.line([(x, 38), (x, 47 if i % 5 else 52)], fill=green, width=2)
        d.text((258, 10), "HDG 035", font=_font(18, True), fill=dark)
        d.text((260, 8), "HDG 035", font=_font(18, True), fill=green)
        # centre reticle
        d.ellipse([(300 - 26, 225 - 26), (300 + 26, 225 + 26)], outline=dark, width=5)
        d.ellipse([(300 - 26, 225 - 26), (300 + 26, 225 + 26)], outline=green, width=2)
        d.line([(300 - 48, 225), (300 - 12, 225)], fill=green, width=2)
        d.line([(300 + 12, 225), (300 + 48, 225)], fill=green, width=2)
        d.line([(300, 225 - 48), (300, 225 - 12)], fill=green, width=2)
        d.line([(300, 225 + 12), (300, 225 + 48)], fill=green, width=2)
        # radar
        d.ellipse([(38, 330), (128, 420)], outline=dark, width=5)
        d.ellipse([(38, 330), (128, 420)], outline=green, width=2)
        d.line([(83, 375), (113, 345)], fill=green, width=2)
        d.text((40, 300), "RADAR", font=_font(16, True), fill=green)
        # weapon block
        for j, txt in enumerate(["AESM  x2", "MSSL  x0", "GUN   x1"]):
            d.text((465, 335 + j * 24), txt, font=_font(17, True), fill=dark)
            d.text((463, 333 + j * 24), txt, font=_font(17, True), fill=green)
        frame = Image.alpha_composite(frame, overlay).convert("RGB")
        panels.append(frame)
        labels.append(f"HUD 示意 · {age:.2f}s · 外环 {21 * D.OUTER_RING_FRACTION * D.ripple_envelope(age)[0]:.1f} m · "
                      f"{D.ripple_envelope(age)[1] * 100:.0f}%")
    save_contact_sheet(
        panels, labels, 2,
        "AESM 涟漪 HUD 避让检查（示意 HUD，非游戏界面）",
        "示意图只检查中心瞄准区和读数的可读性；涟漪中空、双环细、峰值不透明度受控。未改动任何游戏 HUD/逻辑。",
        PREVIEW / "ripple_hud_mock.png", 600, 450)


# ----------------------------------------------------------------------------
# Legacy r73 reference / comparison
# ----------------------------------------------------------------------------
def save_old_vs_new():
    times = [0.5, 1.1, 1.65, 2.05]
    panels, labels = [], []
    for t in times:
        panels.append(Image.fromarray(render_ripple_frame(t, "face", "dark", legacy=True)))
        size, mag = D.ripple_envelope(t)
        labels.append(f"旧 r73 · {t:.2f}s · {21 * size * 0.72:.1f}m · {mag * 100:.0f}%")
    for t in times:
        panels.append(Image.fromarray(render_ripple_frame(t, "face", "dark", legacy=False)))
        size, mag = D.ripple_envelope(t)
        labels.append(f"候选 · {t:.2f}s · {21 * size * 0.72:.1f}m · {mag * 100:.0f}%")
    save_contact_sheet(
        panels, labels, 4,
        "旧 r73 方程 vs 候选（同一世界尺度 40 m、同一曝光；离线软件模型）",
        "旧方程取自 M_AESM_Ripple.uasset 的 RippleRadial / RippleOpacity 自定义节点；仅用于外观对比，不是 UE 运行验证。",
        PREVIEW / "ripple_old_vs_candidate.png", 480, 360, label_size=15)


def _plot_axes(draw, box, xlim, ylim, xticks, yticks, xlabel, ylabel, font, color=(180, 196, 214)):
    x0, y0, x1, y1 = box
    def X(v): return x0 + (v - xlim[0]) / (xlim[1] - xlim[0]) * (x1 - x0)
    def Y(v): return y1 - (v - ylim[0]) / (ylim[1] - ylim[0]) * (y1 - y0)
    for t in xticks:
        draw.line([(X(t), y0), (X(t), y1)], fill=(42, 55, 75), width=1)
        draw.text((X(t) - 12, y1 + 6), f"{t:g}", font=font, fill=color)
    for v in yticks:
        draw.line([(x0, Y(v)), (x1, Y(v))], fill=(42, 55, 75), width=1)
        draw.text((x0 - 44, Y(v) - 10), f"{v:g}", font=font, fill=color)
    draw.rectangle([(x0, y0), (x1, y1)], outline=(100, 118, 145), width=1)
    draw.text(((x0 + x1) / 2 - 40, y1 + 28), xlabel, font=font, fill=color)
    draw.text((x0 - 70, y0 - 28), ylabel, font=font, fill=color)
    return X, Y


def save_curve_comparison():
    w, h = 1400, 900
    img = Image.new("RGB", (w, h), (16, 22, 33))
    draw = ImageDraw.Draw(img)
    f24, f18, f15 = _font(24, True), _font(18, True), _font(14)
    draw.text((28, 18), "AESM 涟漪时间曲线对照 · 候选 = 原版 r73 曲线（未改）", font=f24, fill=(240, 245, 252))
    draw.text((28, 52), "时间 0–3 s；size 为材质 RippleSize；magnitude 为强度；外环半径按旧预览口径 21×size×0.72 仅作对照，非实机测量。",
              font=_font(15), fill=(168, 184, 205))

    t = np.linspace(0, 3.0, 601)
    size, mag = D.ripple_envelope(t)
    radius = D.CARD_RADIUS_M * D.OUTER_RING_FRACTION * size

    # magnitude chart
    box1 = (100, 130, 660, 470)
    X, Y = _plot_axes(draw, box1, (0, 3), (0, 1.05), [0, 0.5, 1.1, 1.65, 2.05, 2.5, 3.0],
                      [0, 0.25, 0.5, 0.75, 1.0], "时间 t / s", "强度", f15)
    pts = [(X(float(a)), Y(float(b))) for a, b in zip(t, mag)]
    draw.line(pts, fill=(90, 220, 255), width=3)
    for kt in (0, 0.5, 2.5, 3.0):
        sm, mm = D.ripple_envelope(kt)
        px, py = X(kt), Y(mm)
        draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(255, 190, 90))
        draw.text((px + 8, py - 24), f"{kt:.2f}s  {mm * 100:.0f}%", font=f15, fill=(255, 220, 160))
    draw.text((110, 90), "RippleMagnitude(t) = 0 → 1 → 0", font=f18, fill=(220, 230, 242))

    # radius chart
    box2 = (770, 130, 1330, 470)
    X2, Y2 = _plot_axes(draw, box2, (0, 3), (0, 16), [0, 0.5, 1.1, 1.65, 2.05, 2.5, 3.0],
                        [0, 4, 8, 12, 16], "时间 t / s", "外环半径 / m（对照口径）", f15)
    pts = [(X2(float(a)), Y2(float(b))) for a, b in zip(t, radius)]
    draw.line(pts, fill=(120, 255, 190), width=3)
    for kt in (0.5, 1.1, 1.65, 2.05, 2.5):
        sm, mm = D.ripple_envelope(kt)
        r = D.CARD_RADIUS_M * D.OUTER_RING_FRACTION * sm
        px, py = X2(kt), Y2(r)
        draw.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(255, 190, 90))
        draw.text((px + 8, py - 24), f"{r:.1f} m", font=f15, fill=(255, 220, 160))
    draw.text((780, 90), "外环半径对照（21 m × size × 0.72）", font=f18, fill=(220, 230, 242))

    # table of key times
    draw.text((28, 540), "关键帧数值（与预览标签一致）", font=f18, fill=(240, 245, 252))
    cols = ["t / s", "RippleSize", "强度", "外环 / m", "可见性"]
    xs = [40, 200, 370, 520, 700]
    for i, c in enumerate(cols):
        draw.text((xs[i], 575), c, font=f15, fill=(150, 180, 210))
    rows = [0.0, 0.5, 1.1, 1.65, 2.05, 2.5, 3.0]
    for j, kt in enumerate(rows):
        sm, mm = D.ripple_envelope(kt)
        r = D.CARD_RADIUS_M * D.OUTER_RING_FRACTION * sm
        vis = "完全消失（α=0）" if mm <= 0 else "可见"
        vals = [f"{kt:.2f}", f"{sm:.6f}", f"{mm * 100:.2f}%", f"{r:.3f}", vis]
        for i, v in enumerate(vals):
            draw.text((xs[i], 608 + j * 30), v, font=f15, fill=(215, 225, 240))
    draw.text((40, 835), "说明：0 s 与 2.5/3 s 虽然 size 非零，但 magnitude=0，材质 opacity=0；预览帧与纯背景逐像素一致。",
              font=_font(14), fill=(168, 184, 205))
    img.save(PREVIEW / "ripple_curve_comparison.png")


def save_field_pulse_curve():
    w, h = 1000, 420
    img = Image.new("RGB", (w, h), (16, 22, 33))
    draw = ImageDraw.Draw(img)
    draw.text((24, 14), "AESM 领域脉冲 · ShellOpacity = 0.18 × (1 + 0.12 sin(2πt/2.4))", font=_font(22, True), fill=(240, 245, 252))
    draw.text((24, 46), "t=0 时精确为 0.18；周期 2.4 s；仅透明度脉冲，不改变 600 m 半径。",
              font=_font(14), fill=(168, 184, 205))
    box = (90, 110, 950, 350)
    X, Y = _plot_axes(draw, box, (0, 4.8), (0.14, 0.22), [0, 0.6, 1.2, 1.8, 2.4, 3.0, 3.6, 4.2, 4.8],
                      [0.14, 0.16, 0.18, 0.20, 0.22], "时间 t / s", "壳层不透明度", _font(13))
    t = np.linspace(0, 4.8, 481)
    a = D.SHELL_OPACITY * D.field_pulse(t)
    pts = [(X(float(tt)), Y(float(aa))) for tt, aa in zip(t, a)]
    draw.line(pts, fill=(120, 220, 255), width=3)
    for kt in (0, 0.6, 1.2, 1.8, 2.4):
        aa = float(D.SHELL_OPACITY * D.field_pulse(kt))
        px, py = X(kt), Y(aa)
        draw.ellipse([(px - 4, py - 4), (px + 4, py + 4)], fill=(255, 190, 90))
    img.save(PREVIEW / "field_pulse_curve.png")


# ----------------------------------------------------------------------------
# Field renderer
# ----------------------------------------------------------------------------
def _normalize(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def _rot_x(angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)


def _rot_z(angle_rad):
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


def ring_normal(ring, t):
    """Ring plane normal in field-local space (UE-style Z-up, X forward, Y right)."""
    if ring == "A":
        roll, yaw = D.RING_A_ROLL_DEG, D.field_ring_yaw_deg(t, +1)
    else:
        roll, yaw = D.RING_B_ROLL_DEG, D.RING_B_YAW0_DEG + D.field_ring_yaw_deg(t, -1)
    n0 = np.array([0.0, 0.0, 1.0])              # local XY ring plane normal
    n = _rot_x(math.radians(roll)) @ n0
    n = _rot_z(math.radians(yaw)) @ n
    return _normalize(n)


def render_field_frame(t, bg="dark", w=PANEL_W, h=PANEL_H, enabled=True):
    bg_srgb = make_background(bg, w, h)
    if not enabled:
        return to_u8(bg_srgb)

    # fixed orthographic external schematic view
    world_w = FIELD_WORLD_WIDTH
    world_h = world_w * h / w
    u = ((np.arange(w) + 0.5) / w - 0.5) * world_w
    v = (0.5 - (np.arange(h) + 0.5) / h) * world_h
    U, V = np.meshgrid(u, v)

    cam_to_target = _normalize([0.35, -1.0, 0.45])   # centre -> camera direction
    f = -cam_to_target                              # ray direction (into scene)
    right = _normalize(np.cross(f, np.array([0.0, 0.0, 1.0])))
    up = _normalize(np.cross(right, f))
    Dfar = 5000.0
    O = (U[..., None] * right[None, None, :] + V[..., None] * up[None, None, :]
         - Dfar * f[None, None, :])

    R = D.FIELD_RADIUS_M
    pulse = float(D.field_pulse(t))
    shell_alpha = D.SHELL_OPACITY * pulse

    # Ray/sphere intersections (two-sided sphere => both near and far layers)
    b = 2.0 * np.sum(O * f[None, None, :], axis=-1)
    c = np.sum(O * O, axis=-1) - R * R
    disc = b * b - 4.0 * c
    hit_sphere = disc > 0.0
    sd = np.sqrt(np.maximum(disc, 0.0))
    t1 = (-b - sd) / 2.0
    t2 = (-b + sd) / 2.0
    hit1 = hit_sphere & (t1 > 0)
    hit2 = hit_sphere & (t2 > 0)

    # Preview uses ONE shell surface at 0.18 (the in-field camera sees one
    # inner surface).  The UE material stays TwoSided for robustness; from
    # outside it will add a very faint rear layer.
    layer_t = [np.where(hit1, t1, -1e9)]
    layer_a = [np.where(hit1, shell_alpha, 0.0)]
    layer_c = [D.SHELL_TINT]
    for ring, base_alpha, tint in (("A", D.RING_A_OPACITY, D.RING_A_TINT),
                                   ("B", D.RING_B_OPACITY, D.RING_B_TINT)):
        n = ring_normal(ring, t)
        denom = float(np.dot(f, n))
        if abs(denom) < 1e-8:
            layer_t.append(np.full((h, w), -1e9))
            layer_a.append(np.zeros((h, w)))
            layer_c.append(tint)
            continue
        tr = -(O @ n) / denom
        P = O + tr[..., None] * f[None, None, :]
        rad = np.sqrt(np.maximum(np.sum(P * P, axis=-1) - (P @ n) ** 2, 0.0))
        u_ring = (rad - (R - D.RING_WIDTH_M)) / D.RING_WIDTH_M
        inside = (tr > 0) & (u_ring >= 0) & (u_ring <= 1)
        edge = D._smoothstep(0.0, 0.18, u_ring) * (1.0 - D._smoothstep(0.82, 1.0, u_ring))
        a = np.where(inside, base_alpha * pulse * edge, 0.0)
        layer_t.append(np.where(inside, tr, -1e9))
        layer_a.append(a)
        layer_c.append(tint)

    ts = np.stack(layer_t, axis=-1)
    al = np.stack(layer_a, axis=-1)
    colors = np.stack(layer_c, axis=0)
    order = np.argsort(-ts, axis=-1)            # far -> near
    bg_lin = D.srgb_to_linear(bg_srgb)
    out = bg_lin.copy()
    for k in range(ts.shape[-1]):
        idx = order[..., k]
        a = np.take_along_axis(al, idx[..., None], axis=-1)[..., 0]
        col = colors[idx]
        out = out * (1.0 - a[..., None]) + col * a[..., None]
    return display(out)


def field_label(t):
    pulse = float(D.field_pulse(t))
    yaw_a = float(D.field_ring_yaw_deg(t, +1))
    yaw_b = float(-D.field_ring_yaw_deg(t, +1))
    return (f"{t:.1f}s  α={D.SHELL_OPACITY * pulse:.3f} "
            f"({pulse * 100:.0f}%)  A {yaw_a:+.0f}°  B {yaw_b:+.0f}°")


def save_field_sheets():
    times = [0.0, 0.6, 1.2, 1.8, 2.4]
    for bg, name in (("dark", "暗背景"), ("day", "日光")):
        panels, labels = [], []
        for t in times:
            panels.append(Image.fromarray(render_field_frame(t, bg=bg)))
            labels.append(field_label(t))
        save_contact_sheet(
            panels, labels, 5,
            f"AESM 领域外观 · {name} · 固定正交尺度 1800 m × 1350 m · 固定曝光",
            "600 m 球壳（单表面 0.18；UE 双面材质从外部会多一层很淡的背面），两反向环 12°/s，脉冲 2.4 s；与涟漪分离。",
            PREVIEW / f"field_frames_{bg}.png", 480, 360, label_size=15)

    # toggle off/on
    panels, labels = [], []
    for bg in ("dark", "day"):
        panels.append(Image.fromarray(render_field_frame(1.2, bg=bg, enabled=False)))
        labels.append(f"{bg} · 关闭")
        panels.append(Image.fromarray(render_field_frame(1.2, bg=bg, enabled=True)))
        labels.append(f"{bg} · 开启 t=1.2s")
    save_contact_sheet(
        panels, labels, 4,
        "AESM 领域独立开关 · 关闭 / 开启",
        "关闭 = 组件隐藏或 FieldOpacityScale=0；本预览仅演示美术图层可独立开关，不含游戏内开关逻辑。",
        PREVIEW / "field_toggle.png", 480, 360, label_size=15)


def save_field_gif():
    frames = []
    fps = 5
    duration = 30.0
    n = int(duration * fps)
    w, h = 480, 360
    for i in range(n):
        t = i / fps
        arr = render_field_frame(t, bg="dark", w=w, h=h)
        img = Image.fromarray(arr)
        d = ImageDraw.Draw(img)
        d.rectangle([(6, 6), (205, 32)], fill=(10, 16, 26))
        d.text((10, 8), f"t={t:5.2f}s  α={D.SHELL_OPACITY * float(D.field_pulse(t)):.3f}",
               font=_font(15, True), fill=(230, 240, 250))
        frames.append(img)
    pal = frames[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pframes = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    pframes[0].save(PREVIEW / "field_pulse_rotation.gif", save_all=True, append_images=pframes[1:],
                    duration=int(1000 / fps), loop=0, optimize=True, disposal=2)


def save_ripple_gif():
    fps = 20
    n = 61
    w, h = 480, 360
    for view, name in (("face", "ripple_face.gif"), ("oblique", "ripple_oblique.gif")):
        frames = []
        for i in range(n):
            t = i / fps
            arr = render_ripple_frame(t, view=view, bg="dark", w=w, h=h)
            frames.append(Image.fromarray(arr))
        # per-frame durations: hold the final fully disappeared frame for 0.6 s
        durations = [50] * (n - 1) + [600]
        pal = frames[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pframes = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
        pframes[0].save(PREVIEW / name, save_all=True, append_images=pframes[1:],
                        duration=durations, loop=0, optimize=True, disposal=2)


def main():
    (PREVIEW / "ripple_frames").mkdir(parents=True, exist_ok=True)
    times = save_ripple_frames()
    save_ripple_sheets(times)
    save_readability_sheet()
    save_hud_mock()
    save_old_vs_new()
    save_curve_comparison()
    save_field_pulse_curve()
    save_field_sheets()
    save_field_gif()
    save_ripple_gif()
    print("previews written to", PREVIEW)


if __name__ == "__main__":
    main()
