"""Rebuild the F37+AESM runtime candidate package from the F37 baseline.

Inputs:
  deliverables/AC8J35-Loader-Test-r126F37.zip (+ .sha256)
  Game/ in this folder (AESM scripts + AESM_P.utoc/.ucas already updated)
Outputs:
  deliverables/AC8J35-Loader-Test-r126F37-AESM.zip (+ .sha256)

The AESM container itself is produced by the documented UE 5.4.4 Cook +
retoc staging flow; see README.md and evidence/.
"""
from pathlib import Path
import hashlib
import shutil
import sys
import tempfile
import zipfile

S = Path(__file__).resolve().parent
D = S.parents[1]
R = D.parent
BASE = D / 'AC8J35-Loader-Test-r126F37.zip'
OUT = D / 'AC8J35-Loader-Test-r126F37-AESM.zip'
NS = 'Game/Binaries/Win64/ue4ss/Mods/'
REPLACE = [
    NS + 'AESM/Scripts/main.lua',
    NS + 'AESM/Scripts/aesm_fx.lua',
    NS + 'AESM/Scripts/aesm_field.lua',
    NS + 'IoStoreLoaderMod/AESM/AESM_P.utoc',
    NS + 'IoStoreLoaderMod/AESM/AESM_P.ucas',
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    sidecar = Path(str(BASE) + '.sha256').read_text(encoding='utf-8-sig').split()[0].lower()
    assert sha(BASE) == sidecar, 'F37 baseline hash mismatch'
    with zipfile.ZipFile(BASE) as base:
        assert base.testzip() is None
        names = base.namelist()
        assert len(names) == 50
        assert NS + 'IoStoreLoaderMod/AESM/AESM_P.pak' not in names
        data = {name: base.read(name) for name in names}
    for name in REPLACE:
        assert name in data, 'missing baseline member ' + name
        src = S / name
        assert src.is_file(), 'missing branch file ' + str(src)
        data[name] = src.read_bytes()
    # No extra files: the branch is exactly F37 with the five AESM replacements.
    assert set(data) == set(names)

    # Lua syntax check with the pinned project lupa.
    sys.path.insert(0, str(R / 'tools/lua_test'))
    from lupa import LuaRuntime
    lua = LuaRuntime()
    for name in ('main.lua', 'aesm_fx.lua', 'aesm_field.lua'):
        lua.compile(data[NS + 'AESM/Scripts/' + name].decode('utf-8'))

    tmp = Path(tempfile.mkdtemp(dir=R / 'cache', prefix='aesm_runtime_'))
    stage = tmp / OUT.name
    with zipfile.ZipFile(stage, 'w', zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        for name in names:
            z.writestr(name, data[name])
    with zipfile.ZipFile(stage) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == 50
        for name in REPLACE:
            assert z.read(name) == data[name]
    stage.replace(OUT)
    Path(str(OUT) + '.sha256').write_text(sha(OUT) + '  ' + OUT.name + '\n', encoding='ascii')
    print('OK', sha(OUT), OUT)


if __name__ == '__main__':
    main()
