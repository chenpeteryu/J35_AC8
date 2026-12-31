-- Follow the suspension's position and retain the live wheel's rotation.
return function(directory, load, valid)
    local geometry = dofile(directory .. "wheel_alignment_data.lua")
    local active = {}

    local function q(rot) return {rot.W, rot.X, rot.Y, rot.Z} end
    local function inverse(a) return {a[1], -a[2], -a[3], -a[4]} end
    local function mul(a, b)
        local w, x, y, z = table.unpack(a)
        local p, i, j, k = table.unpack(b)
        return {w*p-x*i-y*j-z*k, w*i+x*p+y*k-z*j, w*j-x*k+y*p+z*i, w*k+x*j-y*i+z*p}
    end

    local function transform(gear, row)
        local parent = inverse(q(gear:GetSocketTransform(row.rotationParent, 2).Rotation))
        local wheel = q(gear:GetSocketTransform(row.bone, 2).Rotation)
        local delta = mul(mul(parent, wheel), row.inverseRest)
        if row.rotationBasis then
            delta = mul(mul(row.rotationBasis, delta), inverse(row.rotationBasis))
        end
        local w, x, y, z = table.unpack(mul(delta, row.meshRest))
        return {Translation = row.position, Rotation = {X = x, Y = y, Z = z, W = w},
            Scale3D = {X = 1, Y = 1, Z = 1}}
    end

    local function restore(state)
        for _, row in ipairs(state.rows) do
            if row.hidden and valid(state.gear) then
                pcall(function() state.gear:UnHideBoneByName(row.bone) end)
            end
            if valid(row.visual) and valid(state.actor) then
                pcall(function() row.visual:K2_DestroyComponent(state.actor) end)
            end
        end
    end

    local function install(state)
        local gear = state.gear
        local class = StaticFindObject("/Script/Engine.StaticMeshComponent")
        assert(valid(class))
        for _, entry in ipairs(geometry) do
            local asset, bone, parent, pos, rest, boneRest, rotationParent, rotationBasis = table.unpack(entry)
            local row = {bone = FName(bone), parent = FName(parent), position = {X=pos[1],Y=pos[2],Z=pos[3]},
                meshRest = rest, inverseRest = inverse(boneRest),
                rotationParent = FName(rotationParent or parent), rotationBasis = rotationBasis}
            assert(gear:GetBoneIndex(row.bone) >= 0 and gear:GetBoneIndex(row.parent) >= 0
                and gear:GetBoneIndex(row.rotationParent) >= 0, asset)
            local mesh = load("/Game/Mods/AC8J35/Meshes/" .. asset, false)
            local relative = transform(gear, row)
            row.visual = state.actor:AddComponentByClass(class, true, relative, false)
            table.insert(state.rows, row)
            assert(valid(row.visual))
            row.visual:SetVisibility(false, false)
            assert(row.visual:K2_AttachToComponent(gear, row.parent, 0, 0, 0, false) ~= false)
            row.visual:K2_SetRelativeTransform(relative, false, {}, true)
            row.visual:SetCollisionEnabled(0)
            assert(row.visual:SetStaticMesh(mesh) ~= false)
            for slot = 0, row.visual:GetNumMaterials() - 1 do
                local material = row.visual:CreateDynamicMaterialInstance(slot, row.visual:GetMaterial(slot),
                    FName("J35WheelNonEmissive"))
                assert(valid(material), "wheel material instance unavailable")
                material:SetScalarParameterValue(FName("Ctrl_All_Emissive"), 0)
                material:SetScalarParameterValue(FName("Ctrl_LandinglightEmissive"), 0)
                material:SetScalarParameterValue(FName("Landinglight_Emissive_Intensity"), 0)
            end
        end
        for _, row in ipairs(state.rows) do
            gear:HideBoneByName(row.bone, 0)
            row.hidden = true
        end
        print("[AC8J35 wheels] visual wheels attached to native suspension\n")
    end

    local function update(state)
        local gear = state.gear
        local ok, grounded = pcall(function() return state.actor:IsOnGround() end)
        local rateOk, rate = pcall(function() return state.actor:GetGearDownRate() end)
        local off = state.actor.LandingGearOffMesh
        local offVisible = valid(off) and off:IsVisible() and not off.bHiddenInGame
        -- The hangar departure pawn shows the gear pose before setting its down-rate.
        local hangarDeparture = state.hangarDeparture and not offVisible
        local deployed = (ok and grounded == true) or (rateOk and type(rate) == "number" and rate >= 0.999)
        local fullyDown = rateOk and type(rate) == "number" and rate >= 0.999
        local visible = (deployed or hangarDeparture) and (not offVisible or fullyDown)
            and valid(gear) and gear:IsVisible() and not gear.bHiddenInGame
        if not visible and #state.rows ~= 0 then
            restore(state)
            state.rows = {}
            return
        end
        if visible and #state.rows == 0 then install(state) end
        for _, row in ipairs(state.rows) do
            if visible then
                row.visual:K2_SetRelativeTransform(transform(gear, row), false, {}, true)
            end
            if row.visible ~= visible then
                row.visual:SetVisibility(visible, false)
                row.visible = visible
            end
        end
    end

    local function watch(actor)
        if not valid(actor) then return end
        local id = actor:GetAddress()
        if not active[id] and valid(actor.LandingGearOnMesh) then
            active[id] = {actor = actor, gear = actor.LandingGearOnMesh, rows = {},
                hangarDeparture = actor:GetFullName():find("/Game/Maps/Hangar/", 1, true) ~= nil}
        end
    end

    -- The global visual poll runs once per second. Scan on the wheel loop
    -- during actor replacement so the original wheels do not flash into view.
    local scan = 0
    LoopInGameThreadWithDelay(16, function()
        if scan == 0 then
            for _, actor in ipairs(FindAllOf("BP_PlayerPlane_J350001_j35_C") or {}) do
                watch(actor)
            end
        end
        scan = (scan + 1) % 4
        for address, state in pairs(active) do
            if not valid(state.actor) then
                active[address] = nil
            elseif not state.failed then
                local ok, message = pcall(update, state)
                if not ok then
                    restore(state)
                    state.failed = true
                    print("[AC8J35 wheels] revert to native mesh: " .. tostring(message) .. "\n")
                end
            end
        end
    end)
    return watch
end
