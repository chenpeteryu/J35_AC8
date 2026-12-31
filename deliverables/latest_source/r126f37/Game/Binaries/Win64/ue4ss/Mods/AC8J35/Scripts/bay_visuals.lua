-- Play the bay doors from the observed native rack/release signals.
return function(load, valid, live)
    live=live or valid
    local base = "/Game/Mods/AC8J35/Bay/"
    local states = {}
    local seenBombs = {}
    local none = FName("None")
    local left, right = FName("SOC_Msl_01"), FName("SOC_Msl_02")
    local specialWeapons = {
        BP_plwp_xsdb_a0_C = "XSDB",
        BP_plwp_sasm_r0_C = "SASM",
    }
    local swpSocket = FName("SOC_Swp_1001")
    local openTime, closeTime, bombClearTime = 0.14, 0.18, 0.30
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

    local function rackMoved(body)
        local l = body:GetSocketTransform(left, 2).Translation
        local r = body:GetSocketTransform(right, 2).Translation
        -- r26 recorded rest at X=23.14, Z=-62.01. Test X/Z so the same
        -- threshold applies to both sides.
        return (l.X-23.14)^2+(l.Z+62.01)^2 > 4 or (r.X-23.14)^2+(r.Z+62.01)^2 > 4
    end

    local function specialAmmo(state, now)
        local activator = state.actor.PlayerWeaponActivator
        if not valid(activator) or not valid(activator.EquippedWeapons) then
            state.ammo = {}
            state.hasSasm = false
            return
        end
        local configs = activator.EquippedWeapons.Configs
        local current = {}
        state.hasSasm = false
        for index = 1, configs:GetArrayNum() do
            local cdo = configs[index].WeaponClassDefaultObject
            local name = valid(cdo) and specialWeapons[cdo:GetClass():GetFName():ToString()]
            if name then
                if name == "SASM" then state.hasSasm = true end
                local count = activator:GetWeaponCount(index - 1)
                if type(count) == "number" and count >= 0 then
                    local key = name .. ":" .. index
                    local previous = state.ammo[key]
                    local address = activator:GetAddress()
                    current[key] = {count = count, address = address}
                    if previous and previous.address == address and count < previous.count then
                        state.specialUntil = now + bombClearTime
                        print("[AC8J35 bay sync] native " .. name .. " ammo changed " .. previous.count .. " -> " .. count .. "\n")
                    end
                end
            end
        end
        state.ammo = current
    end

    local function sasmRackActive(state)
        if not state.hasSasm then return false end
        local base = state.actor.WeaponMeshBase
        if not valid(base) then return false end
        for index = 0, base:GetNumChildrenComponents() - 1 do
            local rack = base:GetChildComponent(index)
            if valid(rack) and rack:GetFName():ToString() == "SWP4"
                and rack:IsVisible() and rack:DoesSocketExist(swpSocket) then
                if state.raisedRack ~= rack:GetAddress() then
                    local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
                    if valid(mathLib) then
                        local transform = state.body:K2_GetComponentToWorld()
                        local point = mathLib:InverseTransformLocation(transform, rack:K2_GetComponentLocation())
                        point.Z = point.Z + 10
                        rack:K2_SetWorldLocation(mathLib:TransformLocation(transform, point), false, {}, true)
                        state.raisedRack = rack:GetAddress()
                    end
                end
                -- Compare in rack space, independent of the 10 cm assembly offset.
                local position = rack:GetSocketTransform(swpSocket, 2).Translation
                return (position.X - 83.16)^2 + (position.Z + 11.64)^2 > 4
            end
        end
        return false
    end

    local function update(state)
        if not valid(state.door) then
            if state.attached then state.failed=true return end
            attach(state)
            state.attached=true
        end
        if not state.player or not state.body:IsVisible() or state.body.bHiddenInGame then return end
        local now = state.actor:GetGameTimeSinceCreation()
        pcall(specialAmmo, state, now)
        local sampled, sasm = pcall(sasmRackActive, state)
        sasm = sampled and sasm
        if sasm then state.specialUntil = math.max(state.specialUntil, now + 0.10) end
        local dt = state.previousTime and math.max(0, math.min(now - state.previousTime, 0.25)) or 0.025
        state.previousTime = now
        local rack = rackMoved(state.body)
        if rack ~= state.rack then
            state.rack = rack
            if rack then
                print("[AC8J35 bay sync] native MSL rack active\n")
            else
                print("[AC8J35 bay sync] native MSL rack returned\n")
            end
        end
        if rack then state.keepOpenUntil = now + 0.10 end
        local opening = state.xswlRequested or state.nukeRequested or rack or sasm or now < state.keepOpenUntil or now < state.specialUntil
        local fraction = state.fraction
        state.fraction = math.max(0, math.min(1, fraction + (opening and dt/openTime or -dt/closeTime)))
        if fraction ~= state.fraction then
            state.door:SetPosition(state.fraction * state.duration, false)
            if state.fraction == 1 then print("[AC8J35 bay sync] doors fully open\n") end
            if state.fraction == 0 then print("[AC8J35 bay sync] doors closed\n") end
        end
    end

    local function checkBombs()
        -- Detect a native XSDB release by class and owner. Do not treat EML,
        -- SASM or a mere weapon selection as a bomb release.
        local bombs = FindAllOf("BP_plwp_xsdb_a0_C") or {}
        local aliveBombs = {}
        for _, bomb in ipairs(bombs) do
            if valid(bomb) then
                local key = bomb:GetFullName()
                aliveBombs[key] = true
                if not seenBombs[key] then
                    local function findOwner(get)
                        local ok, owner = pcall(get)
                        return ok and valid(owner) and states[owner:GetAddress()] or nil
                    end
                    local state = findOwner(function() return bomb:GetOwner() end)
                        or findOwner(function() return bomb:GetInstigator() end)
                    if state and state.player then
                        seenBombs[key] = true
                        state.keepOpenUntil = math.max(state.keepOpenUntil, state.actor:GetGameTimeSinceCreation() + bombClearTime)
                        print("[AC8J35 bay sync] native XSDB release observed " .. key .. "\n")
                    end
                end
            end
        end
        for key in pairs(seenBombs) do
            if not aliveBombs[key] then seenBombs[key] = nil end
        end
    end

    local nextProbe=0
    LoopInGameThreadWithDelay(25, function()
        if next(states) == nil then return end
        for id,state in pairs(states) do
            if not live(state.actor) or not valid(state.body) then states[id]=nil end
        end
        if next(states)==nil then return end
        if os.clock()>=nextProbe then
        nextProbe=os.clock()+0.1
        local ok, err = pcall(checkBombs)
        if not ok then print("[AC8J35 bay sync] bomb probe unavailable: " .. tostring(err) .. "\n") end
        end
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
                fraction = 0, rack = false, keepOpenUntil = -math.huge, specialUntil = -math.huge, ammo = {}}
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
