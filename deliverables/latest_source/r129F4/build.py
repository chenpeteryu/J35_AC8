from pathlib import Path
import sys,hashlib,zipfile,difflib
S=Path(__file__).resolve().parent; D=S.parents[1];R=D.parent;A=D/'archive/r129F4'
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
lua.execute((S/'pl.lua').read_text())(module('pl10_mount_visuals'))
lua.execute((S/'sp.lua').read_text())(*(module(n) for n in ['sp_rails','sp_scene','special_mount_visuals']))
lua.execute((S/'xswl_test.lua').read_text())(module('xswl_launcher'),module('xswl_config'))
g=(P/'gear_motion.lua').read_text(encoding='utf8')
LuaRuntime().execute("""
local valid=function(x)return x~=nil end
local FName=function(x)return x end
local StaticFindObject=function()return {ComposeRotators=function(_,b,r)return r end}end
local x,angles=0,{}
local noop=function() end
local s={actor={K2_GetActorLocation=function()return {X=x,Y=0,Z=0}end,GetActorForwardVector=function()return {X=1,Y=0,Z=0} end},
clip={GetNumMaterials=function()return 0 end},pose={CopyPoseFromSkeletalComponent=noop,DoesSocketExist=function()return true end,
GetBoneRotationByName=function()return {Pitch=0,Yaw=0,Roll=0}end,SetBoneRotationByName=function(_,key,r)angles[key]=r.Pitch end}}
""" + g[g.index('local function spin('):g.index('local function sample(')] + """
assert(not spin(s,true));x=math.pi*28.4166;assert(spin(s,true))
assert(math.abs(angles.J35_Gear_wheel_c-180)<0.001 and angles.J35_Gear_wheel_l==angles.J35_Gear_wheel_r and angles.J35_Gear_wheel_l>180)
x=5000;assert(not spin(s,true));assert(not spin(s,false) and not s.lastPoint)
print("PASS rolling distance, radii, teleport and reset")
""")
LuaRuntime().execute("""
local meshPrefix=""
local mesh={Sockets={GetArrayNum=function(self)return #self end},GetAddress=function()return 10 end}
local function load()return mesh end
local function valid(x)return x~=nil end
local function StaticConstructObject()return {} end
local function StaticFindObject()return {} end
local function FName(x)return {ToString=function()return x end}end
for i=1,2 do mesh.Sockets[i]={SocketName=FName("SOC_Msl_0"..i),RelativeRotation={Pitch=i,Yaw=2,Roll=-90}} end
"""+m[m.index("local bodySockets"):m.index("local previousVisualError")]+m[m.index("local function configureBodySockets"):m.index("local function hideScenePart")]+"""
configureBodySockets();configureBodySockets()
assert(#mesh.Sockets==6)
for i=1,4 do
 local r=mesh.Sockets[i]
 assert(r.RelativeRotation.Pitch==(i-1)%2+1 and math.abs(r.RelativeLocation.X-(i<=2 and 66.6831 or 86.1548))<.001)
end
print("PASS PL10 overrides, orientation and socket count")
""")
import json
old=D/'archive/r129F3/source'
meta=json.loads((old/'manifest.json').read_text())
def sha(data):return hashlib.sha256(data).hexdigest()
lua=LuaRuntime()
lua.globals().esys=module('esys')
lua.execute((S/'esys_test.lua').read_text(encoding='utf-8-sig'))
lua.execute(m[m.index('local readyCounts'):m.index('local xswlHudPropertyReady')]+"""
for name,wanted in pairs({BP_PL10_C=4,BP_XSWL_C=1,BP_NUKE_C=1,BP_AESM_C=2}) do
 local c={MaxLoadedCount=2,GetClass=function(self)return self end, GetFName=function(self)return self end,ToString=function()return name end}
 readyPolicy(c);readyPolicy(c);assert(c.MaxLoadedCount==wanted)
end
""")
reg=(P/'registration.lua').read_text(encoding='utf8')
block=reg[reg.index('            if entry.name=="DT_LiveAircraft"'):reg.index('            local directory = "/Game/Datatables/" .. entry.dir')]
lua.execute('local entry,row={name="DT_LiveAircraft"},{} '+block+' assert(row.bIsCarrierBasedPlane); entry.name="DT_Skin";row={}; '+block+' assert(row.bIsCarrierBasedPlane==nil)')
assert set(files)=={r['name'] for r in meta['files']}
changes=[]
for r in meta['files']:
 n=r['name']
 assert sha((old/n).read_bytes())==r['sha256']
 h=sha(files[n].read_bytes())
 if h!=r['sha256']: changes.append(n)
 r['sha256']=h
