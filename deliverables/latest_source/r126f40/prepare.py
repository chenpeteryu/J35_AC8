from pathlib import Path
import zipfile
S=Path(__file__).resolve().parent;A=S.parents[1]/'archive/r126F39/source'
v=zipfile.ZipFile(A.parents[1]/'v1.1-esys/AC8J35-V1.1.zip')
n=next(n for n in v.namelist() if n.endswith('/bay_visuals.lua'))
old=v.read(n).decode().splitlines()
f=S/n;t=(A/n).read_text()
i=t.index('    local function press(');j=t.index('    local function update(state)',i)
fun='\n'.join(old[35:42])
assert 'rackMoved' in fun and fun.strip().endswith('end')
t=t[:i]+old[6]+'\n'+fun+'''

    local function followRack(state,weapon,now)
        local body=state.body
        local rack=false
        if weapon=="BP_PL10_C" and body:DoesSocketExist(left) and body:DoesSocketExist(right) then
            rack=rackMoved(body)
        else
            state.keepOpenUntil=-math.huge
        end
        if rack then state.keepOpenUntil=now+0.10 end
        if rack~=state.rack then
            state.rack=rack
            if rack then
                local l=body:GetSocketTransform(left,2).Translation
                local r=body:GetSocketTransform(right,2).Translation
                print(("[F40 bay] rack active t=%.3f Lxz=%.2f,%.2f Rxz=%.2f,%.2f\\n"):format(now,l.X,l.Z,r.X,r.Z))
            else
                print(("[F40 bay] rack inactive t=%.3f\\n"):format(now))
            end
        end
    end

'''+t[j:]
t=t.replace('PL10 input','native PL10 rack motion').replace('if weapon~="BP_PL10_C" then state.keepOpenUntil=-math.huge end','followRack(state,weapon,now)').replace('fraction = 0, keepOpenUntil','fraction = 0, rack=false, keepOpenUntil')
f.write_text(t,encoding='utf8')
t=(A/'test.lua').read_text(encoding='utf-8-sig')
i=t.index('local ctx=');j=t.index('av.XSWLSelectedWeaponSlotV1=2',i)
t=t[:i].replace('watch(o,\'Player\'); tick();assert(o.pos==0)','watch(o,\'Player\')')+'''assert(hook==nil)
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
points.SOC_Msl_01={X=38.4,Z=-90.33}
visible=false;advance(2);assert(o.pos==0)
visible=true;ground=true;advance(2);assert(o.pos==0)
ground=false;advance(2);assert(o.pos>0)
av.XSWLSelectedWeaponSlotV1=1;b.request(o,true);b.requestNuke(o,true);tick();assert(o.pos==0)
o.GetSocketTransform=original
'''+t[j:]
(S/'test.lua').write_text(t,encoding='utf8')
t=(A/'build.py').read_text(encoding='utf-8-sig').replace('r126F37','r126F39').replace('F37-F39.diff','F39-F40.diff').replace("out=D/'AC8J35-Loader-Test-r126F39","out=D/'AC8J35-Loader-Test-r126F40")
t=t.replace('patch=[]','''assert set(files)==set(z.namelist())
assert [n for n,p in files.items() if z.read(n)!=p.read_bytes()]==["Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/bay_visuals.lua"]
patch=[]''')
(S/'build.py').write_text(t,encoding='utf8')


