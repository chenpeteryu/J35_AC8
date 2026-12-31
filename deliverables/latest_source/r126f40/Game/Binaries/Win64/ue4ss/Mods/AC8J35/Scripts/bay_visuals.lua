-- Play the bay doors from the selected SP requests and native PL10 rack motion.
return function(load, valid, live)
    live=live or valid
    local base = "/Game/Mods/AC8J35/Bay/"
    local states = {}
    local none = FName("None")
    local openTime, closeTime= 0.14, 0.18
    local identity = {Translation = {X=0,Y=0,Z=0}, Rotation = {X=0,Y=0,Z=0,W=1}, Scale3D={X=1,Y=1,Z=1}}

    local function attach(state)
        local mesh = load(base .. "SK_J35_Bay", false)
        local animation = load(base .. "A_J35_Bay_Open", false)
        local class = StaticFindObject("/Script/Engine.SkeletalMeshComponent")
        assert(valid(class), "bay component class missing")
        local door = state.actor:AddComponentByClass(class, true, identity, false)
        assert(valid(door), "bay mesh component could not be created")
        state.door = door
        assert(door:K2_AttachToComponent(state.body, none, 0, 0, 0, false) ~= false, "bay mount failed")
        door:SetCollisionEnabled(0)
        door:SetSkeletalMeshAsset(mesh)
        door:SetAnimationMode(1, true)
        door:SetAnimation(animation)
        door:Stop()
        door:SetPosition(0, false)
        state.duration = animation:GetPlayLength()
        assert(state.duration > 0, "bay animation duration missing")
        print("[AC8J35 bay sync] attached 18 door pieces " .. state.actor:GetFullName() .. "\n")
    end

    local function selected(a)
        local av=a.PlayerWeaponActivator
        if not valid(av) or not valid(av.EquippedWeapons) then return end
        local slot=tonumber(av.XSWLSelectedWeaponSlotV1)
        local configs=av.EquippedWeapons.Configs
        if not slot or slot<0 or slot>2 or slot+2>configs:GetArrayNum() then return end
        local cdo=configs[slot+2].WeaponClassDefaultObject
        if valid(cdo) then return cdo:GetClass():GetFName():ToString() end
    end
    local left, right = FName("SOC_Msl_01"), FName("SOC_Msl_02")
    local function rackMoved(body)
        local l = body:GetSocketTransform(left, 2).Translation
        local r = body:GetSocketTransform(right, 2).Translation
        -- r26 recorded rest at X=23.14, Z=-62.01. Test X/Z so the same
        -- threshold applies to both sides.
        return (l.X-23.14)^2+(l.Z+62.01)^2 > 4 or (r.X-23.14)^2+(r.Z+62.01)^2 > 4
    end

    local function followRack(state,weapon,now)
        local body=state.body
        local rack=false
        if weapon=="BP_PL10_C" and body:DoesSocketExist(left) and body:DoesSocketExist(right) then
            rack=rackMoved(body)
        else
            state.keepOpenUntil=-math.huge
        end
        if rack then state.keepOpenUntil=now+0.10 end
        if rack~=state.rack then
            state.rack=rack
            if rack then
                local l=body:GetSocketTransform(left,2).Translation
                local r=body:GetSocketTransform(right,2).Translation
                print(("[F40 bay] rack active t=%.3f Lxz=%.2f,%.2f Rxz=%.2f,%.2f\n"):format(now,l.X,l.Z,r.X,r.Z))
            else
                print(("[F40 bay] rack inactive t=%.3f\n"):format(now))
            end
        end
    end

    local function update(state)
        if not valid(state.door) then
            if state.attached then state.failed=true return end
            attach(state)
            state.attached=true
        end
        local a=state.actor
        local now=a:GetGameTimeSinceCreation()
        local dt=math.max(0,math.min(now-(state.previousTime or now-0.025),0.1))
        state.previousTime=now
        local active=state.player and state.body:IsVisible() and not state.body.bHiddenInGame
            and a:IsPlayerControlled() and a:IsLocallyControlled() and not a:IsOnGround()
        local weapon=active and selected(a)
        followRack(state,weapon,now)
        if not active or weapon=="BP_AESM_C" then
            if state.fraction~=0 then state.door:SetPosition(0,false) end
            state.fraction=0
            state.xswlRequested,state.nukeRequested=false,false
            return
        end
        local opening=(weapon=="BP_XSWL_C" and state.xswlRequested)
            or (weapon=="BP_NUKE_C" and state.nukeRequested)
            or (weapon=="BP_PL10_C" and now<state.keepOpenUntil)
        local fraction = state.fraction
        state.fraction = math.max(0, math.min(1, fraction + (opening and dt/openTime or -dt/closeTime)))
        if fraction ~= state.fraction then
            state.door:SetPosition(state.fraction * state.duration, false)
            if state.fraction == 1 then print("[AC8J35 bay sync] doors fully open\n") end
            if state.fraction == 0 then print("[AC8J35 bay sync] doors closed\n") end
        end
    end

    LoopInGameThreadWithDelay(25, function()
        for id, state in pairs(states) do
            if not live(state.actor) or not valid(state.body) then
                states[id] = nil
            elseif not state.failed then
                local success, message = pcall(update, state)
                if not success then
                    state.failed = true
                    print("[AC8J35 bay sync] update failed: " .. tostring(message) .. "\n")
                end
            end
        end
    end)
    local function watch(actor, kind)
        local id = actor:GetAddress()
        if not states[id] and valid(actor.PlaneBodyMesh) then
            states[id] = {actor = actor, body = actor.PlaneBodyMesh, player = kind == "Player",
                fraction = 0, rack=false, keepOpenUntil = -math.huge}
        end
    end
    return watch, {
        request = function(actor, active)
            local state = states[actor:GetAddress()]
            if state then state.xswlRequested = active end
        end,
        requestNuke = function(actor, active)
            local state = states[actor:GetAddress()]
            if state then state.nukeRequested = active end
        end,
        fraction = function(actor)
            local state = states[actor:GetAddress()]
            return state and state.fraction or 0
        end,
    }
end
