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
local body={IsVisible=function() return true end,DoesSocketExist=function() return true end,
GetSocketTransform=function() local a=math.rad(angle/2)+math.asin(.1478094139)
return {Rotation={Z=-math.sin(a),W=-math.cos(a)}} end,
HideBoneByName=function() hidden=true end,UnHideBoneByName=function() hidden=false end}
local clip=setmetatable({Play=function() plays=plays+1 end,SetPosition=function(_,x) pos=x end},{__index=function() return function() end end})
local actor={PlaneBodyMesh=body,GetAddress=function() return 1 end,GetFullName=function() return 'test' end,
GetGameTimeSinceCreation=function() return time end,AddComponentByClass=function() return clip end}
local watch=factory(function() return {GetPlayLength=function() return 10/3 end} end,function(x) return x~=nil end)
watch(actor)
tick() assert(not hidden)
angle=36 tick() assert(hidden and pos==0)
angle=35 tick() assert(plays==1)
angle=0 time=3.4 tick() assert(pos==10/3 and plays==1)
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
 a=math.radians(2.60)
 bottom.append(z*math.cos(a)-x*math.sin(a)-(28.4166 if n.endswith('_c') else 41.2577))
print('Estimated display tire bottom (cm):',bottom)
assert abs(bottom[1]-bottom[2])<0.1 and 6<max(bottom)-min(bottom)<7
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
gear(load,valid)(a)
tick() tick() assert(steps==1 and pos==2)
ground=false rate=0.5 tick() assert(pos==1)
rate=0 tick() assert(pos==0)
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
