-- Keep the original gear component evaluating for AC8. Only the independent
-- J35 renderer follows the deployment ratio, with no donor animation graph.
return function(load,valid, live, onChange)
    live=live or valid
    local states={}
    local identity={Translation={X=0,Y=0,Z=0},Rotation={X=0,Y=0,Z=0,W=1},Scale3D={X=1,Y=1,Z=1}}
    local lastGround,lastAir,lastDown,departure
    local function phase(s,a,rate)
        local now=a:GetGameTimeSinceCreation()
        local ground=a:IsOnGround()
        local controlled=a:IsPlayerControlled()
        s.player,s.ground,s.raw=controlled,ground,rate
        if s.hangar==nil then s.hangar=a:GetFullName():find("/Hangar/",1,true)~=nil end
        if s.hangar then return 1 end
        local stamp=os.clock()
        if controlled then
            s.controlled=true
            if ground and not s.wasGround then departure=nil end
            s.wasGround=ground
            if rate>0.98 and lastGround and lastGround>=(lastAir or 0) then lastDown=stamp end
            if ground then lastGround=stamp
            elseif rate<0.02 then lastAir=stamp end
            s.transition=nil
        elseif not s.controlled and not s.initialized then
            s.initialized=true
            if lastGround and stamp-math.max(lastDown or 0,lastGround)<8 and (not lastAir or lastGround>=lastAir) then
                s.phase=1
                s.transition="takeoff"
            elseif lastAir and stamp-lastAir<12 then
                s.phase=0
                s.transition="landing"
            end
            if s.transition then print("[AC8J35 gear] "..s.transition.." "..a:GetFullName().."\n") end
        end
        if s.transition=="landing" then rate=1
        elseif ground and rate<=0.001 then rate=1 end
        local dt=math.max(0,math.min(0.1,now-(s.time or now)))
        s.time=now
        if s.phase==nil or (rate>0.001 and rate<0.999 and math.abs(s.phase-rate)<0.08) then
            s.phase=rate
        else
            local step=dt/(s.duration or (80/30))
            s.phase=s.phase+math.max(-step,math.min(step,rate-s.phase))
        end
        if s.transition=="takeoff" and s.drawn then
            departure={at=stamp,phase=s.phase}
        elseif controlled and s.drawn and not s.visible and rate<0.02 and departure and stamp-departure.at<3 then
            s.phase=math.min(s.phase,departure.phase)
            departure=nil
        end
        return s.phase
    end
    local function sample(s)
        local a=s.actor
        local body,on=a.PlaneBodyMesh,a.LandingGearOnMesh
        if not valid(body) or not valid(on) then return end
        s.drawn=body:IsVisible() and not body.bHiddenInGame
        local rate=1
        if not s.display then
            rate=a:GetGearDownRate()
            if type(rate)~="number" or rate~=rate then return end
            rate=math.max(0,math.min(1,rate))
            rate=phase(s,a,rate)
        end
        if not valid(s.clip) then
            if s.attached then s.failed=true return end
            local base="/Game/Mods/AC8J35/GearNative/"
            local mesh=load(base.."SK_J35_GearNative",false)
            local anim=load(base.."A_J35_Gear_NativeDeploy",false)
            if not valid(mesh) or not valid(anim) then return end
            local c=a:AddComponentByClass(StaticFindObject("/Script/Engine.SkeletalMeshComponent"),true,identity,false)
            if not valid(c) then
                s.attempts=(s.attempts or 0)+1
                if s.attempts>=3 then
                    s.failed=true
                    print("[AC8J35 gear] creation stopped after three failures\n")
                end
                return
            end
            s.attempts=0
            s.clip=c
            s.attached=true
            c:SetVisibility(false,false)
            c:SetCollisionEnabled(0)
            assert(c:K2_AttachToComponent(body,FName("None"),0,0,0,false)~=false)
            c:K2_SetRelativeTransform(identity,false,{},true)
            c:SetSkeletalMeshAsset(mesh)
            c:SetAnimationMode(1,true)
            c:SetAnimation(anim)
            c:Stop()
            s.duration=anim:GetPlayLength()
            s.rate,s.visible=nil,nil
            print("[AC8J35 gear] independent "..a:GetFullName().."\n")
        end
        local off=a.LandingGearOffMesh
        local visible=s.drawn
        if onChange and not s.display and not s.hangar then
            local band=rate<0.002 and 0 or rate>0.998 and 2 or 1
            local state=band+(s.player and 4 or 0)+(s.ground and 8 or 0)+(visible and 16 or 0)
            if state~=s.event then
                s.event=state
                local ok,err=pcall(onChange,a,s,s.raw,rate,visible)
                if not ok then print("[J35STATE] "..tostring(err).."\n") end
            end
        end
        if visible and (rate~=s.rate or not s.visible) then
            s.clip:SetPosition(rate*s.duration,false)
            s.rate=rate
        end
        if visible and s.clip.bHiddenInGame then s.clip:SetHiddenInGame(false,false) end
        if visible~=s.visible or s.clip:IsVisible()~=visible then
            s.clip:SetVisibility(visible,false)
            s.visible=visible
        end
        if not on.bHiddenInGame then on:SetHiddenInGame(true,false) end
        if visible and valid(off) and not off.bHiddenInGame then
            off:SetHiddenInGame(true,false)
            s.off=off
        elseif not visible and valid(s.off) then
            s.off:SetHiddenInGame(false,false)
            s.off=nil
        end
    end
    local function update(s)
        if not s.failed then
            local ok,err=pcall(sample,s)
            if not ok then
                s.failed=true
                print("[AC8J35 gear] fallback "..tostring(err).."\n")
                if valid(s.clip) then s.clip:SetVisibility(false,false) end
                if valid(s.off) then s.off:SetHiddenInGame(false,false) end
                if valid(s.actor.LandingGearOnMesh) then s.actor.LandingGearOnMesh:SetHiddenInGame(false,false) end
            end
        end
    end
    local start,elapsed,passes,peak=os.clock(),0,0,0
    LoopInGameThreadWithDelay(25,function()
        if not next(states) then return end
        local before=os.clock()
        for id,s in pairs(states) do
            if not live(s.actor) then states[id]=nil else update(s) end
        end
        local ms=(os.clock()-before)*1000
        elapsed,passes,peak=elapsed+ms,passes+1,math.max(ms,peak)
        if before-start>=5 then
            print(("[J35PERF] gear calls=%d avg=%.3fms peak=%.3fms\n"):format(passes,elapsed/passes,peak))
            start,elapsed,passes,peak=before,0,0,0
        end
    end)
    return function(actor,display)
        if not live(actor) then return end
        local id=actor:GetAddress()
        if not states[id] or not live(states[id].actor) then
            states[id]={actor=actor,display=display}
            update(states[id])
        end
        if not states[id].failed then return states[id].clip end
    end
end
