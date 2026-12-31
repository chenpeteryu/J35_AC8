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
        if s.hangar then
            s.time=now
            s.roll=a:GetFullName():find("BP_PlayerPlane_",1,true)~=nil
            return 1
        end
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
        if ground then rate=1 s.phase=1
        elseif s.transition=="landing" then rate=1 end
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
    -- Diagnostics only. The original AC8 gear and pawn remain authoritative.
    local function measure(s)
        local ks=StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
        if not valid(ks) then return end
        local color={R=1,G=1,B=1,A=1}
        local function wheel(side,radius)
            local key=FName("J35_Gear_wheel_"..side)
            if not s.clip:DoesSocketExist(key) then return end
            local world=s.clip:GetSocketTransform(key,0)
            local p=world.Translation
            local z=p.Z-radius
            local hit={}
            if ks:LineTraceSingle(s.actor,{X=p.X,Y=p.Y,Z=z+85},{X=p.X,Y=p.Y,Z=z-85},
                0,false,{s.actor},0,hit,true,color,color,0) and hit.ImpactNormal.Z>0.98 then
                return hit.ImpactPoint.Z-z
            end
        end
        local function fmt(v) return v and ("%.2f"):format(v) or "?" end
        local function socket(name)
            local on=s.actor.LandingGearOnMesh
            local key=FName("SOC_Tire_"..name)
            if on:DoesSocketExist(key) then return fmt(on:GetSocketTransform(key,2).Translation.Z) end
            return "?"
        end
        return ("sinkCm F/L/R=%s/%s/%s socketLocalZ F/L/R/CF=%s/%s/%s/%s"):format(
            fmt(wheel("c",28.4166)),fmt(wheel("l",41.2577)),fmt(wheel("r",41.2577)),
            socket("F"),socket("L"),socket("R"),socket("Center_Dual_F"))
    end
    -- Only the exterior shares the airframe paint. Never replace glass or tires.
    local function syncPaint(s,body)
        local slot=FName("j_35_aircraft_normal_detail_lo")
        local src,dst=body:GetMaterialIndex(slot),s.clip:GetMaterialIndex(slot)
        if src<0 or dst<0 then return end
        local paint=body:GetMaterial(src)
        if not valid(paint) then return end
        local current=s.clip:GetMaterial(dst)
        if not valid(current) or current:GetAddress()~=paint:GetAddress() then
            s.clip:SetMaterial(dst,paint)
            print("[J35 paint] exterior shared\n")
        end
    end
    local function spin(s,active,body)
        if not active then s.lastPoint=nil;return false end
        local a=s.actor
        local p=a:K2_GetActorLocation()
        local q=s.lastPoint
        s.lastPoint={X=p.X,Y=p.Y,Z=p.Z}
        if not q then return false end
        local f=a:GetActorForwardVector()
        local delta=(p.X-q.X)*f.X+(p.Y-q.Y)*f.Y+(p.Z-q.Z)*f.Z
        if math.abs(delta)>2500 then return false end
        if not s.running and math.abs(delta)<0.01 then return false end
        if not valid(s.pose) then
            local cls=StaticFindObject("/Script/Engine.PoseableMeshComponent")
            assert(valid(cls))
            local c=a:AddComponentByClass(cls,true,identity,false)
            assert(valid(c) and c:GetAddress()~=s.clip:GetAddress())
            s.pose=c
            c:SetVisibility(false,false)
            c:SetCollisionEnabled(0)
            assert(c:K2_AttachToComponent(body,FName("None"),0,0,0,false)~=false)
            c:K2_SetRelativeTransform(identity,false,{},true)
            c:SetSkinnedAssetAndUpdate(s.mesh,true)
        end
        local c=s.pose
        if not s.running then
            for i=0,s.clip:GetNumMaterials()-1 do c:SetMaterial(i,s.clip:GetMaterial(i)) end
            c:CopyPoseFromSkeletalComponent(s.clip)
            s.wheels={}
            for side,r in pairs({c=28.4166,l=41.2577,r=41.2577}) do
                local key=FName("J35_Gear_wheel_"..side)
                assert(c:DoesSocketExist(key))
                local rot=c:GetBoneRotationByName(key,1)
                table.insert(s.wheels,{key=key,r=r,base={Pitch=rot.Pitch,Yaw=rot.Yaw,Roll=rot.Roll}})
            end
            print("[J35 gear] rolling pose ready\n")
        end
        s.distance=(s.distance or 0)+delta
        local mathLib=StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        for _,w in ipairs(s.wheels) do
            local angle=-math.deg(s.distance/w.r)%360
            c:SetBoneRotationByName(w.key,mathLib:ComposeRotators(w.base,{Pitch=angle,Yaw=0,Roll=0}),1)
        end
        return true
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
            s.mesh=mesh
            c:SetSkeletalMeshAsset(mesh)
            c:SetAnimationMode(1,true)
            c:SetAnimation(anim)
            c:Stop()
            s.duration=anim:GetPlayLength()
            s.rate,s.visible=nil,nil
            print("[AC8J35 gear] independent "..a:GetFullName().."\n")
        end
        if s.drawn and (not s.paintDue or (s.time or 0)>=s.paintDue) then
            s.paintDue=(s.time or 0)+1
            local ok,err=pcall(syncPaint,s,body)
            if not ok and not s.paintWarn then s.paintWarn=true print("[J35 paint] "..tostring(err).."\n") end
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
        local running=false
        if not s.noSpin then
            local ok,result=pcall(spin,s,visible and not s.display and rate>=0.998
                and (s.roll or s.ground or not s.player) and (not s.hangar or s.roll),body)
            if ok then running=result else
                s.noSpin=true
                print("[J35 gear] wheel fallback "..tostring(result).."\n")
            end
        end
        if valid(s.pose) and running~=s.running then s.pose:SetVisibility(running,false) end
        s.running=running
        local show=visible and not running
        if visible~=s.visible or s.clip:IsVisible()~=show then
            s.clip:SetVisibility(show,false)
            s.visible=visible
        end
        if visible and not s.display and (not s.hangar or s.roll) and rate>=0.998
            and (s.roll or s.ground or not s.player) and (not s.report or s.time>=s.report) then
            s.report=s.time+1
            local ok,result=pcall(measure,s)
            print("[J35TIRE] r129B "..tostring(result or "unavailable").."\n")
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
                if valid(s.pose) then s.pose:SetVisibility(false,false) end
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
