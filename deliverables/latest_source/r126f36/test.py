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
angle=36 tick() assert(assigned==glass and hidden and pos<0.00001)
local direction=0
clip.SetPlayRate=function(_,d) direction=d end
local changes=0
clip.SetPosition=function() error('unexpected seek') end
clip.SetVisibility=function() changes=changes+1 end
for i=1,200 do
    angle=36*math.max(0,1-i/50)
    tick()
    assert(hidden and direction==1 and plays==1 and changes==0)
end
angle=1 tick() angle=2 tick() angle=20 tick()
assert(plays==2 and direction==-1 and changes==0)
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
local savedClock=os.clock local stamp=1 os.clock=function() return stamp end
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
ground=false rate=1 stamp=17 clock=clock+.1 tick()
local other=setmetatable({GetAddress=function() return 99 end,IsPlayerControlled=function() return false end},{__index=a})
ground=false rate=0
watch(other)
os.clock=savedClock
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
local flightRoll=0
local mesh={GetFullName=function() return "flight_PL10" end,RelativeRotation={Pitch=0,Yaw=0,Roll=0},K2_SetRelativeRotation=function(self,r) self.RelativeRotation=r flightRoll=r.Roll end,StaticMesh={GetFName=function() return {ToString=function() return 'SM_PL10' end} end},
GetAddress=function() return 33 end,GetMaterial=function() end,GetNumChildrenComponents=n.GetNumChildrenComponents,
CreateDynamicMaterialInstance=function() return {GetAddress=function() return 56 end,
SetTextureParameterValue=function(_,key,value) texture=value.path end} end}
local proj={GetAddress=function() return 5 end,GetOwner=function() return a end,GetInstigator=function() end,
RootComponent={GetAddress=function() return 66 end,GetNumChildrenComponents=function() return 1 end,GetChildComponent=function() return mesh end}}
FindAllOf=function() return {proj} end
pl(load,valid)(a,{})
assert(texture=='/Game/Mods/PL10/Textures/T_PL10_D' and flightRoll==45)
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
lua.execute(main[main.index('local function valid('):main.index('local function load(')] + main[main.index('local function livePlane'):main.index('local mountsPaused=')] + '''
local dying=true
local calls=0
local a={IsValid=function() return true end,IsActorBeingDestroyed=function() return dying end,
GetAddress=function() return 42 end,PlaneBodyMesh={IsVisible=function() return true end},LandingGearOnMesh={},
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
lua.execute("""
local mountsPaused=false
local function valid(v) return v~=nil end
local function livePlane(v) return v~=nil end
local keys,lines={},{}
local Key={F6=6,F7=7}
local function RegisterKeyBind(k,f) keys[k]=f end
local function ExecuteInGameThread(f) f() end
local function print(v) lines[#lines+1]=v end
""" + main[main.index('local modelCache,'):main.index('local function applyCanopy')] + main[main.index('RegisterKeyBind(Key.F6'):main.index('local probeAssets =')] + """
keys[6]() assert(mountsPaused)
keys[6]() assert(not mountsPaused)
keys[7]() assert(lines[#lines]:find("NO J35 DATA"))
local rows={}
local body={SkeletalMesh={GetFullName=function() return "SK_J35_Body" end},IsVisible=function() return true end,bHiddenInGame=false}
local actor={PlaneBodyMesh=body,GetFullName=function() return "hangar" end}
rememberPlane(rows,actor,"Display")
modelCache=table.concat(rows,";")
cacheAt=os.clock()
actor.PlaneBodyMesh=nil
body.SkeletalMesh=nil
for i=1,100 do keys[7]() assert(lines[#lines]:find("SK_J35_Body") and lines[#lines]:find("END")) end
""")
key=main.split("RegisterKeyBind(Key.F7",1)[1].split("local function applyCanopy",1)[0]
assert not any(x in key for x in ("FindAllOf","GetChild","actor","GetOwner","GetAnimInstance","rememberPlane"))
print("F34 cache and F6/F7 OK")
lua.execute("""
local function valid(n) return n~=nil end
""" + main[main.index("local function configureRack"):main.index("local watchGear =")] + """
local calls=0
local name="SK_PP0021_su57_SWP4"
local function disable(_,v) assert(v==false) calls=calls+1 end
local n={SkeletalMesh={GetFName=function() return {ToString=function() return name end} end},
GetAddress=function() return 42 end,IsVisible=function() return true end,
SetRenderInMainPass=disable,SetRenderInDepthPass=disable,SetCastShadow=disable,SetCastHiddenShadow=disable,SetVisibleInRayTracing=disable,SetAffectDistanceFieldLighting=disable}
local a={SWP4=n,GetFullName=function() return "test" end}
local s={}
for i=1,10 do configureRack(a,s) end
assert(calls==6 and n:IsVisible())
name="other" configureRack(a,{}) assert(calls==6)
local g=setmetatable({IsVisible=function() return true end},{__index=function() return function() end end})
a.PlaneBodyMesh={IsVisible=function() return true end} a.LandingGearOnMesh={bHiddenInGame=true} a.GetAddress=function() return 1 end
a.GetGameTimeSinceCreation=function() return 0 end
a.IsOnGround=function() return false end
a.GetGearDownRate=function() return 0 end
a.IsPlayerControlled=function() return true end
a.AddComponentByClass=function() return g end
local events=0
local w=gear(function() return {GetPlayLength=function() return 2 end} end,valid,valid,function() events=events+1 end)
w(a)
for i=1,200 do tick() end
assert(events==1)
a.IsPlayerControlled=function() return false end
tick() assert(events==2)
""")
h=next((p/'Game').rglob('hinge_surfaces.lua')).read_text()
lua.execute("""
local function valid(n) return n~=nil end
local parent=1
""" + h[h.index('    local function multiply'):h.index('    local function restore')] + """
local writes=0
local q={W=1,X=0,Y=0,Z=0}
local body={GetSocketTransform=function(_,b) return {Rotation=b==1 and {W=1,X=0,Y=0,Z=0} or q} end,IsVisible=function() return true end}
local row={axis={1,0,0},inverseRest={1,0,0,0},meshRest={1,0,0,0},component={K2_SetRelativeTransform=function() writes=writes+1 end}}
local state={body=body,rows={row}}
for i=1,600 do update(state) end
assert(writes==1)
q.X=.1 update(state) assert(writes==2)
body.bHiddenInGame=true q.X=.2 update(state) assert(writes==2)
body.bHiddenInGame=false update(state) assert(writes==3)
""")
print("F34 rack, automatic events and hinge writes OK")

lua.execute("""
local function valid(x) return x~=nil end
local mat={GetAddress=function() return 7 end}
local writes=0
local b={GetMaterialIndex=function() return 3 end,GetMaterial=function(self) return self.mat end,
SetMaterial=function(self,i,m) assert(i==3) writes=writes+1 self.mat=m end,
IsVisible=function() return true end,DoesSocketExist=function() return false end}
local a={GetAddress=function() return 2 end,PlaneBodyMesh=b}
local watch=factory(function() return mat end,valid,nil,valid,"canopy")
watch(a) assert(writes==1 and b.mat==mat)
tick() watch(a) assert(writes==1)
b.bHiddenInGame=true tick() b.mat=nil b.bHiddenInGame=false tick()
assert(writes==2 and b.mat==mat)
local _,roll=pl(function() end,valid)
local sum=0
local node={GetAddress=function() return 8 end,GetFullName=function() return 'PL10_1' end,
RelativeRotation={Pitch=5,Yaw=3,Roll=0},K2_SetRelativeRotation=function(self,r) assert(r.Yaw==3 and r.Pitch==5) self.RelativeRotation=r sum=sum+r.Roll end}
for i=1,100 do roll(node) end
assert(sum==45)
node.RelativeRotation.Roll=0
roll(node) assert(sum==90 and node.RelativeRotation.Roll==45)
node.GetFullName=function() return 'PL10_2' end
node.RelativeRotation.Roll=-10
roll(node) assert(node.RelativeRotation.Roll==35)
""")
mount=next((p/'Game').rglob('special_mount_visuals.lua')).read_text()
assert 'actor.SWP4' not in mount and 'positionAesmRack' not in mount and 'apply(groups[aesm]' in mount
print("F34 glass, PL10 roll and AESM placement checks OK")

lua.globals().fieldcore=lua.execute(next((p/'Game').rglob('AESM/Scripts/aesm_field.lua')).read_text(encoding='utf8'))
lua.execute("""
local count=0
local f=fieldcore.create({missileIntervalS=0.10},{enemiesInRadius=function() return {} end,missilesInRadius=function() count=count+1 return {} end})
f.activate(0,'test')
f.tick(.1,{}) f.tick(.15,{}) f.tick(.21,{}) assert(count==2,count)
""")
beam=next((p/'Game').rglob('xswl_launch_visuals.lua')).read_text()
lua.execute('local function valid(n) return n~=nil end local segmentLength=16000\n'+beam[beam.index('    local function hideSegments'):beam.index('    local function continueSegments')]+"""
local c={SetVisibility=function(self,v) self.visible=v end,SetHiddenInGame=function(self,h) self.hidden=h end,
SetWorldScale3D=function(self,v) self.scale=v.X end,K2_SetWorldLocationAndRotation=function() end}
local state={segments={c}}
hideSegments(state)
assert(c.hidden and not c.visible and c.scale==0)
drawSegments({},state,{count=1,nextIndex=1,origin={X=0,Y=0,Z=0},axis={X=1,Y=0,Z=0}})
assert(not c.hidden and c.visible and c.scale==1)
""")
print('F35 delayed departure, AESM sweep and beam reuse OK')

lua.execute("""
local function valid(v) return v~=nil end
local primeHud
local xswlActors={}
local PropertyTypes={}
local function RegisterCustomProperty() end
""" + main[main.index('local xswlHudPropertyReady'):main.index('local function traceXswlLoadout')] + """
local n=0
local function text(s) return {ToString=function() return s end} end
local names=setmetatable({GetArrayNum=function() return n end},{__newindex=function(t,i,v) rawset(t,i,text(v)) end})
local function config(name)
  return {WeaponClassDefaultObject={GetClass=function() return {GetFName=function() return text(name) end} end}}
end
local c={config('gun'),config('BP_PL10_C'),config('BP_XSWL_C'),GetArrayNum=function() return 3 end}
local a={GetAddress=function() return 42 end,GetFullName=function() return '/Ingame/Test' end,
IsLocallyControlled=function() return true end,PlayerWeaponActivator={EquippedWeapons={Configs=c},
GetAddress=function() return 8 end,AC8J35CachedWeaponNames=names}}
primeHud(a)
assert(not xswlActors[42].hudId)
n=3
local store={text('GUN'),text('MSL'),text('WeaponShort_Name_xswl')}
a.PlayerWeaponActivator.AC8J35CachedWeaponNames=setmetatable({GetArrayNum=names.GetArrayNum},
{__index=store,__newindex=function(_,i,v) store[i]=text(v) end})
primeHud(a)
assert(xswlActors[42].hudId==8 and store[3]:ToString()=='XSWL' and store[2]:ToString()=='PL10' and store[1]:ToString()=='GUN')
""")
import csv
with (p/'frames.csv').open() as f:
    poses=list(csv.DictReader(f))
assert len(poses)==201 and all(0<float(r['delta'])<.16 and float(r['max_vertex_step'])<.009 for r in poses[1:])
print('F36 canopy 201 poses, early HUD and PL10 reset OK')
