from copy import copy
from difflib import unified_diff
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

source = Path(__file__).resolve().parent
deliverables = source.parents[1]
sys.path.insert(0, str(deliverables.parent / "tools/lua_test"))
from lupa import LuaRuntime

archive = deliverables / "archive/r126"
base = archive / "AC8J35-Loader-Test-r126.zip"
handoff = deliverables / "J35-r125A1-2-9F3-Complete-Handoff.zip"
output = deliverables / "AC8J35-Loader-Test-r126F1.zip"
prefix = "Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/"
updated = {prefix + name for name in ("main.lua", "nuke_runtime.lua")}
added = {prefix + name for name in ("pl10_mount_visuals.lua", "special_mount_visuals.lua")}
handoff_source = "deliverables/latest_source/r125a1_2_9f3/"

def verify_checksum(path):
    expected = path.with_suffix(".zip.sha256").read_text(encoding="utf-8-sig").split()[0]
    assert sha256(path.read_bytes()).hexdigest().lower() == expected.lower(), path

def files(zip_file):
    names = zip_file.namelist()
    assert len(names) == len(set(names)), "Duplicate ZIP members"
    return {entry.filename for entry in zip_file.infolist() if not entry.is_dir()}

verify_checksum(base)
verify_checksum(handoff)
lua = LuaRuntime(encoding=None)
with ZipFile(base) as baseline, ZipFile(handoff) as transfer:
    assert baseline.testzip() is None and transfer.testzip() is None
    with ZipFile(BytesIO(transfer.read("deliverables/archive/r125A1-2-9/AC8J35-Loader-Test-r125A1-2-9.zip"))) as original, ZipFile(BytesIO(transfer.read("install/AC8J35-Loader-Test-r125A1-2-9F3.zip"))) as feature:
        assert original.testzip() is None and feature.testzip() is None
        original_files = files(original)
        feature_files = files(feature)
        base_files = files(baseline)
        assert feature_files - original_files == added
        assert not original_files - feature_files
        assert {name for name in original_files if original.read(name) != feature.read(name)} == updated
        assert not (added & base_files)
        for name in updated:
            assert baseline.read(name) == original.read(name), name
        replacements = {name: feature.read(name) for name in sorted(updated | added)}
        for name, content in replacements.items():
            assert content == transfer.read(handoff_source + name), name
        scripts = {name: replacements[name] if name in replacements else baseline.read(name)
                   for name in sorted(base_files | added) if name.endswith(".lua")}
        for name, content in scripts.items():
            lua.compile(content, name=name.encode(), mode=b"t")
        create_mounts = lua.execute(scripts[prefix + "special_mount_visuals.lua"])
        mock = transfer.read(handoff_source + "test_mount.lua")
        lua.execute(mock, create_mounts)
        diff = []
        for name, content in replacements.items():
            old = baseline.read(name).decode().splitlines(keepends=True) if name in updated else []
            diff.extend(unified_diff(old, content.decode().splitlines(keepends=True),
                                     "a/" + name if old else "/dev/null", "b/" + name))
        for name, content in scripts.items():
            local_file = source / name
            local_file.parent.mkdir(parents=True, exist_ok=True)
            local_file.write_bytes(content)
        (source / "test_mount.lua").write_bytes(mock)
        (archive / "r126-to-r126F1.diff").write_text("".join(diff), encoding="utf-8", newline="")
        staged = source / (output.name + ".tmp")
        with ZipFile(staged, "w") as merged:
            for entry in baseline.infolist():
                name = entry.filename
                merged.writestr(copy(entry), replacements[name] if name in updated else baseline.read(name))
            for name in sorted(added):
                merged.writestr(copy(feature.getinfo(name)), replacements[name])
        with ZipFile(staged) as merged:
            assert merged.testzip() is None
            assert files(merged) == base_files | added
            for name in files(merged):
                expected = replacements[name] if name in replacements else baseline.read(name)
                assert merged.read(name) == expected, name
        staged.replace(output)

digest = sha256(output.read_bytes()).hexdigest()
output.with_suffix(".zip.sha256").write_text(f"{digest}  {output.name}\n", encoding="ascii")
print(f"Verified {len(scripts)} Lua files and {len(base_files | added)} ZIP files")
print(digest)

