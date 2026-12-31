-- Use the baked J35 exterior lid for both display and player instances.
return function(load, valid)
    local states = {}
    local bone = FName("BN_Canopy_01")
    local none = FName("None")
    local path = "/Game/Mods/AC8J35/CanopyMotion/"
    local identity = {Translation={X=0,Y=0,Z=0},
        Rotation={X=0,Y=0,Z=0,W=1}, Scale3D={X=1,Y=1,Z=1}}

    local function restore(state)
        if valid(state.clip) then state.clip:SetVisibility(false, false) end
        if state.hidden and valid(state.body) then state.body:UnHideBoneByName(bone) end
        state.closed, state.peak = false, nil
        state.hidden = false
        state.start = nil
    end

    local function prepare(state)
        local mesh = load(path .. "SK_J35_CanopyLid", false)
        local anim = load(path .. "A_J35_CanopyLid_Close", false)
        local class = StaticFindObject("/Script/Engine.SkeletalMeshComponent")
        assert(valid(class), "no skeletal component class")
        local clip = state.actor:AddComponentByClass(class, true, identity, false)
        assert(valid(clip), "no canopy component")
        state.clip = clip
        clip:SetVisibility(false, false)
        assert(clip:K2_AttachToComponent(state.body, none, 0, 0, 0, false) ~= false)
        clip:K2_SetRelativeTransform(identity, false, {}, true)
        clip:SetCollisionEnabled(0)
        clip:SetSkeletalMeshAsset(mesh)
        clip:SetAnimationMode(1, true)
        clip:SetAnimation(anim)
        clip:Stop()
        state.duration = anim:GetPlayLength()
        assert(state.duration > 3 and state.duration < 4, "unexpected canopy clip duration")
    end

    local function update(state)
        local body = state.body
        if not valid(body) or not body:IsVisible() or body.bHiddenInGame then
            restore(state)
            return
        end
        local now = state.actor:GetGameTimeSinceCreation()
        if state.start then
            if now - state.start < state.duration then return end
            state.start = nil
            state.closed = true
            state.clip:Stop()
            state.clip:SetPosition(state.duration, false)
        end
        if not body:DoesSocketExist(bone) then return end
        -- The shared body supplies an open/close event only, never the lid pose.
        local q = body:GetSocketTransform(bone, 3).Rotation
        local dot = math.abs(-0.1478094139*q.Z - 0.9890158629*q.W)
        local angle = math.deg(2*math.acos(math.min(1, dot)))
        if state.closed then
            if angle < 10 then return end
            state.closed = false
            state.clip:SetPosition(0, false)
            state.peak = nil
        end
        if not state.hidden and angle < 3 then return end
        if not valid(state.clip) then prepare(state) end
        if not state.hidden then
            state.clip:SetPosition(0, false)
            body:HideBoneByName(bone, 0)
            state.hidden = true
            state.clip:SetVisibility(true, false)
        end
        state.peak = math.max(state.peak or 0, angle)
        if state.peak - angle < 0.35 then return end
        state.clip:SetPosition(0, false)
        state.clip:Play(false)
        state.start = now
        print("[AC8J35 canopy] J35 native playback " .. state.actor:GetFullName() .. "\n")
    end

    local function watch(actor)
        local id = actor:GetAddress()
        if not states[id] and valid(actor.PlaneBodyMesh) then
            states[id] = {actor=actor, body=actor.PlaneBodyMesh, closed=false}
        end
    end

    LoopInGameThreadWithDelay(25, function()
        for _, actor in ipairs(FindAllOf("BP_PlayerPlane_J350001_j35_C") or {}) do
            if valid(actor) then watch(actor) end
        end
        for id, state in pairs(states) do
            if not valid(state.actor) then
                states[id] = nil
            elseif not state.failed then
                local ok, problem = pcall(update, state)
                if not ok then
                    pcall(restore, state)
                    state.failed = true
                    print("[AC8J35 canopy] native fallback: " .. tostring(problem) .. "\n")
                end
            end
        end
    end)
    return watch
end
