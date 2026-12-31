from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import sys

source = Path(__file__).resolve().parent
deliverables = source.parents[1]
project = deliverables.parent
archive = deliverables / "archive/r125-1"
base_path = archive / "AC8J35-Loader-Test-r125-1.zip"
visual_path = deliverables / "AC8J35-Loader-Test-r125A1-2-9.zip"
output = deliverables / "AC8J35-Loader-Test-r126.zip"
cache = project / "cache"
container = "AC8J35Registration_P"
header = "48238cb9992ed42900000006"
asset_chunks = {
    "21659e7fff72363600000001", "eb888e3a36d620cf00000001",
    "d46a5f91510d058600000001", "fce60e258813e17c00000001",
    "1acd602c9a2c55f200000001", "464ea8c895975be400000001",
    "089f9728186fb6b700000001",
}

def chunks(path):
    return {p.name: sha256(p.read_bytes()).digest() for p in (path / "raw/chunks").iterdir()}

base_chunks = chunks(cache / "r125cf_plus25")
visual_chunks = chunks(cache / "r125a1_2_9")
merged = chunks(cache / "r126")
assert merged.keys() - base_chunks.keys() == asset_chunks
assert {key for key, digest in base_chunks.items() if merged[key] != digest} == {header}
assert all(merged[key] == visual_chunks[key] for key in asset_chunks)
for path in (base_path, visual_path):
    expected = path.with_suffix(".zip.sha256").read_text().split()[0].lower()
    assert sha256(path.read_bytes()).hexdigest() == expected

sys.path.insert(0, str(project / "tools/lua_test"))
from lupa import LuaRuntime

with ZipFile(base_path) as base, ZipFile(visual_path) as visual:
    names = base.namelist()
    [script] = [name for name in names if name.endswith("/AC8J35/Scripts/xswl_launch_visuals.lua")]
    before = base.read(script)
    renderer = visual.read(script)
    audio_start = before.index(b'        log("r125A2 sound start')
    audio_end = before.index(b'        log(("r117 ray=', audio_start)
    sound = before[audio_start:audio_end]
    marker = b'        log(("ElectricBeam pooled segments='
    assert renderer.count(marker) == 1 and sound.count(b"PlaySound2D") == 1
    joined = renderer.replace(marker, sound + marker)
    assert joined.count(b"PlaySound2D") == 1 and joined.count(b"pcall(launcher.flash") == 1
    LuaRuntime().eval("function(code) assert(load(code)) end")(joined)
    replacements = {script: joined}
    for ext in ("utoc", "ucas"):
        filename = f"{container}.{ext}"
        [member] = [name for name in names if name.endswith("/AC8J35/" + filename)]
        assert base.read(member) == (cache / "r125cf_plus25/container" / filename).read_bytes()
        assert visual.read(member) == (cache / "r125a1_2_9/container" / filename).read_bytes()
        replacements[member] = (cache / "r126/container" / filename).read_bytes()
    with ZipFile(output, "x", ZIP_DEFLATED) as package:
        for name in names:
            package.writestr(name, replacements[name] if name in replacements else base.read(name))
    with ZipFile(output) as package:
        assert package.namelist() == names and package.testzip() is None
        assert {name for name in names if package.read(name) != base.read(name)} == replacements.keys()

(source / "xswl_launch_visuals.lua").write_bytes(joined)
(archive / "r125-1-to-r126.diff").write_text("".join(unified_diff(
    before.decode().splitlines(keepends=True), joined.decode().splitlines(keepends=True),
    "r125-1/xswl_launch_visuals.lua", "r126/xswl_launch_visuals.lua",
)), encoding="utf8")
output.with_suffix(".zip.sha256").write_text(
    f"{sha256(output.read_bytes()).hexdigest()}  {output.name}\n", encoding="ascii"
)
print("Verified accepted beam chunks, retained r125-1 chunks, audio merge, Lua and ZIP")
