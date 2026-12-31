from copy import copy
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import mkdtemp
from zipfile import ZipFile
import math
import re
import struct
import sys

source = Path(__file__).resolve().parent
d = source.parents[1]
project = d.parent
sys.path.insert(0, str(project / "tools/lua_test"))
from lupa import LuaRuntime

archive = d / "archive/r126F8"
base = archive / "AC8J35-Loader-Test-r126F8.zip"
out = d / "AC8J35-Loader-Test-r126F9.zip"
work = Path(mkdtemp(prefix="r126f9-", dir=project / "cache"))
retoc = project / "tools/retoc-v0.1.5/retoc.exe"
container = "AC8J35Registration_P"
body_id = "24fafe62d5056bb200000001"
stations = {
    18: (66.474932, -122.250604, 202.967618),
    17: (66.468968, -122.187632, -202.906735),
}

def command(*args):
    run([retoc, *args], check=True)

def inventory(path):
    return {p.name: sha256(p.read_bytes()).digest() for p in (path / "chunks").iterdir()}

def normalized(v):
    norm = math.sqrt(sum(x*x for x in v))
    return tuple(x/norm for x in v)

def error(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, sum(x*y for x,y in zip(a,b))))))

def local_forward(q):
    x,y,z,w = normalized(q)
    return 1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)

samples = (source / "stock_rack_samples.log").read_text(encoding="utf8")
rotations = {}
for bone in stations:
    values = re.findall(rf"BN_MissileCover_{bone}=\([^)]*\)\(([^)]*)\)", samples)
    axes = [local_forward(tuple(map(float, value.split(",")))) for value in values]
    assert len(axes) == 13
    x,y,z = target = normalized(tuple(sum(v) for v in zip(*axes)))
    before = max(error((1,0,0), axis) for axis in axes)
    after = max(error(target, axis) for axis in axes)
    assert after < 1.2 and before > 3.0
    rotations[bone] = (math.degrees(math.atan2(z, math.hypot(x,y))),
                       math.degrees(math.atan2(y,x)), -90.0)
    print(f"BN_MissileCover_{bone}: {rotations[bone]}, max sample error {before:.2f} -> {after:.2f} deg")
assert sha256(base.read_bytes()).hexdigest() == base.with_suffix(".zip.sha256").read_text().split()[0]
with ZipFile(base) as z:
    assert z.testzip() is None
    [toc] = [n for n in z.namelist() if n.endswith(f"/{container}.utoc")]
    members = {ext: toc.removesuffix(".utoc") + ext for ext in (".utoc", ".ucas")}
    for ext,name in members.items():
        (work / (container + ext)).write_bytes(z.read(name))
    command("unpack-raw", work / (container + ".utoc"), work / "base")
    before = inventory(work / "base")
    body_file = work / "base/chunks" / body_id
    body = bytearray(body_file.read_bytes())
    expected = struct.pack("<3d", 0.0, 0.0, -90.0)
    for bone, origin in stations.items():
        marker = struct.pack("<3d", *origin)
        assert body.count(marker) == 1
        offset = body.index(marker) + 73
        assert body[offset:offset+24] == expected
        body[offset:offset+24] = struct.pack("<3d", *rotations[bone])
    body_file.write_bytes(body)
    result = work / "out"
    result.mkdir()
    command("pack-raw", work / "base", result / (container + ".utoc"))
    command("verify", result / (container + ".utoc"))
    command("unpack-raw", result / (container + ".utoc"), work / "recheck")
    after = inventory(work / "recheck")
    assert before.keys() == after.keys()
    assert {id for id in before if before[id] != after[id]} == {body_id}
    assert (work / "recheck/chunks" / body_id).read_bytes() == body
    lua = LuaRuntime(encoding=None)
    scripts = {name: (source / name).read_bytes() for name in z.namelist() if name.endswith(".lua")}
    for name,data in scripts.items():
        lua.compile(data, name=name.encode(), mode=b"t")
    edits = {name:data for name,data in scripts.items() if data.splitlines() != z.read(name).splitlines()}
    assert {Path(n).name for n in edits} == {"main.lua","pl10_mount_visuals.lua"}
    diff = []
    for name,data in sorted(edits.items()):
        diff.extend(unified_diff(z.read(name).decode().replace("\r\n","\n").splitlines(True),
            data.decode().splitlines(True), "a/"+name, "b/"+name))
    for ext,name in members.items():
        edits[name] = (result / (container + ext)).read_bytes()
    staged = work / out.name
    with ZipFile(staged,"w") as dest:
        for info in z.infolist():
            name = info.filename
            dest.writestr(copy(info), edits[name] if name in edits else z.read(name))
    with ZipFile(staged) as dest:
        assert dest.testzip() is None and dest.namelist() == z.namelist()
        assert {n for n in z.namelist() if z.read(n) != dest.read(n)} == edits.keys()
    staged.replace(out)
(archive / "r126F8-to-r126F9.diff").write_text("".join(diff),encoding="utf8",newline="")
out.with_suffix(".zip.sha256").write_text(f"{sha256(out.read_bytes()).hexdigest()}  {out.name}\n",encoding="ascii")
print(out)
