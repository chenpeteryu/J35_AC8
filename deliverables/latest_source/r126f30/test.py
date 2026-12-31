from pathlib import Path
import sys, json
p=Path(__file__).resolve().parent
root=p.parents[2]
sys.path.insert(0,str(root/'tools/lua_test'))
from lupa import LuaRuntime
lua=LuaRuntime()
lua.globals().factory=lua.execute(next((p/'Game').rglob('canopy_motion.lua')).read_text())
lua.execute("""
function FName(n) return n end
function StaticFindObject() return {} end
function LoopInGameThreadWithDelay(_,f) tick=f end
function FindAllOf() return {} end
local time,angle,hidden,plays,pos=0,0,false,0,nil
local glass,assigned={},nil
local body={GetMaterialIndex=function() return 7 end,GetMaterial=function() return glass end,IsVisible=function() return true end,DoesSocketExist=function() return true end,
GetSocketTransform=function() 
return {Translation={X=559.21466-66.11768*angle/36},Rotation={Z=0,W=1}} end,
HideBoneByName=function() hidden=true end,UnHideBoneByName=function() hidden=false end}
local clip=setmetatable({SetMaterial=function(_,i,m) assert(i==2) assigned=m end,Play=function() plays=plays+1 end,SetPosition=function(_,x) pos=x end},{__index=function() return function() end end})
local actor={PlaneBodyMesh=body,GetAddress=function() return 1 end,GetFullName=function() return 'test' end,
GetGameTimeSinceCreation=function() return time end,AddComponentByClass=function() return clip end}
local watch=factory(function() return {GetPlayLength=function() return 10/3 end} end,function(x) return x~=nil end)
watch(actor)
tick() assert(not hidden)
angle=36 tick() assert(assigned==glass and hidden and pos<0.00001)
angle=35 tick() assert(pos>0 and pos<0.1)
angle=18 tick() assert(plays==1)
angle=0 time=3.4 tick() assert(not hidden and pos==10/3 and plays==1)
angle=1 tick() angle=2 tick() angle=20 tick() assert(plays==2)
body.IsVisible=function() return false end tick() assert(not hidden)
""")
report=json.loads((p/'native-gear-reference-contract.json').read_text())
assert report['count']==50 and report['parent_mismatches']==0 and report['max_translation_error_cm']<2
data=json.loads((p/'ue_gear_native_import_report.json').read_text())
assert data['bones']==104
import math
bottom=[]
for n,pts in data['intermediate_wheel_bone_cm'].items():
 x,y,z=pts[-1]
 a=math.radians(1.894)
 bottom.append(z*math.cos(a)-x*math.sin(a)-(28.4166 if n.endswith('_c') else 41.2577))
print('Estimated display tire bottom (cm):',bottom)
assert abs(bottom[1]-bottom[2])<0.1 and max(bottom)-min(bottom)<0.05
lua.globals().gear=lua.execute(next((p/'Game').rglob('gear_motion.lua')).read_text())
lua.globals().pl=lua.execute(next((p/'Game').rglob('pl10_mount_visuals.lua')).read_text())
lua.execute("""
local steps,mode,rate,ground,texture=0,0,0,true,nil
local valid=function(x) return x~=nil end
local load=function(path) return {GetPlayLength=function() return 2 end,path=path} end
local g={IsVisible=function() return true end,GetAddress=function() return 2 end,
SetAnimationMode=function(_,m) mode=m end,GetAnimationMode=function() return mode end,
SetAnimation=function() end,Stop=function() end,SetPosition=function(_,v) steps=steps+1 pos=v end}
local a={LandingGearOnMesh=g,GetAddress=function() return 1 end,GetGearDownRate=function() return rate end,
IsOnGround=function() return ground end,GetGameTimeSinceCreation=function() return 1 end}
a.IsPlayerControlled=function() return true end
local old={SetHiddenInGame=function(self,v) self.bHiddenInGame=v end}
a.LandingGearOnMesh=old
a.PlaneBodyMesh={IsVisible=function() return true end}
a.GetFullName=function() return "test" end
a.AddComponentByClass=function() return g end
setmetatable(g,{__index=function() return function() end end})
local watch=gear(load,valid)
watch(a)
assert(old.bHiddenInGame)

tick() tick() assert(steps==1 and pos==2)
local clock=1
a.GetGameTimeSinceCreation=function() return clock end
ground=false rate=0
for i=1,20 do clock=clock+0.1 tick() if i<20 then assert(pos>0 and pos<2) end end
assert(pos<0.0001)
ground=true rate=1
for i=1,21 do clock=clock+0.1 tick() end
assert(pos==2)
local other=setmetatable({GetAddress=function() return 99 end,IsPlayerControlled=function() return false end},{__index=a})
ground=false rate=0
watch(other)
assert(pos==2)
clock=clock+.1 tick() assert(pos>0 and pos<2)
local landing=gear(load,function(x) return x~=nil and x~=retired end)
landing(a)
assert(pos==0)
retired=a
landing(other)
assert(pos==0)
for i=1,21 do
    local prev=pos
    clock=clock+.1 tick()
    assert(pos>=prev and pos-prev<.101)
end
assert(pos==2)
local display={GetAddress=function() return 3 end,GetFullName=a.GetFullName,PlaneBodyMesh=a.PlaneBodyMesh,
LandingGearOnMesh=old,AddComponentByClass=a.AddComponentByClass}
assert(watch(display,true)==g and pos==2)
local n={GetNumChildrenComponents=function() return 0 end}
a.RootComponent=n a.PlaneBodyMesh=n
local mesh={StaticMesh={GetFName=function() return {ToString=function() return 'SM_PL10' end} end},
GetAddress=function() return 33 end,GetMaterial=function() end,GetNumChildrenComponents=n.GetNumChildrenComponents,
CreateDynamicMaterialInstance=function() return {GetAddress=function() return 56 end,
SetTextureParameterValue=function(_,key,value) texture=value.path end} end}
local proj={GetAddress=function() return 5 end,GetOwner=function() return a end,GetInstigator=function() end,
RootComponent={GetNumChildrenComponents=function() return 1 end,GetChildComponent=function() return mesh end}}
FindAllOf=function() return {proj} end
pl(load,valid)(a,{})
assert(texture=='/Game/Mods/PL10/Textures/T_PL10_D')
""")
src=next((p/'Game').rglob('main.lua')).read_text()
lua.globals().settle=lua.execute('local function watchGear(a) return a.LandingGearOnMesh end local function valid(v) return v~=nil end\n'+src[src.index('local function settleDisplay'):src.index('local function applyHangarVisuals')]+'return settleDisplay')
lua.execute("""
local floor=3
function StaticFindObject() return {LineTraceSingle=function(_,actor,v,b,ch,complex,ignore,draw,hit)
 hit.ImpactNormal={Z=1}
 hit.ImpactPoint={Z=type(floor)=='number' and floor or v.Y}
 return true end} end
local g={IsVisible=function() return true end,DoesSocketExist=function() return true end,
GetSocketTransform=function(_,bone)
 local key=bone:sub(-1)
 if key=='c' then return {Translation={X=400,Y=0,Z=33.4166}} end
 return {Translation={X=-125,Y=key=='l' and -176 or 176,Z=39.2577}} end}
local loc,rot
local a={LandingGearOnMesh=g,K2_GetActorLocation=function() return {X=0,Y=0,Z=247} end,
K2_GetActorRotation=function() return {Pitch=0,Yaw=0} end,
K2_SetActorLocationAndRotation=function(_,v,q) loc=v rot=q end}
assert(settle(a) and math.abs(loc.Z-250.33333)<.01 and rot.Pitch<0)
floor=false assert(settle(a) and loc.Z==247)
floor=-15 assert(settle(a) and loc.Z==247)
""")
 
