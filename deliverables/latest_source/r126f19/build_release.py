from copy import copy
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

source = Path(__file__).resolve().parent
deliverables = source.parents[1]
sys.path.insert(0, str(deliverables.parent / "tools/lua_test"))
from lupa import LuaRuntime

archive = deliverables / "archive/r126F17"
base = archive / "AC8J35-Loader-Test-r126F17.zip"
out = deliverables / "AC8J35-Loader-Test-r126F19.zip"
staged = deliverables.parent / "cache" / out.name
assert sha256(base.read_bytes()).hexdigest() == base.with_suffix(".zip.sha256").read_text().split()[0]
lua = LuaRuntime(encoding=None)
with ZipFile(base) as src:
    assert src.testzip() is None
    names = set(src.namelist())
    scripts = {file.relative_to(source).as_posix(): file.read_bytes()
               for file in (source / "Game").rglob("*.lua")}
    edits = {n: b for n, b in sorted(scripts.items())
             if n not in names or b.splitlines() != src.read(n).splitlines()}
    expected = {"main.lua"}
    assert {Path(n).name for n in edits} == expected
    diffs = []
    for n, b in edits.items():
        old = src.read(n).decode().splitlines(keepends=True) if n in names else []
        old = [line.replace("\r\n", "\n") for line in old]
        diffs.extend(unified_diff(old, b.decode().splitlines(keepends=True), "a/" + n if old else "/dev/null", "b/" + n))
    for n, b in scripts.items():
        lua.compile(b, name=n.encode(), mode=b"t")
    container = source / "gear_container"
    loader = "Game/Binaries/Win64/ue4ss/Mods/IoStoreLoaderMod/AC8J35"
    for extension in (".utoc", ".ucas"):
        name = loader + "/AC8J35Registration_P" + extension
        assert name in names
        edits[name] = (container / Path(name).name).read_bytes()
    for extension in (".utoc", ".ucas", ".pak"):
        file = container / ("J35GearNative_P" + extension)
        name = loader + "/" + file.name
        assert name not in names
        edits[name] = file.read_bytes()
    with ZipFile(staged, "w", compression=ZIP_DEFLATED) as dst:
        for info in src.infolist():
            n = info.filename
            dst.writestr(copy(info), edits[n] if n in edits else src.read(n))
        for n in edits.keys() - names:
            dst.writestr(n, edits[n])
    with ZipFile(staged) as dst:
        assert dst.testzip() is None
        assert set(dst.namelist()) == names | edits.keys()
        assert {n for n in names if src.read(n) != dst.read(n)} == edits.keys() & names
        assert all(dst.read(n) == b for n, b in edits.items())
(archive / "r126F17-to-r126F19.diff").write_text("".join(diffs), encoding="utf8", newline="")
staged.replace(out)
out.with_suffix(".zip.sha256").write_text(f"{sha256(out.read_bytes()).hexdigest()}  {out.name}\n", encoding="ascii")
print(out)
