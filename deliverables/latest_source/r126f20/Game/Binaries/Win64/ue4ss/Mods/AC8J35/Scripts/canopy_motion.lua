-- Replace the exterior lid during the hangar departure closure only.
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
            local elapsed = now - state.start
            if elapsed >= state.duration then
                restore(state)
                print("[AC8J35 canopy] closure clip completed\n")
            else
                state.clip:SetPosition(math.max(0, elapsed), false)
            end
            return
        end
        if state.played or not body:DoesSocketExist(bone) then return end
        -- Compare the bone in parent space to the donor rig reference.
        local q = body:GetSocketTransform(bone, 3).Rotation
        local dot = math.abs(-0.1478094139*q.Z - 0.9890158629*q.W)
        local angle = math.deg(2*math.acos(math.min(1, dot)))
        local previous = state.angle
        state.angle = angle
        if angle > 10 and angle < 70 and previous and previous-angle > 0.18 then
            state.falling = state.falling + 1
        else
            state.falling = 0
        end
        if state.falling < 2 then return end
        prepare(state)
        state.clip:SetPosition(0, false)
        body:HideBoneByName(bone, 0)
        state.hidden = true
        state.clip:SetVisibility(true, false)
        state.start, state.played = now, true
        print("[AC8J35 canopy] closure clip started at native angle=" .. tostring(angle) .. "\n")
    end

    local function watch(actor)
        if not actor:GetFullName():find("/Game/Maps/Hangar/", 1, true) then return end
        local id = actor:GetAddress()
        if not states[id] and valid(actor.PlaneBodyMesh) then
            states[id] = {actor=actor, body=actor.PlaneBodyMesh, falling=0}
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
