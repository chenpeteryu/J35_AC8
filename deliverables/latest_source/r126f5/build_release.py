from copy import copy
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import mkdtemp
from zipfile import ZipFile
import sys

source = Path(__file__).resolve().parent
d = source.parents[1]
project = d.parent
sys.path.insert(0, str(project / "tools/lua_test"))
from lupa import LuaRuntime

archive = d / "archive/r126F4"
base = archive / "AC8J35-Loader-Test-r126F4.zip"
out = d / "AC8J35-Loader-Test-r126F5.zip"
cache = project / "cache/r126f5"
work = Path(mkdtemp(prefix="merge-", dir=cache))
retoc = project / "tools/retoc-v0.1.5/retoc.exe"
container = "AC8J35Registration_P"
asset_ids = {
    "92265778b6f6d08700000001", "79d0356ab2cb34e900000001",
    "2899fb33f5ec0f9900000001", "2899fb33f5ec0f9900000002",
}
def command(*args):
    run([retoc, *args], check=True)

def inventory(path):
    return {p.name: sha256(p.read_bytes()).digest() for p in (path / "chunks").iterdir()}

assert sha256(base.read_bytes()).hexdigest() == base.with_suffix(".zip.sha256").read_text().split()[0]
with ZipFile(base) as z:
    assert z.testzip() is None
    [toc] = [n for n in z.namelist() if n.endswith(f"/{container}.utoc")]
    members = {ext: toc.removesuffix(".utoc") + ext for ext in (".utoc", ".ucas")}
    for ext, name in members.items():
        (work / (container + ext)).write_bytes(z.read(name))
    command("unpack-raw", work / (container + ".utoc"), work / "base")
    command("unpack-raw", cache / "cooked/PL10_P.utoc", work / "pl10")
    before = inventory(work / "base")
    donor = inventory(work / "pl10")
    for key in asset_ids:
        assert key in before and key in donor
        (work / "base/chunks" / key).write_bytes((work / "pl10/chunks" / key).read_bytes())
    result = work / "out"
    result.mkdir()
    command("pack-raw", work / "base", result / (container + ".utoc"))
    command("verify", result / (container + ".utoc"))
    command("unpack-raw", result / (container + ".utoc"), work / "recheck")
    after = inventory(work / "recheck")
    assert before.keys() == after.keys()
    assert {key for key in before if before[key] != after[key]} == asset_ids
    assert all(after[key] == donor[key] for key in asset_ids)
    lua = LuaRuntime(encoding=None)
    edits = {name: (source / name).read_bytes() for name in z.namelist() if name.endswith(".lua")}
    for name, data in edits.items():
        lua.compile(data, name=name.encode(), mode=b"t")
    edits = {name: data for name, data in edits.items() if data.splitlines() != z.read(name).splitlines()}
    assert {Path(n).name for n in edits} == {
        "main.lua", "pl10_mount_visuals.lua", "hangar_mount_visuals.lua",
        "special_mount_visuals.lua", "wheel_alignment.lua",
    }
    diff = []
    for name, data in sorted(edits.items()):
        diff.extend(unified_diff(z.read(name).decode().replace("\r\n", "\n").splitlines(True),
            data.decode().splitlines(True), "a/" + name, "b/" + name))
    for ext, name in members.items():
        edits[name] = (result / (container + ext)).read_bytes()
    staged = work / out.name
    with ZipFile(staged, "w") as dest:
        for info in z.infolist():
            name = info.filename
            dest.writestr(copy(info), edits[name] if name in edits else z.read(name))
    with ZipFile(staged) as dest:
        assert dest.testzip() is None and dest.namelist() == z.namelist()
        assert {n for n in z.namelist() if z.read(n) != dest.read(n)} == edits.keys()
        assert all(dest.read(n) == data for n, data in edits.items())
    staged.replace(out)
(archive / "r126F4-to-r126F5.diff").write_text("".join(diff), encoding="utf8", newline="")
out.with_suffix(".zip.sha256").write_text(f"{sha256(out.read_bytes()).hexdigest()}  {out.name}\n", encoding="ascii")
print(out)
