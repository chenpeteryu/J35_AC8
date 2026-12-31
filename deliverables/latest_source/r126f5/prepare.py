import hashlib, json, shutil
from pathlib import Path
from zipfile import ZipFile
w=Path("J35_AC8/cache/r126f5")
with ZipFile("DeepSeek's Workspace/PL10_handoff.zip") as z:
    assert z.testzip() is None
    for row in json.loads(z.read("PL10_handoff/MANIFEST.json"))["files"]:
        data=z.read("PL10_handoff/"+row["path"])
        assert hashlib.sha256(data).hexdigest()==row["sha256"]
    for name in ("pl_10_missile.gltf","pl_10_missile.bin","pl_10_missile_c.png"):
        (w/"art"/name).write_bytes(z.read("PL10_handoff/model/"+name))
    (w/"art/T_PL10_D.png").write_bytes(z.read("PL10_handoff/textures_user_4k_Endfield/pl_10_missile_HIGH_c.png"))
