from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from difflib import unified_diff
from hashlib import sha256
import sys

source=Path(__file__).resolve().parent
release=source.parents[1]
archive=release/"archive/r125C-PilotSeatCenter"
sys.path.insert(0,str(release.parent/"tools/lua_test"))
from lupa import LuaRuntime

raw=(source/"main.lua").read_bytes()
LuaRuntime().eval("function(code) assert(load(code)) end")(raw)
output=release/"AC8J35-Loader-Test-r126C-PilotForward.zip"
with ZipFile(archive/"AC8J35-Loader-Test-r125C-PilotSeatCenter.zip") as base:
    [member]=[n for n in base.namelist() if n.endswith("/AC8J35/Scripts/main.lua")]
    old=base.read(member)
    assert raw.decode().replace("597.255","572.255").replace("seat adjusted","seat cushion center").splitlines()==old.decode().splitlines()
    with ZipFile(output,"x",ZIP_DEFLATED) as z:
        for name in base.namelist():
            z.writestr(name,raw if name==member else base.read(name))
    with ZipFile(output) as z:
        assert z.testzip() is None and z.namelist()==base.namelist()
        assert [name for name in z.namelist() if z.read(name)!=base.read(name)]==[member]
(archive/"r125C-to-r126C.diff").write_text("".join(unified_diff(
    old.decode().splitlines(keepends=True),raw.decode().splitlines(keepends=True),"r125C/main.lua","r126C/main.lua")),encoding="utf8")
output.with_suffix(".zip.sha256").write_text(f"{sha256(output.read_bytes()).hexdigest()}  {output.name}\n",encoding="ascii")
print("PASS pilot X +25 cm, other code and package entries identical")