assert sorted(Path(n).name for n in changes)==['main.lua','special_mount_visuals.lua']
gate=m[m.index('local enableEodas='):m.index('local function traceXswlLoadout')]
for active in ['true','false']:
 LuaRuntime().execute("""
local n,time,ok=0,0,false
local xswlActors,directory={},''
local function dofile()return {install=function()n=n+1 end}end
local function valid(o)return o~=nil end
local function updateWeaponHud()return ok end
local a={IsLocallyControlled=function()return true end,IsPlayerControlled=function()return true end,
 GetAddress=function()return 1 end,GetFullName=function()return '/Ingame/' end,GetGameTimeSinceCreation=function()return time end}
a.PlayerWeaponActivator=a;a.EquippedWeapons=a
""" + gate.replace('enableEodas=true','enableEodas='+active)+"""
primeHud(a);time=6;primeHud(a);assert(n==0);ok=true;time=7;primeHud(a);time=9;primeHud(a)
assert(n==(enableEodas and 1 or 0))
""")
if '--build' in sys.argv:
 out=D/'AC8J35-r129F4.zip'
 with zipfile.ZipFile(out,'w') as z:
  for r in meta['files']:
   n=r['name']; info=zipfile.ZipInfo(n,tuple(r['date']))
   info.create_system=r['system'];info.external_attr=r['attr']
   z.writestr(info,files[n].read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=2)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and len(z.namelist())==len(files)
  for n in files:assert z.read(n)==files[n].read_bytes()
 h=sha(out.read_bytes())
 Path(str(out)+'.sha256').write_text(h+'  '+out.name+'\n')
 (S/'manifest.json').write_text(json.dumps(dict(version='r129F4',sha256=h,files=meta['files']),indent=2))
 (A/'release.diff').write_text(''.join(''.join(difflib.unified_diff((old/n).read_text(encoding='utf8').splitlines(True),files[n].read_text(encoding='utf8').splitlines(True),'r129F3/'+n,'r129F4/'+n)) for n in changes if n.endswith(".lua")))
 with (A/'release.diff').open('a',encoding='utf8') as f:
  for n in ['checkbay.py','sp.lua','native.py','esys_test.lua','test.lua','build.py','README.md']:
   prev=(old/n).read_text(encoding='utf-8-sig') if (old/n).exists() else ''
   f.writelines(difflib.unified_diff(prev.splitlines(True),(S/n).read_text(encoding='utf-8-sig').splitlines(True),'r129F3/'+n,'r129F4/'+n))
 alt=D/'AC8J35-r129F4-NoEODAS.zip'
 key=(P/'main.lua').relative_to(S).as_posix()
 with zipfile.ZipFile(out) as z,zipfile.ZipFile(alt,'w') as b:
  for item in z.infolist():
   data=z.read(item)
   if item.filename==key:data=data.replace(b'local enableEodas=true',b'local enableEodas=false')
   b.writestr(item,data,compresslevel=2)
 with zipfile.ZipFile(alt) as b:
  assert b.testzip() is None and set(b.namelist())==set(files)
  assert [k for k in files if files[k].read_bytes()!=b.read(k)]==[key]
  lua.compile(b.read(key))
 Path(str(alt)+'.sha256').write_text(sha(alt.read_bytes())+'  '+alt.name+chr(10))
 print(h,out.stat().st_size)
print('tests passed')