import math
local=json.loads((p/'gear_local.json').read_text())
world=json.loads((p/'gear_end.json').read_text())
assert len(world)==len(local)==104
print("max local cm",max(math.dist(x,y) for x,y,a,b in local.values()))
print("min abs quaternion dot",min(abs(sum(i*j for i,j in zip(a,b))) for x,y,a,b in local.values()))
print("max component cm",max(math.dist(x,y) for x,y in world.values()))
assert all(math.dist(x,y)<0.1 and abs(sum(i*j for i,j in zip(a,b)))>.999 for x,y,a,b in local.values())
assert all(math.dist(x,y)<0.2 for x,y in world.values())


main=next((p/'Game').rglob('AC8J35/Scripts/main.lua')).read_text()
lua.execute('''
local guardScene
local function valid(v) return v~=nil end
local function StaticFindObject() return nil end
''' + main[main.index('local function hideScenePart'):main.index('local function applyCanopy()')] + '''
local function part(name,child)
 return {StaticMesh={GetFName=function() return {ToString=function() return name end} end},
 GetNumChildrenComponents=function() return child and 1 or 0 end,GetChildComponent=function() return child end,
 CastShadow=true,bCastHiddenShadow=true,IsVisible=function(s) return not s.off end,
 SetVisibility=function(s,v) s.off=not v end,SetHiddenInGame=function(s,v) s.bHiddenInGame=v end,
 SetCastShadow=function(s,v) s.CastShadow=v end}
end
local missile=part("SM_w_lacm_r0_Closed")
local rack=part("SK_PP0021_su57_SWP5",missile)
local body=part("body",rack)
body.K2_GetComponentToWorld=function() return {} end
local a={PlaneBodyMesh=body,RefuelOffMesh=part("off"),RefuelOnMesh=part("on"),
IsPlayerControlled=function(s) return s.player end,GetFullName=function() return "/Game/Maps/Ingame/Mission008" end}
a.player=true guardScene(a) assert(not missile.off and not a.RefuelOnMesh.off)
a.player=false
for i=1,2 do
 guardScene(a)
 for _,n in ipairs({missile,rack,a.RefuelOffMesh,a.RefuelOnMesh}) do
  assert(n.off and n.bHiddenInGame and not n.CastShadow and not n.bCastHiddenShadow)
  n.off=false n.bHiddenInGame=false
 end
 assert(not body.off)
end
''')
print('scene guard OK')

lua.execute(main[main.index('local function valid('):main.index('local function load(')] + main[main.index('local function livePlane'):main.index('local watchGear =')] + '''
local dying=true
local calls=0
local a={IsValid=function() return true end,IsActorBeingDestroyed=function() return dying end,
GetAddress=function() return 42 end,PlaneBodyMesh={},LandingGearOnMesh={},
AddComponentByClass=function() calls=calls+1 end}
local w=gear(function() return {} end,function(o) return o~=nil end,livePlane)
w(a,true) assert(calls==0)
dying=false w(a,true) assert(calls==1)
dying=true tick() tick() assert(calls==1)
dying=false w(a,true)
for i=1,12000 do tick() end
assert(calls==4)
''')
print('idle lifecycle OK')
lua.globals().bay=lua.execute(next((p/'Game').rglob('bay_visuals.lua')).read_text())
lua.execute("""
local dying=false
local probes=0
local a={PlaneBodyMesh={},GetAddress=function() return 9 end}
local w=bay(function() probes=probes+1 end,function(o) return o~=nil end,function() return not dying end)
w(a,"Player")
dying=true tick()
dying=false tick()
assert(probes==0)
""")
print("bay retirement OK")
