from copy import copy
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import mkdtemp
from zipfile import ZipFile

source = Path(__file__).resolve().parent
deliverables = source.parents[1]
project = deliverables.parent
work = Path(mkdtemp(prefix="r126f2-", dir=project / "cache"))
base = deliverables / "archive/r126F1/AC8J35-Loader-Test-r126F1.zip"
output = deliverables / "AC8J35-Loader-Test-r126F2.zip"
retoc = project / "tools/retoc-v0.1.5/retoc.exe"
tool = project / "cache/r126f2-tool/WeaponCopy.dll"

def convert(action, source_path, target):
    options = []
    if action == "to-legacy":
        for extension in (".utoc", ".ucas"):
            name = "global" + extension
            copyfile(project / "cache/j35_registration_iostore" / name, source_path.parent / name)
        options = ["--no-shaders"]
        source_path = source_path.parent
    run([retoc, action, "--version", "UE5_4", "--no-parallel", *options, source_path, target], check=True)

def verify(path):
    run([retoc, "verify", path], check=True)

assert sha256(base.read_bytes()).hexdigest() == base.with_suffix(".zip.sha256").read_text().split()[0]
with ZipFile(base) as original:
    assert original.testzip() is None
    replacements = {}
    for container in ("AC8J35Registration_P", "AESM_P"):
        [toc] = [name for name in original.namelist() if name.endswith(f"/{container}.utoc")]
        toc_path = Path(toc)
        dest = work / "input" / container / toc_path.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        for suffix in (".utoc", ".ucas"):
            name = toc_path.with_suffix(suffix).as_posix()
            dest.with_suffix(suffix).write_bytes(original.read(name))
            replacements[name] = work / "output" / container / dest.with_suffix(suffix).name
        convert("to-legacy", dest, work / "stage" / container)
    run(["dotnet", tool, source / "AC8J35_weapon_copy.json", work / "stage", "write"], check=True)
    (work / "output").mkdir(exist_ok=True)
    for name, target in replacements.items():
        if target.suffix == ".utoc":
            target.parent.mkdir(parents=True, exist_ok=True)
            convert("to-zen", work / "stage" / target.stem, target)
            original_toc = work / "input" / target.stem / target.name
            raw_base = work / "raw-input" / target.stem
            raw_new = work / "raw-output" / target.stem
            for toc_path, raw in ((original_toc, raw_base), (target, raw_new)):
                raw.parent.mkdir(exist_ok=True)
                run([retoc, "unpack-raw", toc_path, raw], check=True)
            weapons = json.loads((source / "AC8J35_weapon_copy.json").read_text(encoding="utf-8"))["weapons"]
            for weapon in weapons:
                is_aesm = weapon["weapon"] == "AESM"
                if is_aesm != (target.stem == "AESM_P"):
                    continue
                needle = weapon["text"]["zh-Hans"]["description"].encode("utf-16le")
                [chunk] = [p for p in (raw_new / "chunks").iterdir() if needle in p.read_bytes()]
                old_chunk = raw_base / "chunks" / chunk.name
                assert old_chunk.is_file() and needle not in old_chunk.read_bytes()
                copyfile(chunk, old_chunk)
            run([retoc, "pack-raw", raw_base, target], check=True)
            verify(target)
            convert("to-legacy", target, work / "readback" / target.stem)
    run(["dotnet", tool, source / "AC8J35_weapon_copy.json", work / "readback"], check=True)
    staged = work / output.name
    with ZipFile(staged, "w") as merged:
        for entry in original.infolist():
            name = entry.filename
            payload = replacements[name].read_bytes() if name in replacements else original.read(name)
            merged.writestr(copy(entry), payload)
    with ZipFile(staged) as merged:
        assert merged.testzip() is None and merged.namelist() == original.namelist()
        assert {name for name in original.namelist() if original.read(name) != merged.read(name)} == replacements.keys()
    staged.replace(output)
output.with_suffix(".zip.sha256").write_text(
    f"{sha256(output.read_bytes()).hexdigest()}  {output.name}\n", encoding="ascii"
)



