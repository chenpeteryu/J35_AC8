"""Build AC8J35-Loader-Test-r126F38-XSWL.zip on top of r126F37.

The new candidate keeps every base member except
AC8J35/Scripts/xswl_launch_visuals.lua and adds one independent IoStore
container under IoStoreLoaderMod/XSWLBeam (loaded after AC8J35 because it is
unlisted in loadorder.txt).
"""
from __future__ import annotations

import difflib
import hashlib
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

S0 = Path(__file__).resolve().parent
D0 = S0.parents[1]
for _p in (D0.parent / "tools" / "lua_test", Path(r"E:\AceCombat Programs\J35_AC8\tools\lua_test")):
    if _p.is_dir():
        sys.path.insert(0, str(_p))
        break
from lupa import LuaRuntime

S = Path(__file__).resolve().parent
D = S.parents[1]
PROJECT = D.parent
BASE = D / "AC8J35-Loader-Test-r126F37.zip"
OUT = D / "AC8J35-Loader-Test-r126F38-XSWL.zip"
LUA = S / "xswl_launch_visuals.lua"
CONTAINER = S / "XSWLBeam_P.utoc"
CONTAINER_UCAS = S / "XSWLBeam_P.ucas"
RETOC = PROJECT / "tools" / "retoc-v0.1.5" / "retoc.exe"
LUA_SUFFIX = "/AC8J35/Scripts/xswl_launch_visuals.lua"
NEW_DIR = "Game/Binaries/Win64/ue4ss/Mods/IoStoreLoaderMod/XSWLBeam"
FIXED_ZIP_DATE = (2026, 12, 18, 16, 51, 0)


def write_member(archive, name, data):
    info = ZipInfo(name, date_time=FIXED_ZIP_DATE)
    info.compress_type = ZIP_DEFLATED
    info.external_attr = 0o600 << 16
    archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=3)


def main():
    assert BASE.is_file(), BASE
    sidecar = Path(str(BASE) + ".sha256")
    if sidecar.is_file():
        assert hashlib.sha256(BASE.read_bytes()).hexdigest().lower() == sidecar.read_text(encoding="utf-8-sig").split()[0].lower()
    assert CONTAINER.is_file() and CONTAINER_UCAS.is_file()
    if RETOC.is_file():
        subprocess.run([str(RETOC), "verify", str(CONTAINER)], check=True)
    new_lua = LUA.read_bytes()
    LuaRuntime().eval("function(code) assert(load(code)) end")(new_lua)
    with ZipFile(BASE) as z:
        assert z.testzip() is None
        names = z.namelist()
        data = {n: z.read(n) for n in names}
    [lua_member] = [n for n in names if n.endswith(LUA_SUFFIX)]
    old_lua = data[lua_member]
    new_members = {
        NEW_DIR + "/XSWLBeam_P.utoc": CONTAINER.read_bytes(),
        NEW_DIR + "/XSWLBeam_P.ucas": CONTAINER_UCAS.read_bytes(),
    }
    for n in new_members:
        assert n not in data
    tmp = OUT.with_suffix(OUT.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()
    with ZipFile(tmp, "w", ZIP_DEFLATED, compresslevel=3) as z:
        for n in names:
            write_member(z, n, new_lua if n == lua_member else data[n])
        for n, b in new_members.items():
            write_member(z, n, b)
    with ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(names) + 2
        changed = [n for n in names if z.read(n) != data[n]]
        assert changed == [lua_member], changed
        for n, b in new_members.items():
            assert z.read(n) == b
    tmp.replace(OUT)
    digest = hashlib.sha256(OUT.read_bytes()).hexdigest()
    Path(str(OUT) + ".sha256").write_text(f"{digest}  {OUT.name}\n", encoding="ascii")
    diff = "".join(difflib.unified_diff(
        old_lua.decode("utf-8").replace("\r\n", "\n").splitlines(True),
        new_lua.decode("utf-8").replace("\r\n", "\n").splitlines(True),
        "r126F37/" + lua_member, "r126F38-XSWL/" + lua_member,
    ))
    (D / "archive" / "r126F37").mkdir(parents=True, exist_ok=True)
    (D / "archive" / "r126F37" / "F37-F38-XSWL.lua.diff").write_text(diff, encoding="utf-8")
    print("OK", OUT.name, len(names) + 2, "members", digest)


if __name__ == "__main__":
    main()
