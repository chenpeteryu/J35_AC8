-- Show the source animation while AC8 reports an intermediate gear position.
return function(load, valid)
    local path = "/Game/Mods/AC8J35/GearMotion/"
    local active = {}
    local none = FName("None")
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

    local function update(state)
        local actor = state.actor
        local ok, rate = pcall(function() return actor:GetGearDownRate() end)
        if not ok or type(rate) ~= "number" or not (rate > 0.001 and rate < 0.999) then
            restore(state)
            if ok and type(rate) == "number" and valid(state.on) then
                state.on:SetHiddenInGame(rate <= 0.001, false)
            end
            return
        end
        if not valid(state.on) or not valid(state.off) then return end
        if not valid(state.clip) then prepare(state, actor) end
        -- Falling rate plays the deployed source clip backwards.
        state.clip:SetPosition(rate * state.duration, false)
        if not state.hidden then
            state.onHidden, state.offHidden = state.on.bHiddenInGame, state.off.bHiddenInGame
            state.hidden = true
            state.clip:SetVisibility(true, false)
            print("[AC8J35 gear] source clip active, gear rate=" .. tostring(rate) .. "\n")
        end
        state.on:SetHiddenInGame(true, false)
        state.off:SetHiddenInGame(true, false)
    end

    LoopInGameThreadWithDelay(25, function()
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
    return function(actor)
        local id = actor:GetAddress()
        if not active[id] then
            active[id] = {actor = actor, on = actor.LandingGearOnMesh, off = actor.LandingGearOffMesh}
        end
    end
end
