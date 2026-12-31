return function(load, valid, launcher, log)
    local api, states, tracked = {}, {}, {}
    -- No per-slot stock material overrides: the mesh's four slots are the
    -- additive M_XSWL_Beam_* materials.  One shared MaterialInstanceDynamic
    -- per slot drives the Fade parameter for every segment of the shot.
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
    local beamLifetime=3.0

    local function destroySegments(state, reason)
        local segments=state.segments or {}
        local destroyed=0
        for _,component in pairs(segments) do
            if valid(component) then
                pcall(function()
                    component:SetVisibility(false,false)
                    component:SetHiddenInGame(true,false)
                    component:K2_DestroyComponent(component:GetOwner())
                end)
                destroyed=destroyed+1
            end
        end
        state.segments={}
        state.pendingSegments=nil
        state.startTime=nil
        state.deadline=nil
        state.alpha=nil
        if reason and destroyed>0 then
            log(("ElectricBeam destroyed segments=%d reason=%s"):format(destroyed,reason))
        end
    end

    local function fadeAt(age)
        local t=math.max(0,math.min(1,age/beamLifetime))
        return 1-(t*t*(3-2*t))
    end

    local function setBeamFade(state,alpha)
        if state.alpha==alpha then return end
        state.alpha=alpha
        for _,material in ipairs(state.beamMaterials or {}) do
            if valid(material) then
                pcall(function() material:SetScalarParameterValue(FName("Fade"),alpha) end)
            end
        end
    end

    local function applyFade(state,now)
        if not state.startTime then return false end
        local age=now-state.startTime
        if age>=beamLifetime then
            destroySegments(state,"expired")
            return false
        end
        setBeamFade(state,fadeAt(age))
        return true
    end

    local function ensureBeamMaterials(state,component)
        if state.beamMaterials then return true end
        local materials={}
        for slot=0,3 do
            local parent=component:GetMaterial(slot)
            if not valid(parent) then
                return false,("slot %d parent material unavailable"):format(slot)
            end
            local material=component:CreateDynamicMaterialInstance(slot,parent,FName("XSWLBeamSlot"..slot))
            if not valid(material) then
                return false,("slot %d dynamic material unavailable"):format(slot)
            end
            materials[slot+1]=material
        end
        state.beamMaterials=materials
        local alpha=state.alpha or 1.0
        state.alpha=nil
        setBeamFade(state,alpha)
        log("ElectricBeam material slots ready=4 fade=Fade lifetime_s=3.0")
        return true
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
                component:SetStaticMesh(placement.mesh)
                local materialsOk,materialsError=ensureBeamMaterials(state,component)
                if not materialsOk then
                    pcall(function() component:K2_DestroyComponent(actor) end)
                    error("ElectricBeam materials unavailable: "..tostring(materialsError))
                end
                for slot=0,3 do component:SetMaterial(slot,state.beamMaterials[slot+1]) end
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
        }
        assert(valid(placement.mesh),"ElectricBeam mesh unavailable")
        destroySegments(state,"replaced")
        state.segments=state.segments or {}
        state.pendingSegments=placement
        state.startTime=os.clock()
        state.deadline=state.startTime+beamLifetime
        setBeamFade(state,1.0)
        log("r125A2 sound start id=" .. tostring(shot.id))
        local audioOk,audioError=pcall(function()
            local sound=load("/Game/Mods/AC8J35/XSWL/SC_XSWL_Ray")
            local gameplay=StaticFindObject("/Script/Engine.Default__GameplayStatics")
            assert(valid(sound) and valid(gameplay),"ray audio resources unavailable")
            gameplay:PlaySound2D(actor,sound,1,1,0,nil,actor,false)
        end)
        if audioOk then log("r125A2 sound submitted id=" .. tostring(shot.id))
        else log("XSWL ray sound error: " .. tostring(audioError)) end
        log(("ElectricBeam segments=%d covered_m=%.1f target_m=%.1f projectile=%s retired=%s lifetime_s=%.1f destroy=component"):format(
            placement.count,placement.count*segmentLength/100,length/100,tostring(shot.id),tostring(retired==true),beamLifetime))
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
            if state.startTime then applyFade(state,now) end
        end
    end)

    function api.update(actor,now)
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
        if state.startTime then applyFade(state,os.clock()) end
        continueSegments(actor,state)
        local active={}
        for _,projectile in ipairs(FindAllOf("BP_XSWL_C") or {}) do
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
        if state then
            pcall(function() destroySegments(state,"detach") end)
            for projectileId in pairs(state.shots) do
                tracked[projectileId]=nil
            end
        end
        states[id]=nil
    end
    return api
end
