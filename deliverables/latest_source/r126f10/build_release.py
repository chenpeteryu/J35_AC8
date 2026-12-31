from copy import copy
from shutil import copy2
import os
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import mkdtemp
from zipfile import ZipFile
import struct
import sys

source = Path(__file__).resolve().parent
d = source.parents[1]
project = d.parent
sys.path.insert(0, str(project / "tools/lua_test"))
from lupa import LuaRuntime

archive = d / "archive/r126F9"
base = archive / "AC8J35-Loader-Test-r126F9.zip"
out = d / "AC8J35-Loader-Test-r126F10.zip"
work = Path(mkdtemp(prefix="r126f10-", dir=project / "cache"))
retoc = project / "tools/retoc-v0.1.5/retoc.exe"
container = "AC8J35Registration_P"
display_id = "36138ca52cadb97d00000001"
stage = work / "display-stage"
donor_container = work / "display.utoc"
env = dict(os.environ, TEMP=str(work), TMP=str(work),
           DOTNET_CLI_HOME=str(project / "cache/dotnet-home"),
           DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1")
env.setdefault("NUGET_PACKAGES", str(Path.home() / ".nuget/packages"))

def command(*args):
    run([retoc, *args], check=True, env=env)

def inventory(path):
    return {p.name: sha256(p.read_bytes()).digest() for p in (path / "chunks").iterdir()}

def display_imports(path):
    [header] = (path / "chunks").glob("*06")
    data = header.read_bytes()
    assert data[:8] == b"nCoI\x03\x00\x00\x00"
    count, = struct.unpack_from("<I", data, 16)
    package = bytes.fromhex(display_id[:16])
    index = data.index(package, 20, 20 + count * 8)
    assert (index - 20) % 8 == 0
    entry = 24 + count * 8 + 16 * ((index - 20) // 8)
    num, offset = struct.unpack_from("<II", data, entry)
    assert num == 7
    return data[entry + offset:entry + offset + num * 8]

run(["dotnet", "run", "--no-restore", "--project", project / "registration_builder",
     "-c", "Release", "--", project, "--display-only", stage], check=True, env=env)
copy2(project / "ac8_reference/scriptobjects.bin", stage)
command("to-zen", "--no-parallel", "--version", "UE5_4", stage, donor_container)

assert sha256(base.read_bytes()).hexdigest() == base.with_suffix(".zip.sha256").read_text().split()[0]
with ZipFile(base) as z:
    assert z.testzip() is None
    [toc] = [n for n in z.namelist() if n.endswith(f"/{container}.utoc")]
    members = {ext: toc.removesuffix(".utoc") + ext for ext in (".utoc", ".ucas")}
    for ext,name in members.items():
        (work / (container + ext)).write_bytes(z.read(name))
    command("unpack-raw", work / (container + ".utoc"), work / "base")
    before = inventory(work / "base")
    command("unpack-raw", donor_container, work / "display")
    before_display = work / "base/chunks" / display_id
    old = before_display.read_bytes()
    new = (work / "display/chunks" / display_id).read_bytes()
    # The generated blueprint changes two name hashes and three ASCII bytes only.
    changed = {index for index, (a, b) in enumerate(zip(old, new, strict=True)) if a != b}
    assert changed == set(range(164, 172)) | set(range(372, 380)) | {1492, 1511, 2190}
    assert b"w_lacm_a0/Model/SM_w_lacm_a0_Closed" in old
    assert b"w_lacm_r0/Model/SM_w_lacm_r0_Closed" in new
    assert display_imports(work / "base") == display_imports(work / "display")
    before_display.write_bytes(new)
    result = work / "out"
    result.mkdir()
    command("pack-raw", work / "base", result / (container + ".utoc"))
    command("verify", result / (container + ".utoc"))
    command("unpack-raw", result / (container + ".utoc"), work / "recheck")
    after = inventory(work / "recheck")
    assert before.keys() == after.keys()
    assert {id for id in before if before[id] != after[id]} == {display_id}
    assert (work / "recheck/chunks" / display_id).read_bytes() == new
    lua = LuaRuntime(encoding=None)
    scripts = {name: (source / name).read_bytes() for name in z.namelist() if name.endswith(".lua")}
    for name,data in scripts.items():
        lua.compile(data, name=name.encode(), mode=b"t")
    edits = {name:data for name,data in scripts.items() if data.splitlines() != z.read(name).splitlines()}
    assert {Path(n).name for n in edits} == {"main.lua", "wheel_alignment.lua", "hangar_mount_visuals.lua"}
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
(archive / "r126F9-to-r126F10.diff").write_text("".join(diff),encoding="utf8",newline="")
out.with_suffix(".zip.sha256").write_text(f"{sha256(out.read_bytes()).hexdigest()}  {out.name}\n",encoding="ascii")
print(out)
