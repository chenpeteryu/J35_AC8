from pathlib import Path
import sys,hashlib,zipfile,difflib
S=Path(__file__).resolve().parent; D=S.parents[1];R=D.parent;A=D/'archive/r126F39'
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
z=zipfile.ZipFile(A/'AC8J35-Loader-Test-r126F39.zip')
def sha(b):return hashlib.sha256(b).hexdigest()
assert set(files)==set(z.namelist())
assert [n for n,p in files.items() if z.read(n)!=p.read_bytes()]==["Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/bay_visuals.lua"]
patch=[]
for n in sorted(set(files)|{x for x in z.namelist() if not x.endswith('/')}):
 a=z.read(n) if n in z.namelist() else b''
 b=files[n].read_bytes() if n in files else b''
 if a==b:continue
 if n.endswith('.lua'):patch.extend(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),'a/'+n,'b/'+n))
 else:patch.append(n+' '+(sha(a) if a else 'absent')+' -> '+(sha(b) if b else 'absent')+'\n')
assert not any('J35GearGraph' in n for n in files)
(A/'F39-F40.diff').write_text(''.join(patch),encoding='utf8')
out=D/'AC8J35-Loader-Test-r126F40.zip'
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as dest:
 for n,p in sorted(files.items()):dest.write(p,n)
with zipfile.ZipFile(out) as dest:
 assert dest.testzip()==None and set(dest.namelist())==set(files)
 for n,p in files.items():assert dest.read(n)==p.read_bytes()
h=sha(out.read_bytes())
Path(str(out)+'.sha256').write_text(h+'  '+out.name+'\n')
print(len(files),h)
