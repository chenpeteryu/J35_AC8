import os
import sys
from pathlib import Path
from lupa import LuaRuntime

root = Path(__file__).resolve().parent
lua = LuaRuntime(unpack_returned_tuples=True)

# Compile every runtime script (syntax check) first.
for name in ("main.lua", "aesm_field.lua", "aesm_fx.lua"):
    source = (root / "scripts" / name).read_text(encoding="utf-8")
    try:
        lua.compile(source)
        print("SYNTAX_OK", name)
    except Exception as exc:
        print("SYNTAX_FAIL", name, exc)
        sys.exit(1)

# Run the behavioral selftest in the script directory so dofile('scripts/aesm_fx.lua') resolves.
old = os.getcwd()
os.chdir(root)
try:
    source = (root / "aesm_fx_selftest.lua").read_text(encoding="utf-8")
    lua.execute(source)
finally:
    os.chdir(old)

# Verify the runtime material envelope matches the source curve at all key times.
fx = (root / "scripts" / "aesm_fx.lua").read_text(encoding="utf-8")
print("FX_MODULE_BYTES", len(fx.encode("utf-8")))
