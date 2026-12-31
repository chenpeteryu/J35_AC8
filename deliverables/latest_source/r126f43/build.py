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
lua.globals().makeRails=module('sp_rails')
lua.execute("""
local old=os.clock
local time,count=0,0
os.clock=function() return time end
StaticFindObject=function() return {} end
local a={PlaneBodyMesh={GetNumChildrenComponents=function()return 0 end},
 GetAddress=function()return 4 end,GetFullName=function()return 'test' end,
 AddComponentByClass=function() count=count+1 end}
local run=makeRails(function()return {} end,function(v)return v~=nil end)
for i=1,100 do run(a,'Display') end
assert(count==1)
time=2.1
run(a,'Display')
assert(count==2)
os.clock=old
""")
print('tests passed')
src=(P/'nuke_runtime.lua').read_text(encoding='utf8')
spawn=src[src.index('spawnCloud = function'):src.index('        spawnSystem = function')].strip().rstrip(',')
lua.execute("""
local current,mat,deleted,disabled,broken={},true,false,{},false
local function load(p) assert(p=='/Game/NukeBaked/M_J35E1') return mat end
local function valid(x)return x end
local function log()end
local function destroy()deleted=true end
local function FName(s)return s end
local function component()
 return setmetatable({}, {__index=function(_,k)return function(_,v)
 if k=='SetFrameRate' then assert(v==24) end
 if k=='K2_SetWorldLocation' then assert(v.Z==69280) end
 if k=='Play' and broken then error('mock') end
 end end})
end
local blast={SetEmitterEnable=function(_,k,v)disabled[k]=not v end}
local """+spawn+"""
local p={X=0,Y=0,Z=30}
assert(spawnCloud(p,blast,288,24))
local n=0
for k,v in pairs(disabled)do assert(v and k:find('E_NUKE_Smoke')) n=n+1 end
assert(n==3)
broken=true
assert(not spawnCloud(p,blast,288,24) and deleted)
for k,v in pairs(disabled)do assert(not v)end
mat=false
assert(not spawnCloud(p,blast,288,24))
""")
print('cloud tests passed')
lua=LuaRuntime()
lua.execute((S/'registry_test.lua').read_text())(P.as_posix()+'/')
import subprocess
subprocess.run([sys.executable,'-B',str(S/'audit.py')],check=True)
base=zipfile.ZipFile(D/'archive/r126F42/AC8J35-Loader-Test-r126F42.zip')
def digest(f):
 h=hashlib.sha256()
 for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def core(n):return n.endswith(('.pak','.ucas','.utoc'))
assert {n for n in files if core(n)}=={n for n in base.namelist() if core(n)}
for n,p in files.items():
 if core(n):
  with base.open(n) as f,p.open('rb') as g:assert digest(f)==digest(g)
for version in (['F43R'] if '--native-only' in sys.argv else ['F43','F43R']):
 current=dict(files)
 main=(P/'main.lua').relative_to(S).as_posix()
 code=m
 if version=='F43R':
  current={n:p for n,p in current.items() if p.name not in ['hinge_geometry.lua','hinge_surfaces.lua']}
  assert m.count('local useHinges=true')==1
  code=m.replace('local useHinges=true','local useHinges=false')
  mount=next(n.rsplit('/',1)[0] for n in files if n.endswith('/AC8J35Registration_P.utoc'))
  expected={'J35Flight_P.pak','J35Flight_P.utoc','J35Flight_P.ucas','AC8J35Registration_P.ucas','AC8J35Registration_P.utoc'}
  assert {p.name for p in (S/'native').iterdir()}==expected
  for name in expected:current[mount+'/'+name]=S/'native'/name
 vm=LuaRuntime()
 vm.execute("""FName=function(x)return x end;Key={};RegisterKeyBind=function()end
 StaticFindObject=function()end;RegisterHook=function()end;NotifyOnNewObject=function()end
 FindFirstOf=function()end;callbacks={};LoopInGameThreadWithDelay=function(ms,f)table.insert(callbacks,f)end
 FindAllOf=function()return {} end;logs='';print=function(x) logs=logs..tostring(x) end""")
 vm.execute(code,name='@'+(P/'main.lua').as_posix())
 vm.execute('for _,cb in ipairs(callbacks) do cb() end')
 logs=vm.globals().logs
 assert '[AESM] v' in logs and 'FATAL' not in logs and ('control=native' in logs)==(version=='F43R'),logs
 print(version,'startup passed',len(current),flush=True)
 if '--test' in sys.argv:continue
 out=D/('AC8J35-Loader-Test-r126'+version+'.zip')
 with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n,p in sorted(current.items()):
   if n==main:z.writestr(n,code.encode())
   else:z.write(p,n)
 with zipfile.ZipFile(out) as z:
  assert len(z.namelist())==len(current) and set(z.namelist())==set(current)
  for n,p in current.items():
   if n==main:assert z.read(n)==code.encode()
   else:
    with z.open(n) as f,p.open('rb') as g:assert digest(f)==digest(g)
 with out.open('rb') as f:h=digest(f)
 Path(str(out)+'.sha256').write_text(h+'  '+out.name+'\n')
 print(version,h,flush=True)
