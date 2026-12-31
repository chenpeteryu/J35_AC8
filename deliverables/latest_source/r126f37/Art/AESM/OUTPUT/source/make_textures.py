"""Generate the candidate AESM ripple radial mask texture (T_AESM_Ripple_Radial).

Deliverable: 1024 x 8 RGB8, linear data (import with sRGB OFF, Masks/TC_RGBA8,
Clamp address, bilinear filter, no mipmaps).

Channels:
  R = bright ring core mask
  G = soft halo / glow mask
  B = dark separation ("ink") mask used for day/snow legibility
"""
from __future__ import annotations

from pathlib import Path
import json
import numpy as np
from PIL import Image

import aesm_design as D

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)


def main():
    table = D.ripple_profile_quantised()
    w = table.shape[0]
    rows = 8
    rgb = np.repeat(table[None, :, :], rows, axis=0)
    img = np.round(rgb * 255.0).astype(np.uint8)
    out = ASSETS / "T_AESM_Ripple_Radial.png"
    Image.fromarray(img, "RGB").save(out, optimize=True)

    meta = {
        "file": out.name,
        "size": [w, rows],
        "pixel_format": "RGB8, linear (sRGB OFF)",
        "channels": {"R": "ring core mask", "G": "soft glow mask", "B": "dark separation (ink) mask"},
        "address": "Clamp (X and Y)",
        "filter": "Bilinear (rows are identical)",
        "mip": "NoMipmaps",
        "radial_mapping": "column / 1023 = normalised profile radius; sample at V=0.5",
        "notes": "All rows identical so the shader can sample (r, 0.5); R/G/B are mask data, not colour.",
        "source": "aesm_design.ripple_profile_quantised()",
    }
    (ASSETS / "T_AESM_Ripple_Radial.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"wrote {out} {w}x{rows}")


if __name__ == "__main__":
    main()
