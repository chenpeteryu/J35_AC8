return function(bay,canopy,rearm,gear)
local tick,hook,clock,slot,ground,visible,slide,plays= nil,nil,0,0,false,true,0,0
FName=function(x)return x end
StaticFindObject=function()return {} end
LoopInGameThreadWithDelay=function(_,f)tick=f end
RegisterHook=function(_,f)hook=f end
FindAllOf=function()return {} end
local function empty() end
local o={CustomTimeDilation=1,GetAddress=function()return 12 end,GetFullName=function()return "BP_DisplayPlane_Test" end,
GetGameTimeSinceCreation=function()return clock end,IsOnGround=function()return ground end,IsVisible=function()return visible end,
IsPlayerControlled=function()return true end,IsLocallyControlled=function()return true end,
K2_GetActorLocation=function()return {X=clock*12000,Y=0,Z=0} end,
GetSocketTransform=function()return {Translation={X=559.21466-66.11768*slide}} end,
GetMaterialIndex=function()return -1 end,DoesSocketExist=function()return true end,HideBoneByName=empty,
GetPlayLength=function()return 3.5 end,SetPosition=function(self,x)self.pos=x end,SetVisibility=empty,
SetCollisionEnabled=empty,SetSkeletalMeshAsset=empty,SetAnimationMode=empty,SetAnimation=empty,Stop=empty,
K2_AttachToComponent=empty,K2_SetRelativeTransform=empty,SetPlayRate=empty,Play=function()plays=plays+1 end}
o.AddComponentByClass=function()return o end
o.PlaneBodyMesh=o
local configs={GetArrayNum=function()return 5 end}
for i,name in ipairs({'gun','BP_PL10_C','BP_AESM_C','BP_NUKE_C','BP_XSWL_C'})do
 local c={ToString=function()return name end}
 c.GetClass=function()return c end;c.GetFName=c.GetClass
 configs[i]={WeaponClassDefaultObject=c}
end
local av={EquippedWeapons={Configs=configs},XSWLSelectedWeaponSlotV1=0}
o.PlayerWeaponActivator=av
local valid=function(x)return x~=nil end
local load=function()return o end
local watch,b=bay(load,valid,valid)
watch(o,'Player')
assert(hook==nil)
local original=o.GetSocketTransform
local points={SOC_Msl_01={X=23.14,Z=-61.99},SOC_Msl_02={X=23.14,Z=-61.99}}
o.GetSocketTransform=function(_,name,space)assert(space==2);return {Translation=points[name]} end
local function advance(n) for i=1,n do clock=clock+0.025;tick() end end
advance(6);assert(o.pos==0)
for _,side in ipairs({"SOC_Msl_01","SOC_Msl_02"}) do
 points[side]={X=25.73,Z=-69.21}
 advance(1);assert(o.pos>0 and o.pos<3.5)
 advance(5);assert(o.pos==3.5)
 points[side]={X=23.14,Z=-61.99}
 advance(3);assert(o.pos==3.5)
 advance(3);assert(o.pos>0 and o.pos<3.5)
 advance(8);assert(o.pos==0)
end
for _,v in pairs(points) do v.Z=-58.01 end
advance(12);assert(o.pos==0)
points.SOC_Msl_02={X=26.81,Z=-67.68}
advance(6);assert(o.pos==3.5)
points.SOC_Msl_02={X=23.14,Z=-58.01}
advance(14);assert(o.pos==0)
points.SOC_Msl_01={X=38.4,Z=-90.33}
visible=false;advance(2);assert(o.pos==0)
visible=true;ground=true;advance(2);assert(o.pos==0)
ground=false;advance(2);assert(o.pos>0)
av.XSWLSelectedWeaponSlotV1=1;b.request(o,true);b.requestNuke(o,true);tick();assert(o.pos==0)
o.GetSocketTransform=original
av.XSWLSelectedWeaponSlotV1=2;b.requestNuke(o,true);clock=4;tick();assert(o.pos>0)
ground=true;tick();assert(o.pos==0)
local e={};rearm(e,o);visible=false;clock=4.1;rearm(e,o);clock=5;rearm(e,o);assert(o.CustomTimeDilation==0.0001)
visible=true;rearm(e,o);assert(o.CustomTimeDilation==1)
o.pos=nil;watch=canopy(load,valid,nil,valid);watch(o);tick();assert(o.pos==nil)
for _,v in ipairs({1,0.9,0.95,0.5,0.1,0,0.01,0})do slide=v;tick() end
assert(plays==1)
o.LandingGearOnMesh={bHiddenInGame=true}
o.GetGearDownRate=function()return 0.4 end
o.SetHiddenInGame=empty


local paintWrites=0
local paint={GetAddress=function()return 84 end}
local applied=nil
o.PlaneBodyMesh=setmetatable({GetMaterialIndex=function(_,slot)return slot=="j_35_aircraft_normal_detail_lo" and 7 or -1 end,
 GetMaterial=function(_,i)assert(i==7);return paint end},{__index=o})
o.GetMaterialIndex=function(_,slot) return slot=="j_35_aircraft_normal_detail_lo" and 3 or -1 end
o.GetMaterial=function()return applied end
o.SetMaterial=function(_,i,v)assert(i==3 and v==paint);applied=v;paintWrites=paintWrites+1 end
local writes,miss,traces,reads=0,false,0,0
o.K2_SetRelativeTransform=function(_,t)
 writes=writes+1
 assert(t.Translation.Z==0 and t.Rotation.Y==0)
end
o.LandingGearOnMesh.DoesSocketExist=function()return true end
o.LandingGearOnMesh.GetSocketTransform=function()reads=reads+1;return {Translation={Z=-230}} end
o.GetSocketTransform=function()return {Translation={X=0,Y=0,Z=0}} end
StaticFindObject=function()return {LineTraceSingle=function(_,a,b,c,d,e,f,g,h)
 traces=traces+1
 if miss then return false end
 h.ImpactNormal={Z=1};h.ImpactPoint={Z=0};return true
end}end
watch=gear(load,valid,valid);watch(o,false);tick();assert(o.pos==3.5)
advance(50);assert(paintWrites==1 and applied==paint);assert(writes==1 and traces==6 and reads==8)
paint={GetAddress=function()return 85 end};miss=true;advance(42);assert(paintWrites==2 and applied==paint);assert(writes==1 and reads==12)
ground=false;local n=traces;advance(24);assert(writes==1 and n==traces)
o.GetFullName=function()return "BP_PlayerPlane_J350001_j35_C /Game/Maps/Hangar/PL_Hangar002" end
watch=gear(load,valid,valid);watch(o,false);advance(48);assert(writes==2 and traces>n)
local before=traces
watch=gear(load,valid,valid);watch(o,true);advance(48);assert(traces==before)
print("PASS read-only gear, trace loss, departure, hangar")
end

