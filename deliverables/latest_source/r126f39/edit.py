from pathlib import Path
P=Path(__file__).parent/'Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts'
def get(n):return (P/n).read_text(encoding='utf8')
def put(n,t):(P/n).write_text(t,encoding='utf8',newline='\n')
n='main.lua';t=get(n)
t=t.replace('            watchGear(actor)\n            local ok','            local ok').replace('local hangarPitchDown = 1.894','local hangarPitchDown = 0.165').replace('local hangarLift = 33.26','local hangarLift = 31.55')
t=t.replace('local rot = actor:K2_GetActorRotation()','local rot = actor.RootComponent.RelativeRotation').replace('math.abs(f.Z-rear)>15','math.abs(f.Z-rear)>25').replace('local dy = 0','local dy = xr*slope').replace('local function applyHangarVisuals(actor)','local function applyHangarVisuals(actor)\n    if not actor:GetFullName():find("/Hangar/",1,true) then return end')
t=t.replace('if entry.hudId==activator:GetAddress() then return end','''local now=actor:GetGameTimeSinceCreation()
    local equipment=activator.EquippedWeapons:GetAddress()
    if entry.hudId==activator:GetAddress() and entry.equipment==equipment and now<(entry.hudDue or 0) then return end
    entry.equipment,entry.hudDue=equipment,now+0.4''').replace('if not entry.hudId then pcall(primeHud,actor) end','pcall(primeHud,actor)').replace('== "weaponshortnamexswl"','~= "xswl"').replace('cached ~= "NUKE" and cached:lower():gsub("_", "") == "weaponshortnamenuke"','cached ~= "NUKE"')
i=t.index('LoopInGameThreadWithDelay(25, function()',t.index('local function traceXswlLoadout'))
t=t[:i]+'''-- A hidden, previously grounded local pawn kept travelling during rearm.
-- Only slow that pawn, never the world or the visible cinematic actor.
local function rearm(entry,a)
    local localPlayer=a:IsPlayerControlled() and a:IsLocallyControlled()
    local hidden=localPlayer and not flightVisible(a)
    local now=a:GetGameTimeSinceCreation()
    if not hidden then
        if entry.savedRate then
            if a.CustomTimeDilation==entry.heldRate then a.CustomTimeDilation=entry.savedRate end
            print("[F39 rearm] released\\n")
            entry.savedRate=nil
        end
        entry.origin=nil
        if localPlayer and a:IsOnGround() then entry.lastGround=now end
        return
    end
    if not entry.lastGround or now-entry.lastGround>4 and not entry.origin then return end
    if now>=(entry.nextHud or 0) then
        entry.hudId=nil
        pcall(primeHud,a)
        entry.nextHud=now+0.05
    end
    local p=a:K2_GetActorLocation()
    if not entry.origin then entry.origin={x=p.X,y=p.Y,z=p.Z,t=now} end
    local o=entry.origin
    local distance=math.sqrt((p.X-o.x)^2+(p.Y-o.y)^2)
    if not entry.savedRate and now-o.t>0.6 and distance>3000 and math.abs(p.Z-o.z)<100
        and a.CustomTimeDilation==1 then
        entry.savedRate=1
        a.CustomTimeDilation=0.0001
        entry.heldRate=a.CustomTimeDilation
    end
    if now>=(entry.reportAt or 0) then
        print(("[F39 rearm] hidden=%.2f horizontal=%.1fcm rate=%s\\n"):format(now-o.t,distance,tostring(a.CustomTimeDilation)))
        entry.reportAt=now+2
    end
end

'''+t[i:]
t=t.replace('        if not livePlane(actor) then\n            xswlVisuals.detach(id)','''        if livePlane(actor) then
            local ok,err=pcall(rearm,entry,actor)
            if not ok and not entry.rearmError then print("[F39 rearm] "..tostring(err).."\\n") entry.rearmError=true end
        end
        if not livePlane(actor) then
            xswlVisuals.detach(id)''')
assert 'pcall(rearm' in t
put(n,t)
n='gear_motion.lua';t=get(n).replace('elseif ground and rate<=0.001 then rate=1 end','elseif ground then rate=1 s.phase=1 end')
put(n,t)
n='canopy_motion.lua';t=get(n).replace('if open < 0.002 then state.lastOpen=0 return end','if open < 0.01 and not state.startOpen then return end').replace('(1-(state.lastOpen or open))*state.duration','0')
i=t.index('        -- Hold the native');j=t.index('    local function watch(actor)',i)
t=t[:i]+'''        if open>0.05 then state.armed=true end
        if state.armed and not state.playing and open<(state.lastOpen or open)-0.001 then
            state.clip:SetPlayRate(1)
            state.clip:Play(false)
            state.playing=true
        end
        state.lastOpen=open
    end

'''+t[j:]
t=t.replace('state.playing=false','state.playing=false\n        state.armed=false').replace('if open < 0.01 and not state.startOpen','if open < 0.01')
put(n,t)
n='special_mount_visuals.lua';t=get(n).replace('point.Z > -145','point.Z >= -63').replace('return {X=23.14-point.X','if math.abs(point.X-23.14)<210 and math.abs(point.Y)<100 and point.Z < -63 then return {X=0,Y=0,Z=-61.99-point.Z} end\n        return {X=23.14-point.X')
put(n,t)
