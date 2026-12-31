"""F36-H1 / 01_XSWL — contact sheets, animation validation and MP4 encode.

Run with the system Python (Pillow required):
    python -B OUTPUT/source/build_sheets.py

Reads the Cycles frames from work/preview_cache/decay_frames and writes the
review sheets and the 3 s MP4 into OUTPUT/preview.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageStat

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
PREVIEW = OUT / "preview"
PACKAGE = OUT.parent
WORK = PACKAGE / "work" / "preview_cache"
FRAMES = WORK / "decay_frames"
SETTINGS = json.loads((HERE / "preview_settings.json").read_text(encoding="utf-8"))

BG = (8, 12, 20)
FG = (226, 234, 244)
MUTED = (150, 170, 190)


def font(size):
    for path in ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"):
        p = Path(path)
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def open_rgb(name):
    return Image.open(PREVIEW / name).convert("RGB")


def compose_grid(items, out_name, columns, cell_w, cell_h, label_h=30, pad=20, header_h=54, title=None):
    rows = (len(items) + columns - 1) // columns
    total_w = columns * cell_w + (columns + 1) * pad
    total_h = header_h + rows * (cell_h + label_h + pad) + pad
    canvas = Image.new("RGB", (total_w, total_h), BG)
    draw = ImageDraw.Draw(canvas)
    title_font = font(26)
    label_font = font(19)
    if title:
        draw.text((pad, 14), title, font=title_font, fill=FG)
    for index, (label, image) in enumerate(items):
        row, col = divmod(index, columns)
        x = pad + col * (cell_w + pad)
        y = header_h + row * (cell_h + label_h + pad)
        draw.text((x, y), label, font=label_font, fill=FG)
        resized = image.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        canvas.paste(resized, (x, y + label_h))
    canvas.save(PREVIEW / out_name, optimize=True)
    print("WROTE", out_name, canvas.size)


def luma_stats(image):
    gray = image.convert("L")
    stat = ImageStat.Stat(gray)
    return round(stat.mean[0], 4), round(stat.stddev[0], 4)


def main():
    PREVIEW.mkdir(parents=True, exist_ok=True)

    # ---- overview of dark/day side/oblique ------------------------------
    view_items = [
        ("TARGET · dark · side", open_rgb("dark_side.png")),
        ("TARGET · dark · oblique", open_rgb("dark_oblique.png")),
        ("TARGET · daylight · side", open_rgb("day_side.png")),
        ("TARGET · daylight · oblique", open_rgb("day_oblique.png")),
    ]
    compose_grid(
        view_items, "views_dark_day_sheet.png", columns=2, cell_w=820,
        cell_h=round(360 * 820 / 1720), title="F36-H1 · XSWL · same exposure (-0.5 EV, AgX Medium High Contrast)",
    )

    # ---- Halo on/off comparison -----------------------------------------
    halo_items = [
        ("Halo ON (target) · dark · side", open_rgb("dark_side.png")),
        ("Halo OFF · dark · side", open_rgb("halo_off_dark_side.png")),
        ("Halo ON (target) · dark · oblique", open_rgb("dark_oblique.png")),
        ("Halo OFF · dark · oblique", open_rgb("halo_off_dark_oblique.png")),
        ("Halo ON (target) · daylight · side", open_rgb("day_side.png")),
        ("Halo OFF · daylight · side", open_rgb("halo_off_day_side.png")),
        ("Halo ON (target) · daylight · oblique", open_rgb("day_oblique.png")),
        ("Halo OFF · daylight · oblique", open_rgb("halo_off_day_oblique.png")),
    ]
    compose_grid(
        halo_items, "halo_on_off_sheet.png", columns=2, cell_w=820,
        cell_h=round(360 * 820 / 1720),
        title="F36-H1 · XSWL · HaloOpacity 1.0 (target) vs 0.0 (M_Hidden equivalent)",
    )

    # closer look at the core where the halo contribution is easiest to see
    close_items = []
    for label, name in (("Halo ON (target) · 1.8x crop", "dark_side.png"),
                        ("Halo OFF · 1.8x crop", "halo_off_dark_side.png")):
        img = Image.open(PREVIEW / name).convert("RGB")
        img = img.crop((400, 100, 1160, 260)).resize((1368, 288), Image.Resampling.LANCZOS)
        close_items.append((label, img))
    compose_grid(
        close_items, "halo_on_off_closeup.png", columns=1, cell_w=1368,
        cell_h=288, title="F36-H1 · XSWL · core close-up, Halo on/off",
    )

    # ---- two-segment join overview --------------------------------------
    join_items = [
        ("TWO SEGMENTS · dark · side (seam at image centre, x=160 m)", open_rgb("join_dark_side.png")),
        ("TWO SEGMENTS · dark · oblique", open_rgb("join_dark_oblique.png")),
    ]
    compose_grid(
        join_items, "join_overview.png", columns=1, cell_w=1600,
        cell_h=round(360 * 1600 / 1720),
        title="F36-H1 · XSWL · two segments: A 0..160 m + B 160..320 m",
    )

    # ---- decay contact sheet and validation -----------------------------
    n = int(SETTINGS["animation"]["frames"])
    fps = int(SETTINGS["animation"]["fps"])
    missing = [f for f in range(n) if not (FRAMES / f"frame_{f:04d}.png").is_file()]
    if missing:
        raise FileNotFoundError(f"Missing decay frames: {missing[:8]} ...")

    wanted = [0, 12, 24, 36, 48, 60, 66, n - 1]
    decay_items = []
    for frame in wanted:
        img = Image.open(FRAMES / f"frame_{frame:04d}.png").convert("RGB")
        t = frame / fps
        decay_items.append((f"frame {frame:02d} · t={t:.2f} s", img))
    compose_grid(
        decay_items, "decay_contact_sheet.png", columns=2, cell_w=800,
        cell_h=round(SETTINGS["animation"]["height"] * 800 / SETTINGS["animation"]["width"]),
        title="F36-H1 · XSWL · 3.0 s decay (72 frames @ 24 fps) · smoothstep Fade 1 -> 0",
    )

    # ---- numeric fade / fully gone frame check --------------------------
    means = []
    for frame in range(n):
        img = Image.open(FRAMES / f"frame_{frame:04d}.png").convert("L")
        means.append(ImageStat.Stat(img).mean[0])
    first_image = Image.open(FRAMES / "frame_0000.png").convert("RGB")
    last_image = Image.open(FRAMES / f"frame_{n - 1:04d}.png").convert("RGB")
    first_mean, first_std = luma_stats(first_image)
    last_mean, last_std = luma_stats(last_image)
    tolerance = 0.75
    monotonic = all(b <= a + tolerance for a, b in zip(means, means[1:]))
    last_blank = last_std <= 0.75
    report = {
        "frame_count": n,
        "fps": fps,
        "duration_seconds": n / float(fps),
        "fade_curve": "smoothstep 1 -> 0 over frame/(frames-1)",
        "first_frame_mean_luma_8bit": first_mean,
        "first_frame_stddev_8bit": first_std,
        "last_frame_mean_luma_8bit": last_mean,
        "last_frame_stddev_8bit": last_std,
        "mean_luma_monotonic_decay": monotonic,
        "last_frame_blank_test_stddev_le_0.75": last_blank,
        "last_frame_note": "last frame is background only; Fade=0 makes all additive slots transparent",
    }
    (HERE / "animation_validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print("ANIMATION_CHECK", json.dumps(report, ensure_ascii=False))
    if not monotonic:
        raise RuntimeError("Mean luma did not decay monotonically")
    if not last_blank:
        raise RuntimeError("Last frame is not blank; fully disappeared frame check failed")

    # ---- encode 3 s MP4 -------------------------------------------------
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found on PATH; cannot encode decay_3s.mp4")
    mp4 = PREVIEW / "decay_3s.mp4"
    cmd = [
        ffmpeg, "-y", "-loglevel", "error", "-framerate", str(fps),
        "-start_number", "0", "-i", str(FRAMES / "frame_%04d.png"),
        "-frames:v", str(n), "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-crf", "16", "-preset", "slow", "-movflags", "+faststart", str(mp4),
    ]
    subprocess.run(cmd, check=True)
    if not mp4.is_file() or mp4.stat().st_size == 0:
        raise RuntimeError("MP4 encode failed")
    report["video"] = mp4.name
    report["video_bytes"] = mp4.stat().st_size
    (HERE / "animation_validation.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    manifest_path = HERE / "preview_manifest.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["generated_preview_files"] = sorted(
            p.name for p in PREVIEW.glob("*") if p.is_file()
        )
        manifest["animation"]["video"] = mp4.name
        manifest["animation"]["video_bytes"] = mp4.stat().st_size
        manifest["animation"]["validation"] = report
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    print("WROTE", mp4.name, mp4.stat().st_size)


if __name__ == "__main__":
    main()
