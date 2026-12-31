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
 a=math.radians(1.89)
 bottom.append(z*math.cos(a)-x*math.sin(a)-(28.4166 if n.endswith('_c') else 41.2577))
print('Estimated display tire bottom (cm):',bottom)
assert max(bottom)-min(bottom)<1
