return function(load, valid, launcher, log)
    local api, states, tracked = {}, {}, {}
    -- Build substitutes a fixed profile; no runtime shader instances.
    local beamMesh = "/Game/Mods/AC8XSWL/FX/ElectricBeam/SM_XSWL_ElectricBeam"
    local maxLength = math.huge

    local function vector(v)
        return {X=v.X,Y=v.Y,Z=v.Z}
    end

    local function dot(a,b)
        return a.X*b.X+a.Y*b.Y+a.Z*b.Z
    end

    local function difference(a,b)
        return {X=a.X-b.X,Y=a.Y-b.Y,Z=a.Z-b.Z}
    end

    local function angle(a,b)
        local product=dot(a,a)*dot(b,b)
        if product<=0 then return "unavailable" end
        return ("%.2f"):format(math.deg(math.acos(math.max(-1,math.min(1,dot(a,b)/math.sqrt(product))))))
    end

    local function start(actor, projectile, now, id)
        local muzzle=assert(launcher.getMuzzleTransform(actor),"EML muzzle transform unavailable")
        local movement=projectile.WeaponMovement
        local velocity=valid(movement) and vector(movement.Velocity) or nil
        local placed=projectile:K2_SetActorLocation(muzzle.Translation,false,{},true)
        local position=vector(projectile:K2_GetActorLocation())
        log(("launch projectile=%s switched=%s readback=(%.1f,%.1f,%.1f)"):format(
            tostring(projectile:GetAddress()),tostring(placed),position.X,position.Y,position.Z))
        if not velocity or dot(velocity,velocity)<1 then
            log("launch velocity unavailable")
            return {id=id, started=now}
        end
        local speed=math.sqrt(dot(velocity,velocity))
        local direction={X=velocity.X/speed,Y=velocity.Y/speed,Z=velocity.Z/speed}
        local targetAngle="unavailable"
        local targetName="unavailable"
        local targetOk, target=pcall(function() return projectile:GetTargetToHome() end)
        if targetOk and valid(target) then
            targetName=target:GetFullName()
            targetAngle=angle(direction,difference(target:K2_GetActorLocation(),position))
        end
        log(("launch direction projectile=%s speed_cm_s=%.0f velocity=(%.1f,%.1f,%.1f) angle_to_nose_deg=%s angle_to_target_deg=%s target=%s")
            :format(tostring(projectile:GetAddress()),speed,velocity.X,velocity.Y,velocity.Z,
                angle(direction,actor:GetActorForwardVector()),targetAngle,targetName))
        return {id=id, started=now, target=targetOk and target or nil}
    end

    local segmentLength=16000
    local maxSegments=96
    local creationBudget=8

    local function hideSegments(state)
        state.pendingSegments=nil
        for _,component in pairs(state.segments or {}) do
            pcall(function()
                if valid(component) then
                    component:SetVisibility(false,false)
                    component:SetHiddenInGame(true,false)
                    component:SetWorldScale3D({X=0,Y=0,Z=0})
                end
            end)
        end
    end

    local function drawSegments(actor,state,placement)
        local segments=state.segments
        local created=0
        while placement.nextIndex<=placement.count do
            local index=placement.nextIndex
            local component=segments[index]
            if not valid(component) then
                if created>=creationBudget then return end
                component=actor:AddComponentByClass(placement.class,true,{
                    Translation={X=0,Y=0,Z=0},Rotation={X=0,Y=0,Z=0,W=1},
                    Scale3D={X=1,Y=1,Z=1}},false)
                assert(valid(component),"ElectricBeam segment unavailable")
                component:SetVisibility(false,false)
                component:SetCollisionEnabled(0)
                component:SetCastShadow(false)
                component:SetAbsolute(true,true,true)
                component:SetMaterial(0,placement.hidden)
                component:SetMaterial(1,placement.hidden)
                component:SetMaterial(2,index%2==1 and placement.red or placement.white)
                component:SetMaterial(3,placement.white)
                component:SetStaticMesh(placement.mesh)
                segments[index]=component
                created=created+1
            end
            local shift=(index-1)*segmentLength
            local origin,axis=placement.origin,placement.axis
            local point={X=origin.X+axis.X*shift,Y=origin.Y+axis.Y*shift,Z=origin.Z+axis.Z*shift}
            component:K2_SetWorldLocationAndRotation(point,placement.aim,false,{},true)
            component:SetWorldScale3D({X=1,Y=1,Z=1})
            component:SetHiddenInGame(false,false)
            component:SetVisibility(true,false)
            placement.nextIndex=index+1
        end
        state.pendingSegments=nil
    end

    local function continueSegments(actor,state)
        if not state.pendingSegments then return end
        local ok,err=pcall(drawSegments,actor,state,state.pendingSegments)
        if not ok then
            state.pendingSegments=nil
            log("ElectricBeam segment setup failed: " .. tostring(err))
        end
    end

    local function drawImpact(actor,state,shot,origin,position,now,retired)
        local delta=difference(position,origin)
        local distance=math.sqrt(dot(delta,delta))
        if distance<1 then return end
        local length=math.min(distance,maxLength)
        local km=StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        local placement={
            origin=origin,
            axis={X=delta.X/distance,Y=delta.Y/distance,Z=delta.Z/distance},
            aim=km:MakeRotFromX(delta),
            count=math.min(maxSegments,math.ceil(length/segmentLength)),
            nextIndex=1,
            class=StaticFindObject("/Script/Engine.StaticMeshComponent"),
            mesh=load(beamMesh),
            white=load("/Game/VFX/Vehicles/Weapon/TLS/Cascade/Material/MI_TLS_01_Beam4"),
            hidden=load("/Game/Base/Material/VFX/Common/M_Hidden"),
            blue=load("/Game/Mods/AC8J35/XSWL/MaterialControls/MI_XSWL_CoreBlueStock"),
            red=load("/Game/Mods/AC8J35/XSWL/MaterialControls/MI_XSWL_CoreRed_Stock"),
        }
        assert(valid(placement.mesh) and valid(placement.white) and valid(placement.hidden)
            and valid(placement.blue) and valid(placement.red),"ElectricBeam materials unavailable")
        hideSegments(state)
        state.segments=state.segments or {}
        state.pendingSegments=placement
        state.hideAt=now+3
        state.deadline=os.clock()+3
        log("r125A2 sound start id=" .. tostring(shot.id))
        local audioOk,audioError=pcall(function()
            local sound=load("/Game/Mods/AC8J35/XSWL/SC_XSWL_Ray")
            local gameplay=StaticFindObject("/Script/Engine.Default__GameplayStatics")
            assert(valid(sound) and valid(gameplay),"ray audio resources unavailable")
            gameplay:PlaySound2D(actor,sound,1,1,0,nil,actor,false)
        end)
        if audioOk then log("r125A2 sound submitted id=" .. tostring(shot.id))
        else log("XSWL ray sound error: " .. tostring(audioError)) end
        log(("ElectricBeam pooled segments=%d covered_m=%.1f target_m=%.1f projectile=%s retired=%s"):format(
            placement.count,placement.count*segmentLength/100,length/100,tostring(shot.id),tostring(retired==true)))
    end


    local function sampleFuze(projectile,shot,position)
        if not valid(shot.target) then
            local target=projectile:GetTargetToHome()
            if valid(target) then
                shot.target=target
                shot.previousOffset=nil
            else
                shot.previousOffset=nil
                return
            end
        end
        local offset=difference(position,shot.target:K2_GetActorLocation())
        local distance=math.sqrt(dot(offset,offset))
        shot.closest=math.min(shot.closest or math.huge,distance)
        local previous=shot.previousOffset
        if previous then
            local delta=difference(offset,previous)
            local lengthSquared=dot(delta,delta)
            if lengthSquared>0 then
                local fraction=math.max(0,math.min(1,-dot(previous,delta)/lengthSquared))
                local nearest={X=previous.X+fraction*delta.X,Y=previous.Y+fraction*delta.Y,
                    Z=previous.Z+fraction*delta.Z}
                shot.closestInterpolated=math.min(shot.closestInterpolated or math.huge,
                    math.sqrt(dot(nearest,nearest)))
            end
        end
        shot.previousOffset=offset
        local radius=projectile.ExplosionRadius
        if type(radius)=="number" then shot.fuzeRadius=radius end
    end

    local hookOk,hookError=pcall(RegisterHook,"/Script/Live.LiveWeaponBase:OnImpact",function(context,hit)
        if not next(states) then return end
        local ok,err=pcall(function()
            local projectile=context:get()
            if not valid(projectile) then return end
            local id=projectile:GetAddress()
            local shot=tracked[id]
            local actor=projectile.OwningGameObject
            if not valid(actor) then return end
            local state=states[actor:GetAddress()]
            if not state then return end
            if not shot then
                if projectile:GetClass():GetFName():ToString()~="BP_XSWL_C" then return end
                shot={id=id}
            end
            if shot.impact or state.pending[id] then return end
            shot.impact=true
            local endpoint=vector(projectile:K2_GetActorLocation())
            state.pending[id]={shot=shot,endpoint=endpoint}
            local result=hit:get()
            local point=result and result.ImpactPoint
            if point then
                log(("XSWL OnImpact projectile=%s point=(%.1f,%.1f,%.1f)")
                    :format(tostring(shot.id),point.X,point.Y,point.Z))
            end
        end)
        if not ok then log("XSWL impact probe: " .. tostring(err)) end
    end)
    if not hookOk then log("XSWL impact hook unavailable: " .. tostring(hookError)) end

    LoopInGameThreadWithDelay(100,function()
        local now=os.clock()
        for _,state in pairs(states) do
            if state.deadline and now>=state.deadline then
                hideSegments(state)
                state.deadline,state.hideAt=nil,nil
            end
        end
    end)

    function api.update(actor,now,shots)
        local ownerId=actor:GetAddress()
        local state=states[ownerId] or {shots={},pending={}}
        state.suspended=nil
        states[ownerId]=state
        for id,impact in pairs(state.pending) do
            state.pending[id]=nil
            local flashOk, flash=pcall(launcher.flash,actor,now)
            if flashOk and flash then
                log(("EML muzzle effect activated projectile=%s retired=%s"):format(
                    tostring(impact.shot.id), tostring(impact.retired==true)))
            end
            if not flashOk then log("EML muzzle effect unavailable: " .. tostring(flash)) end
            local ok,err=pcall(function()
                local muzzle=assert(launcher.getMuzzleTransform(actor),"EML muzzle unavailable at ray creation")
                drawImpact(actor,state,impact.shot,vector(muzzle.Translation),impact.endpoint,now,impact.retired)
            end)
            if not ok then log("XSWL fixed impact beam unavailable: " .. tostring(err)) end
        end
        if state.hideAt and now>=state.hideAt then
            state.hideAt=nil
            hideSegments(state)
        end
        continueSegments(actor,state)
        local active={}
        for _,projectile in ipairs(shots) do
            if valid(projectile) and not projectile:IsActorBeingDestroyed() and not projectile:IsDestroyed() then
                local owner=projectile.OwningGameObject
                if valid(owner) and owner:GetAddress()==ownerId then
                    local id=projectile:GetAddress()
                    local shot=state.shots[id]
                    if shot==nil then
                        local ok,result=pcall(start,actor,projectile,now,id)
                        shot=ok and result or {id=id, started=now}
                        if not ok then log("launch setup: " .. tostring(result)) end
                    end
                    tracked[id]=shot
                    local position=projectile:K2_GetActorLocation()
                    shot.lastEndpoint=vector(position)
                    local probed,err=pcall(sampleFuze,projectile,shot,position)
                    if not probed and not shot.probeError then
                        shot.probeError=true
                        log("XSWL fuze sample unavailable: " .. tostring(err))
                    end
                    active[id]=shot
                end
            end
        end
        for id,shot in pairs(state.shots) do
            if not active[id] then
                tracked[id]=nil
                if not shot.impact and not state.pending[id] and shot.lastEndpoint then
                    state.pending[id]={shot=shot,endpoint=shot.lastEndpoint,retired=true}
                    log("XSWL ray queued at projectile retirement id=" .. tostring(id))
                end
                log(("XSWL fuze result projectile=%s closest_sample_m=%.2f closest_segment_m=%.2f radius_m=%.2f impact=%s")
                    :format(tostring(id),(shot.closest or -100)/100,
                        (shot.closestInterpolated or -100)/100,(shot.fuzeRadius or -100)/100,
                        hookOk and tostring(shot.impact==true) or "unavailable"))
            end
        end
        state.shots=active
    end

    function api.detach(id,suspend)
        local state=states[id]
        if suspend and state and state.suspended then return end
        if state then
            pcall(hideSegments,state)
            for projectileId in pairs(state.shots) do
                tracked[projectileId]=nil
            end
        end
        states[id]=suspend and state and {shots={},pending={},segments=state.segments,suspended=true} or nil
    end
    return api
end
