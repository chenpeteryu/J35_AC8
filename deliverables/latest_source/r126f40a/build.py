from pathlib import Path
import sys,hashlib,zipfile,difflib
S=Path(__file__).resolve().parent; D=S.parents[1];R=D.parent;A=D/'archive/r126F40'
sys.path.insert(0,str(R/'tools/lua_test'))
from lupa import LuaRuntime
lua=LuaRuntime()
P=S/'Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts'
files={p.relative_to(S).as_posix():p for p in (S/'Game').rglob('*') if p.is_file()}
for n,p in files.items():
 if n.endswith('.lua'):lua.compile(p.read_bytes())
def module(n):return lua.execute((P/(n+'.lua')).read_bytes())
m=(P/'main.lua').read_text(encoding='utf8')
r=lua.execute('local function flightVisible(a)return a:IsVisible() end\nlocal function primeHud()end\n'+m[m.index('local function rearm'):m.index('LoopInGameThreadWithDelay(25, function()',m.index('local function rearm'))]+'return rearm')
lua.execute((S/'test.lua').read_text(encoding='utf-8-sig'))(module('bay_visuals'),module('canopy_motion'),r,module('gear_motion'))
M=R/'parallel_development/F36-H1/04_Mounts'
lua=LuaRuntime()
lua.execute((M/'deliverables/test.lua').read_text())(module('pl10_mount_visuals'))
lua.execute((M/'SP/deliverables/test.lua').read_text())(*(module(n) for n in ['sp_rails','sp_scene','special_mount_visuals']))
print('tests passed')
z=zipfile.ZipFile(A/'AC8J35-Loader-Test-r126F40.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
def target(n):
 return n.replace('/IoStoreLoaderMod/AESM/','/IoStoreLoaderMod/AC8J35/').replace('/IoStoreLoaderMod/XSWLBeam/','/IoStoreLoaderMod/AC8J35/')

assert sha(Path(z.filename).read_bytes())=='8fc2bee03fef4772e91a14bdf86dbd9cc21544d6a3543c99f8b1d93bd8ec80da'
assert len(files)==len(z.namelist())==44
assert all(files[target(n)].read_bytes()==z.read(n) for n in z.namelist())
assets=[p for p in files.values() if p.suffix in ('.pak','.utoc','.ucas')]
assert len(assets)==15 and len({p.parent for p in assets})==1
assert len([p for p in assets if p.suffix=='.utoc' and p.with_suffix('.ucas').is_file()])==6
import difflib
def diff(x,y,n):
 return ''.join(difflib.unified_diff(x.splitlines(True),y.splitlines(True),'F40/'+n,'F40a/'+n))
(A/'F40-F40a.diff').write_text(diff(''.join(n+'\n' for n in sorted(z.namelist())),''.join(n+'\n' for n in sorted(files)),'paths')+diff((A/'source/build.py').read_text(encoding='utf-8-sig'),Path(__file__).read_text(encoding='utf-8-sig'),'build.py'),encoding='utf8')
out=D/'AC8J35-Loader-Test-r126F40a.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as dest:
 for n,p in sorted(files.items()):dest.write(p,n)
with zipfile.ZipFile(out) as dest:
 assert dest.testzip()==None and set(dest.namelist())==set(files)
 for n,p in files.items():assert dest.read(n)==p.read_bytes()
h=sha(out.read_bytes())
Path(str(out)+'.sha256').write_text(h+'  '+out.name+'\n')
print(len(files),h)
