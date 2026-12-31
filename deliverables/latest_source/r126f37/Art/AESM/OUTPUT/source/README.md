# 02_AESM candidate source

- `aesm_design.py` — curves, palette, radial masks, material equations, field pulse.
- `make_textures.py` — writes `assets/T_AESM_Ripple_Radial.png` (1024×8 linear RGB masks).
- `make_meshes.py` — writes the three candidate OBJs (cm, documented axes/UV).
- `make_params.py` — writes `params/aesm_params.json` and CSV timelines.
- `render_previews.py` — writes every offline preview/GIF in `../preview`.
- `verify_output.py` — self-check; writes `../preview/validation_report.md`.
- `reproduce.ps1` — runs the whole chain (including `check.py --return`).
- `materials/` — UE material spec, Custom-node HLSL, integration contract.
- `assets/` — the deliverable texture, OBJ meshes, and their metadata JSON.
- `ue/` — scripts used to author/compile/verify the UE 5.4.4 candidate materials in the isolated work project; built `.uasset` files are in `../ue/Content/F36H1_Candidate/`.

Run from this folder:

```powershell
python -B make_textures.py
python -B make_meshes.py
python -B make_params.py
python -B render_previews.py
python -B verify_output.py
python -B ..\..\check.py --return
```

All previews are offline software renders; see `../NOTES.md` for the validation boundary.
