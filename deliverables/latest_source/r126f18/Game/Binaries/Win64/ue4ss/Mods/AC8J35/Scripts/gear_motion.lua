-- Show the source animation while AC8 reports an intermediate gear position.
return function(load, valid)
    local path = "/Game/Mods/AC8J35/GearMotion/"
    local active = {}
    local none = FName("None")
    local tires = {FName("BN_L_Tire_01"), FName("BN_R_Tire_01")}
    local identity = {Translation = {X = 0, Y = 0, Z = 0},
        Rotation = {X = 0, Y = 0, Z = 0, W = 1}, Scale3D = {X = 1, Y = 1, Z = 1}}
    local function restore(state)
        if valid(state.clip) then state.clip:SetVisibility(false, false) end
        if state.hidden then
            state.hidden = false
            if valid(state.on) then state.on:SetHiddenInGame(state.onHidden, false) end
            if valid(state.off) then state.off:SetHiddenInGame(state.offHidden, false) end
        end
    end

    local function prepare(state, actor)
        local mesh = load(path .. "SK_J35_GearMotion", false)
        local animation = load(path .. "A_J35_Gear_Deploy", false)
        local class = StaticFindObject("/Script/Engine.SkeletalMeshComponent")
        assert(valid(class), "gear visual component class unavailable")
        local clip = actor:AddComponentByClass(class, true, identity, false)
        assert(valid(clip), "gear visual component unavailable")
        state.clip = clip
        clip:SetVisibility(false, false)
        assert(clip:K2_AttachToComponent(state.on, none, 0, 0, 0, false) ~= false,
            "gear visual component attachment failed")
        clip:SetCollisionEnabled(0)
        clip:SetSkeletalMeshAsset(mesh)
        clip:SetAnimationMode(1, true)
        clip:SetAnimation(animation)
        clip:Stop()
        state.duration = animation:GetPlayLength()
        assert(state.duration > 0, "gear deploy animation has no duration")
    end

    local function phase(state)
        local ok, rate = pcall(function() return state.actor:GetGearDownRate() end)
        if ok and type(rate) == "number" and rate > 0.001 and rate < 0.999 then
            return rate, "rate"
        end
        local on, off = state.on, state.off
        if state.actor:IsOnGround() or not on:IsVisible() or off:IsVisible() then return end
        if on.bHiddenInGame and not state.hidden then return end
        if not on:DoesSocketExist(tires[1]) or not on:DoesSocketExist(tires[2]) then return end
        local left = on:GetSocketTransform(tires[1], 2).Translation.X
        local right = on:GetSocketTransform(tires[2], 2).Translation.X
        if math.abs(left-right) > 8 then return end
        local x = (left+right)*0.5
        if x < -160 or x > 25 then return end
        -- Component-space X is stable under suspension compression in the recorded samples.
        local estimate = math.max(0, math.min(1, (13.5-x)/162))
        if estimate > 0.04 then return estimate, "tire pose" end
    end

    local function update(state)
        local actor = state.actor
        if not valid(state.on) or not valid(state.off) then
            restore(state)
            return
        end
        local rate, source = phase(state)
        if not rate then
            restore(state)
            return
        end
        if not valid(state.clip) then prepare(state, actor) end
        -- Falling rate plays the deployed source clip backwards.
        state.clip:SetPosition(rate * state.duration, false)
        if not state.hidden then
            state.onHidden, state.offHidden = state.on.bHiddenInGame, state.off.bHiddenInGame
            state.hidden = true
            state.clip:SetVisibility(true, false)
            print("[AC8J35 gear] source clip active, " .. source .. "=" .. tostring(rate) .. "\n")
        end
        state.on:SetHiddenInGame(true, false)
        state.off:SetHiddenInGame(true, false)
    end

    local function watch(actor)
        local id = actor:GetAddress()
        if not active[id] and valid(actor.LandingGearOnMesh) and valid(actor.LandingGearOffMesh) then
            active[id] = {actor = actor, on = actor.LandingGearOnMesh, off = actor.LandingGearOffMesh}
        end
    end

    local scan = 0
    LoopInGameThreadWithDelay(25, function()
        if scan == 0 then
            for _, actor in ipairs(FindAllOf("BP_PlayerPlane_J350001_j35_C") or {}) do
                if valid(actor) then watch(actor) end
            end
        end
        scan = (scan + 1) % 4
        for id, state in pairs(active) do
            if not valid(state.actor) then
                active[id] = nil
            elseif not state.failed then
                local ok, message = pcall(update, state)
                if not ok then
                    pcall(restore, state)
                    state.failed = true
                    print("[AC8J35 gear] using native gear: " .. tostring(message) .. "\n")
                end
            end
        end
    end)
    return watch
end
