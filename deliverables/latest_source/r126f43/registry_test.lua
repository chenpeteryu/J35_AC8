return function(path)
local actors,display,ptr={}, {},nil
local scans,seen,retired=0,0,0
local function make(id,class)
 local p={id=id,kind=class,alive=true,controlled=true}
 function p:GetAddress()return self.id end
 function p:GetClass()return self end
 function p:GetFName()return self end
 function p:ToString()return self.kind end
 function p:IsPlayerControlled()return self.controlled end
 function p:IsLocallyControlled()return true end
 return p
end
local function valid(p)return p~=nil and p.alive~=false end
local pc={K2_GetPawn=function()return ptr end}
local engine={GameViewport={}}
StaticFindObject=function()return {GetPlayerController=function()return pc end} end
local j="BP_PlayerPlane_J350001_j35_C"
FindAllOf=function(name)
 scans=scans+1
 if name==j then return actors end
 assert(name=="BP_DisplayPlane_J350001_j35_C",name)
 return display
end
local reg=dofile(path.."aircraft_registry.lua")(valid,valid,function()return engine end,function(a)
 assert(a.kind==j and a.alive);seen=seen+1
end)
reg.release=function()retired=retired+1 end
ptr=make(2,"BP_PlayerPlane_PP0021_su57_C")
for i=0,299 do reg.poll(i/5) end
assert(scans==24 and seen==0 and not reg.player())
print("other 60s: "..scans.." class searches / "..reg.probes.." controller probes")
ptr=make(3,j)
reg.poll(60)
assert(reg.player()==ptr and seen==1)
actors={ptr}
reg.poll(61);assert(seen==2)
ptr.controlled=false;ptr=nil
reg.poll(62);assert(not reg.player() and retired==0)
actors[1].controlled=true
pc.K2_GetPawn=function()error("transition")end
reg.poll(63);assert(reg.player()==actors[1])
actors[1].alive=false
actors={make(3,j)}
reg.poll(63.2);assert(retired==1 and reg.player()==actors[1])
pc.K2_GetPawn=function()return ptr end
actors={};ptr=make(4,"BP_PlayerPlane_PP0005_f22a_C")
reg.poll(64);assert(retired==2 and not reg.player())
display={make(5,"display")}
reg.invalidate()
reg.poll(64.2);assert(#reg.Display==1)
ptr=nil
reg.poll(65);assert(#reg.Display==1)
local callbacks={}
LoopInGameThreadWithDelay=function(ms,fn)callbacks[ms]=fn end
RegisterHook=function()end
dofile(path.."aesm_runtime.lua")(reg,function()return engine end)
assert(reg.release and callbacks[100] and callbacks[1000])
local before=scans
for i=1,50 do callbacks[100]() end
callbacks[1000]()
assert(scans==before)
reg.release()
print("registry / AESM idle / replacement / display passed")
end
