-- Bind the NUKE module to J-35 and keep native hit callbacks free of effect work.
return function(directory, load, valid, bay)
    local config = dofile(directory .. "nuke_config.lua")
    local current, pending, weapons, knownOwners = nil, {}, {}, {}
    local selectedSlot
    local zero = {X=0,Y=0,Z=0}
    local white = {R=1,G=1,B=1,A=1}
    local classes = {}
    local marker = config.weapon.projectileClass

    local function native(path)
        if not valid(classes[path]) then classes[path] = StaticFindObject(path) end
        return classes[path]
    end
    local function gameplay()
        return native("/Script/Engine.Default__GameplayStatics")
    end
    local function component(actor, name)
        local class = native("/Script/Engine." .. name)
        return actor:AddComponentByClass(class, false, actor.RootComponent:GetRelativeTransform(), false)
    end
    local function destroy(object)
        if valid(object) then pcall(function() object:K2_DestroyComponent(object:GetOwner()) end) end
    end
    local function log(message) print("[AC8J35 NUKE] " .. message .. "\n") end

    local previewStatus
    local function configurePreviewRadius(actor)
        local activator = actor.PlayerWeaponActivator
        if not valid(activator) or not valid(activator.EquippedWeapons) then return end
        local configs = activator.EquippedWeapons.Configs
        for index = 1, configs:GetArrayNum() do
            local cdo = configs[index].WeaponClassDefaultObject
            if valid(cdo) and cdo:GetClass():GetFName():ToString() == marker then
                local radius, nativeDamage = cdo.ExplosionRadius, cdo.AreaOfEffectDamage
                assert(type(radius) == "number" and type(nativeDamage) == "number", "NUKE radius properties unavailable")
                assert(cdo.bShouldDetonateOnMiss == false, "NUKE proximity fuse must be off for radius test")
                local desired = config.damage.radiusCm
                if radius == desired and nativeDamage == 0 then return "ready" end
                local ok, reason = pcall(function()
                    cdo.AreaOfEffectDamage = 0
                    assert(cdo.AreaOfEffectDamage == 0, "native splash disable failed")
                    cdo.ExplosionRadius = desired
                    assert(cdo.ExplosionRadius == desired, "native radius readback failed")
                end)
                if not ok then
                    pcall(function() cdo.ExplosionRadius = radius end)
                    pcall(function() cdo.AreaOfEffectDamage = nativeDamage end)
                    error(reason, 0)
                end
                return "ready"
            end
        end
    end

    local deps = {
        now = function(actor) return gameplay():GetTimeSeconds(actor) end,
        requestBay = bay.requestNuke,
        readBayFraction = bay.fraction,
        readSelected = function(actor)
            if not selectedSlot then
                RegisterCustomProperty({Name="J35NukeSelectedSlot", Type=PropertyTypes.IntProperty,
                    BelongsToClass="/Script/Live.LivePlayerWeaponActivator", OffsetInternal=0x308})
                selectedSlot = true
            end
            local av = actor.PlayerWeaponActivator
            if not valid(av) or not valid(av.EquippedWeapons) then return end
            local configs = av.EquippedWeapons.Configs
            local slot = tonumber(av.J35NukeSelectedSlot)
            if not slot or slot < 0 or slot > 2 or slot + 2 > configs:GetArrayNum() then return end
            local cdo = configs[slot + 2].WeaponClassDefaultObject
            if valid(cdo) then return cdo:GetClass():GetFName():ToString() end
        end,
        readAmmo = function(actor)
            local av = actor.PlayerWeaponActivator
            if not valid(av) or not valid(av.EquippedWeapons) then return end
            local configs = av.EquippedWeapons.Configs
            for index = 1, configs:GetArrayNum() do
                local cdo = configs[index].WeaponClassDefaultObject
                if valid(cdo) and cdo:GetClass():GetFName():ToString() == marker then
                    return av:GetWeaponCount(index - 1)
                end
            end
        end,
        spawnCloud = function(point, blast, lastFrame, fps)
            local mat = load("/Game/NukeBaked/M_J35E1", false)
            if not valid(mat) then log("E1 unavailable, retaining smoke") return nil end
            local cloud = component(current, "HeterogeneousVolumeComponent")
            if not valid(cloud) then return nil end
            local smoke = {"E_NUKE_SmokeColumn","E_NUKE_SmokeMid","E_NUKE_SmokePlume"}
            local ok, reason = pcall(function()
                cloud:SetAbsolute(true,true,true)
                cloud:SetCollisionEnabled(0)
                cloud:SetCastShadow(false)
                cloud.bPivotAtCentroid = true
                cloud:SetMaterial(0,mat)
                cloud:SetVolumeResolution({X=128,Y=224,Z=128})
                cloud:K2_SetWorldRotation({Pitch=0,Yaw=0,Roll=-90},true)
                cloud:SetWorldScale3D({X=1062.5,Y=138500/224,Z=1062.5})
                cloud:K2_SetWorldLocation({X=point.X,Y=point.Y,Z=point.Z+69250},false,{},true)
                cloud:SetPlaying(false)
                cloud:SetLooping(false)
                cloud:SetStartFrame(0)
                cloud:SetEndFrame(lastFrame)
                cloud:SetFrameRate(fps)
                cloud:SetFrame(0)
                cloud:SetVisibility(true,false)
                cloud:Play()
                if valid(blast) then
                    for _,name in ipairs(smoke) do blast:SetEmitterEnable(FName(name),false) end
                end
            end)
            if not ok then
                destroy(cloud)
                for _,name in ipairs(smoke) do pcall(function() blast:SetEmitterEnable(FName(name),true) end) end
                log("E1 fallback: "..tostring(reason))
                return nil
            end
            log("E1 volume started at impact")
            return cloud
        end,
        spawnSystem = function(path, point, scale)
            -- 与 XSWL 的 spawnParticle 同款：先以 bAutoActivate=false 生成，再显式可见 + 激活。
            local template = load(path, false)
            if not valid(template) then return nil end
            local component = gameplay():SpawnEmitterAtLocation(current, template, point,
                {Pitch=0,Yaw=0,Roll=0}, {X=scale,Y=scale,Z=scale}, true, 0, false)
            if not valid(component) then return nil end
            pcall(function() component:SetCollisionEnabled(0) end)
            pcall(function() component:SetCastShadow(false) end)
            pcall(function() component:SetVisibility(true, false) end)
            local activated, reason = pcall(function() component:Activate(true) end)
            if not activated then
                log("blast activation failed: " .. tostring(reason))
                destroy(component)
                return nil
            end
            return component
        end,
        destroySystem = destroy,
        traceGround = function(point)
            local hit = {}
            local ks = native("/Script/Engine.Default__KismetSystemLibrary")
            local below = {X=point.X,Y=point.Y,Z=point.Z-1000000}
            if ks:LineTraceSingle(current, point, below, 0, false, {current}, 0, hit, true, white, white, 0) then
                return {location=hit.ImpactPoint}
            end
        end,
        spawnDecal = function(path, point, width, life)
            return gameplay():SpawnDecalAtLocation(current, load(path, false),
                {X=10000,Y=width,Z=width}, point, {Pitch=-90,Yaw=0,Roll=0}, life)
        end,
        destroyDecal = destroy,
        spawnLight = function(point, params)
            local light = component(current, "PointLightComponent")
            if not valid(light) then return nil end
            -- PointLightComponent 不是 PrimitiveComponent：SetCastShadow 在这里会被解析成
            -- 属性（TrivialObject），调用即报错。改为写属性，并整段兜底。
            pcall(function()
                light:K2_SetWorldLocation(point, false, {}, true)
                light:SetIntensity(params.intensity)
                light:SetAttenuationRadius(params.radiusCm)
                pcall(function() light.CastShadow = false end)
            end)
            return light
        end,
        updateLight = function(light, strength)
            if valid(light) then light:SetIntensity(config.fx.light.intensity * strength) end
        end,
        destroyLight = destroy,
        createTint = function(actor)
            -- 对齐 PW-Mk.I EUFB scene-v25：SceneColorTint + WhiteTemp，组件打 tag 便于回收。
            local tag = 'AC8NUKE_SceneTint'
            local ppClass = native("/Script/Engine.PostProcessComponent")
            local cached = actor:FindComponentByTag(ppClass, FName(tag))
            if valid(cached) then return cached end
            local c = actor:AddComponentByClass(ppClass, true, actor.RootComponent:GetRelativeTransform(), false)
            if not valid(c) then return end
            c.ComponentTags[c.ComponentTags:GetArrayNum() + 1] = FName(tag)
            local tint = config.fx.tint
            c.bUnbound = true
            c.Priority = tint.priority
            c.bEnabled = true
            c.Settings.bOverride_WhiteTemp = true
            c.Settings.WhiteTemp = tint.whiteTemp
            c.Settings.bOverride_SceneColorTint = true
            local color = c.Settings.SceneColorTint
            color.R = tint.color[1]
            color.G = tint.color[2]
            color.B = tint.color[3]
            color.A = tint.color[4] or 1
            return c
        end,
        setTintWeight = function(c, weight) if valid(c) then c.BlendWeight = weight end end,
        destroyTint = destroy,
        cameraLocation = function()
            local c = gameplay():GetPlayerCameraManager(current, 0)
            return valid(c) and c:GetCameraLocation() or nil
        end,
        startCameraFade = function(strength, life)
            local c = gameplay():GetPlayerCameraManager(current, 0)
            if valid(c) then c:StartCameraFade(strength, 0, life, white, false, false) end
        end,
        collectTargets = function(point, radius)
            local av = current.PlayerWeaponActivator
            local selection = valid(av) and av.CachedTargetSelection
            if not valid(selection) or not selection.AllyGameObjects then return {} end
            local allies, found, targets = {[current:GetAddress()]=true}, {}, {}
            local list = selection.AllyGameObjects
            for i = 1, list:GetArrayNum() do
                if valid(list[i]) then allies[list[i]:GetAddress()] = true end
            end
            for _, name in ipairs({"TargetCandidates","UnTargetableCandidates","MainTargetObjects","SubTargetObjects"}) do
                list = selection[name]
                if list then
                    for i = 1, list:GetArrayNum() do
                        local target = list[i]
                        if valid(target) then
                            local id = target:GetAddress()
                            if not found[id] and not allies[id] and target:IsActivated() and target:IsAlive() and not target.bIsInvincible then
                                found[id] = true
                                local q = target:GetLeadPoint()
                                if (q.X-point.X)^2+(q.Y-point.Y)^2+(q.Z-point.Z)^2 <= radius^2 then
                                    targets[#targets + 1] = {actor=target,health=target:GetHealth(),minHealth=target:GetMinHealth()}
                                end
                            end
                        end
                    end
                end
            end
            return targets
        end,
        applyDamage = function(entry, floor)
            if valid(entry.actor) then
                local delta = floor - entry.actor:GetHealth()
                if delta < 0 then entry.actor:ModifyHealth(delta, current, true) end
            end
        end,
        log = log,
    }
    local launcher = dofile(directory .. "nuke_launcher.lua").create(config, deps)

    local function capture(context, hitRef)
        local weapon = context:get()
        if not valid(weapon) or weapon:GetClass():GetFName():ToString() ~= marker then return end
        local owner = weapon.OwningGameObject
        if not valid(owner) or not knownOwners[owner:GetAddress()] then return end
        local hit = hitRef:get()
        local point = hit and hit.ImpactPoint
        if not point then return end
        local id = owner:GetAddress()
        pending[id] = pending[id] or {}
        local queue = pending[id]
        local key = weapon:GetAddress()
        if not queue[key] then queue[key] = {X=point.X,Y=point.Y,Z=point.Z} end
    end

    local hookAttempted
    return {
        update = function(actor, dt)
            if not hookAttempted then
                hookAttempted = true
                local installed, err = pcall(RegisterHook, "/Script/Live.LiveWeaponBase:OnImpact", function(context, hit)
                    local ok, reason = pcall(capture, context, hit)
                    if not ok then log("impact probe: " .. tostring(reason)) end
                end)
                log(installed and "impact hook installed" or ("impact hook unavailable: " .. tostring(err)))
            end
            local id = actor:GetAddress()
            knownOwners[id] = true
            local track = weapons[id] or {}
            weapons[id] = track
            current = actor
            local queue = pending[id]
            pending[id] = nil
            local ok, reason = pcall(function()
                local seen = {}
                for _, projectile in ipairs(FindAllOf(marker) or {}) do
                    if valid(projectile) and valid(projectile.OwningGameObject)
                        and projectile.OwningGameObject:GetAddress() == id then
                        local key = projectile:GetAddress()
                        local active = not projectile:IsDestroyed()
                        seen[key] = true
                        if active and not track[key] then
                            launcher.forgetWeapon(projectile)
                            local q = projectile:K2_GetActorLocation()
                            log(string.format("native release world cm %.1f %.1f %.1f", q.X, q.Y, q.Z))
                        end
                        track[key] = active
                    end
                end
                for key in pairs(track) do if not seen[key] then track[key] = nil end end
                if queue then
                    for weaponKey, point in pairs(queue) do
                        launcher.onCapturedImpact(actor, weaponKey, point)
                    end
                end
                local previewOk, result = pcall(configurePreviewRadius, actor)
                if result and result ~= previewStatus then
                    previewStatus = result
                    if previewOk then
                        log(string.format("preview candidate ExplosionRadius=%.0f cm, native splash=0", config.damage.radiusCm))
                    else
                        log("preview radius setup failed: " .. tostring(result))
                    end
                end
                launcher.update(actor, dt)
            end)
            current = nil
            if not ok then error(reason, 0) end
        end,
        detach = function(actor, id)
            knownOwners[id], pending[id], weapons[id] = nil, nil, nil
            launcher.clear(actor, id)
            launcher.resetSeen()
        end,
    }
end
