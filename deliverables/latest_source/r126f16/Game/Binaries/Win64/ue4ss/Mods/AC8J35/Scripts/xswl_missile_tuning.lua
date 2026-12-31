-- Native missile tuning for the missile-derived XSWL (r91).
-- Engine-side guidance, proximity fuse and damage are kept from r90, which the
-- user confirmed works. This build changes only what the r90 follow-up asks for
-- on the weapon class side: an 8 km/s entry speed, full foresight lead, a small
-- sphere as the visible projectile, and per-shot speed logging.
return function(valid, log)
    local api = {}

    local SPEED = 2000000.0          -- cm/s, entry and maximum
    local FLIGHT_TIME = 0.6        -- seconds
    local FORESIGHT = 1.0           -- full lead

    local tuning = {
        {"HomingForesightAmount", FORESIGHT},
        {"bShouldDetonateOnMiss", true},
        {"ExplosionRadius", 500.0},
        {"AreaOfEffectDamage", 30.0},
        {"LifeTime", FLIGHT_TIME},
        {"InitialSpeed", SPEED},
        {"SpeedMaximum", SPEED},
        {"Acceleration", 10000000.0},
    }
    local hideClasses = {
        ["ParticleSystemComponent"] = true,
        ["NiagaraComponent"] = true,
        ["PointLightComponent"] = true,
    }

    local function read(object, name)
        local ok, value = pcall(function() return object[name] end)
        if not ok then return nil, tostring(value) end
        return value
    end

    local function describe(value)
        if value == nil then return "nil" end
        if type(value) == "number" then return ("%.3f"):format(value) end
        return tostring(value)
    end

    local function findCDO(actor)
        local activator = valid(actor) and actor.PlayerWeaponActivator
        if not valid(activator) then return nil end
        local equipped = activator.EquippedWeapons
        if not valid(equipped) then return nil end
        for index = 1, equipped.Configs:GetArrayNum() do
            local cdo = equipped.Configs[index].WeaponClassDefaultObject
            if valid(cdo) and cdo:GetClass():GetFName():ToString() == "BP_XSWL_C" then return cdo, equipped.Configs[index] end
        end
        return nil
    end

    local function configureReady(cdo, config)
        local beforeCount=cdo.MaxLoadedCount
        local beforeGroup=cdo.bShouldTreatAsOneWeapon
        assert(type(beforeCount)=="number" and type(beforeGroup)=="boolean",
            "native XSWL ready fields unavailable")
        local slots=config.WeaponSlots:GetArrayNum()
        local ok, err=pcall(function()
            cdo.bShouldTreatAsOneWeapon=true
            cdo.MaxLoadedCount=1
            assert(cdo.MaxLoadedCount==1 and cdo.bShouldTreatAsOneWeapon,
                "XSWL ready policy failed readback")
        end)
        if not ok then
            cdo.MaxLoadedCount=beforeCount
            cdo.bShouldTreatAsOneWeapon=beforeGroup
            error(err)
        end
        log(("ready policy MaxLoadedCount=%d->1 as_one=%s->true physical_slots=%d->%d")
            :format(beforeCount,tostring(beforeGroup),slots,config.WeaponSlots:GetArrayNum()))
    end

    local function tuneClass(cdo)
        local report = {}
        for _, entry in ipairs(tuning) do
            local name, wanted = entry[1], entry[2]
            local before = read(cdo, name)
            local wrote = pcall(function() cdo[name] = wanted end)
            local after = read(cdo, name)
            local matched = after ~= nil and (after == wanted
                or (type(after) == "number" and type(wanted) == "number" and math.abs(after - wanted) < 0.01))
            report[#report + 1] = ("%s:%s->%s%s"):format(name, describe(before), describe(after),
                (wrote and matched) and "" or " WRITE_FAILED")
        end
        local turn=read(cdo,"MaxRotationAngle")
        if type(turn)=="number" and turn>0 then
            local wanted=turn*0.5*(20/8)
            local ok=pcall(function() cdo.MaxRotationAngle=wanted end)
            local actual=read(cdo,"MaxRotationAngle")
            report[#report+1]=("MaxRotationAngle:%s->%s%s"):format(describe(turn),describe(actual),
                (ok and type(actual)=="number" and math.abs(actual-wanted)<0.01) and "" or " WRITE_FAILED")
        else
            report[#report+1]="MaxRotationAngle unavailable"
        end
        log("class tuned " .. table.concat(report, " "))
    end

    -- One pass over the component tree: hide plume/trail components for the baked projectile mesh. Nothing is created at runtime, which is what crashed
    -- in r86.
    local function walk(component, found, depth, active)
        if not valid(component) or depth > 8 then return end
        local className, name = "?", "?"
        pcall(function() className = component:GetClass():GetFName():ToString() end)
        pcall(function() name = component:GetFName():ToString() end)

        if active and hideClasses[className] then
            pcall(function() component:SetVisibility(false, true) end)
            pcall(function() component:Deactivate() end)
            pcall(function() component:SetComponentTickEnabled(false) end)
            pcall(function() component.bAutoActivate = false end)
            found[#found + 1] = name .. "(" .. className .. "):hidden"
        elseif className == "StaticMeshComponent" then
            local mesh=read(component,"StaticMesh")
            if not valid(mesh) or mesh:GetFName():ToString()~="SM_XSWL_BakedSphere" then return end
            local spareVisual=name:match("^Hidden[ _]Missile[ _]Mesh")~=nil
            component:SetVisibility(active and not spareVisual,false)
        end

        local count = 0
        pcall(function() count = component:GetNumChildrenComponents() end)
        for index = 0, count - 1 do
            local child = nil
            pcall(function() child = component:GetChildComponent(index) end)
            walk(child, found, depth + 1, active)
        end
    end

    local function prepare(projectile, active)
        local found = {}
        local root = nil
        pcall(function() root = projectile.RootComponent end)
        walk(root, found, 0, active)
        log("visuals " .. (#found > 0 and table.concat(found, " ") or "no matching components"))
    end

    local function speedOf(projectile)
        local movement = projectile.WeaponMovement
        if not valid(movement) then return nil end
        local v = movement.Velocity
        return math.sqrt(v.X*v.X + v.Y*v.Y + v.Z*v.Z)
    end

    local function scan(actor, now)
        local active, hidden = {}, {}
        for _, projectile in ipairs(FindAllOf("BP_XSWL_C") or {}) do
            if valid(projectile) and not projectile:IsActorBeingDestroyed() then
                local owner = projectile.OwningGameObject
                if valid(owner) and owner:GetAddress() == actor:GetAddress() then
                    local id = projectile:GetAddress()
                    if projectile:IsDestroyed() then
                        if not api.hidden[id] then
                            prepare(projectile,false)
                        end
                        hidden[id]=true
                    else
                        active[id] = true
                        local speed = speedOf(projectile)
                        local entry = api.shots[id]
                        if not entry then
                            entry = {first = speed, max = speed or 0, start = now}
                            api.shots[id] = entry
                            prepare(projectile,true)
                            local p = projectile:K2_GetActorLocation()
                            log(("shot start pos=(%.0f,%.0f,%.0f) speed=%.0f cm/s homing=%s")
                                :format(p.X, p.Y, p.Z, speed or -1, tostring(read(projectile, "bIsHoming"))))
                        elseif speed and speed > entry.max then
                            entry.max = speed
                        end
                    end
                end
            end
        end
        api.hidden=hidden
        for id, entry in pairs(api.shots) do
            if not active[id] then
                log(("shot end speed_first=%.0f speed_max=%.0f lifetime=%.2fs")
                    :format(entry.first or -1, entry.max or -1, now - entry.start))
                api.shots[id] = nil
            end
        end
    end

    function api.update(actor, now)
        if not actor:IsPlayerControlled() or not actor:IsLocallyControlled() then return end
        if not api.tuned then
            local cdo, config = findCDO(actor)
            if valid(cdo) then
                api.tuned = true
                tuneClass(cdo)
                local ok, err=pcall(configureReady,cdo,config)
                if not ok then log("ready policy unavailable: " .. tostring(err)) end
            end
        end
        local ok, err = pcall(scan, actor, now)
        if not ok then log("scan failed: " .. tostring(err)) end
    end

    api.shots = {}
    api.hidden = {}
    return api
end
