-- Render rigid J-35 control surfaces using the stock body's signed deflection.
return function(directory, load, valid, live)
    local geometry = dofile(directory .. "hinge_geometry.lua")
    local active = {}
    local parent = FName("BN_Body")

    local function multiply(a, b)
        local w, x, y, z = table.unpack(a)
        local v, i, j, k = table.unpack(b)
        return {w*v-x*i-y*j-z*k, w*i+x*v+y*k-z*j, w*j-x*k+y*v+z*i, w*k+x*j-y*i+z*v}
    end

    local function inverse(q)
        return {q[1], -q[2], -q[3], -q[4]}
    end

    local function quaternion(value)
        return {value.W, value.X, value.Y, value.Z}
    end

    local function pose(row, body, inverseParent)
        local localRotation = multiply(inverseParent, quaternion(body:GetSocketTransform(row.bone, 2).Rotation))
        local delta = multiply(localRotation, row.inverseRest)
        if delta[1] < 0 then
            for index = 1, 4 do delta[index] = -delta[index] end
        end
        local x, y, z = table.unpack(row.axis)
        local projection = delta[2]*x + delta[3]*y + delta[4]*z
        local sinHalf = math.sqrt(delta[2]^2 + delta[3]^2 + delta[4]^2)
        -- Preserve deflection magnitude while using the hinge direction.
        if projection < 0 then sinHalf = -sinHalf end
        local w, i, j, k = table.unpack(multiply({delta[1], x*sinHalf, y*sinHalf, z*sinHalf}, row.meshRest))
        return {
            Rotation = {W = w, X = i, Y = j, Z = k},
            Translation = row.pivot,
            Scale3D = {X = 1, Y = 1, Z = 1},
        }
    end

    local function update(state)
        if not valid(state.body) or not state.body:IsVisible() or state.body.bHiddenInGame then return end
        local inverseParent = inverse(quaternion(state.body:GetSocketTransform(parent, 2).Rotation))
        for _, row in ipairs(state.rows) do
            local transform = pose(row, state.body, inverseParent)
            local q,last=transform.Rotation,row.last
            if not last or math.abs(q.W-last.W)+math.abs(q.X-last.X)
                +math.abs(q.Y-last.Y)+math.abs(q.Z-last.Z)>0.00001 then
                row.component:K2_SetRelativeTransform(transform, false, {}, true)
                row.last=q
            end
        end
    end

    local function restore(state)
        for _, row in ipairs(state.rows) do
            if row.hidden and valid(state.body) then
                pcall(function() state.body:UnHideBoneByName(row.bone) end)
            end
            if valid(row.component) and valid(state.actor) then
                pcall(function() row.component:K2_DestroyComponent(state.actor) end)
            end
        end
    end

    local function attach(actor)
        local body = actor.PlaneBodyMesh
        if not valid(body) or active[actor:GetAddress()] then return end
        local state = {actor = actor, body = body, rows = {}}
        local ok, message = pcall(function()
            local class = StaticFindObject("/Script/Engine.StaticMeshComponent")
            assert(valid(class), "StaticMeshComponent unavailable")
            assert(body:GetBoneIndex(parent) >= 0, "body attachment bone missing")
            local parentInverse = inverse(quaternion(body:GetSocketTransform(parent, 2).Rotation))
            for _, parameters in ipairs(geometry) do
                local asset, boneName, axis, pivot, rest, boneRest = table.unpack(parameters)
                local bone = FName(boneName)
                assert(body:GetBoneIndex(bone) >= 0, "control surface bone missing: " .. boneName)
                local mesh = load("/Game/Mods/AC8J35/Meshes/" .. asset, false)
                local row = {bone = bone, axis = axis, meshRest = rest, inverseRest = inverse(boneRest),
                    pivot = {X = pivot[1], Y = pivot[2], Z = pivot[3]}}
                local transform = pose(row, body, parentInverse)
                row.component = actor:AddComponentByClass(class, true, transform, false)
                table.insert(state.rows, row)
                assert(valid(row.component), "control surface component creation failed")
                assert(row.component:K2_AttachToComponent(body, parent, 0, 0, 0, false) ~= false,
                    "control surface attachment failed")
                row.component:SetCollisionEnabled(0)
                assert(row.component:SetStaticMesh(mesh) ~= false, "control surface mesh assignment failed")
                -- The airframe parent also serves lamp lenses. Dynamic slot
                -- overrides keep the flight surface dark without touching lenses.
                local material = row.component:CreateDynamicMaterialInstance(0, row.component:GetMaterial(0), FName("J35ControlSurface"))
                assert(valid(material), "control surface material instance unavailable")
                material:SetScalarParameterValue(FName("Ctrl_All_Emissive"), 0)
                material:SetScalarParameterValue(FName("Ctrl_LandinglightEmissive"), 0)
                material:SetScalarParameterValue(FName("Landinglight_Emissive_Intensity"), 0)
            end
            update(state)
            for _, row in ipairs(state.rows) do
                body:HideBoneByName(row.bone, 0)
                row.hidden = true
            end
        end)
        if not ok then
            restore(state)
            active[actor:GetAddress()] = {actor = actor, failed = true}
            print("[AC8J35 hinges] assembly failed: " .. tostring(message) .. "\n")
            return
        end
        active[actor:GetAddress()] = state
        print("[AC8J35 hinges] installed eight control surfaces\n")
    end

    LoopInGameThreadWithDelay(16, function()
        for address, state in pairs(active) do
            if not live(state.actor) then
                active[address] = nil
            elseif not state.failed then
                local ok, message = pcall(update, state)
                if not ok then
                    restore(state)
                    active[address] = {actor = state.actor, failed = true}
                    print("[AC8J35 hinges] update failed: " .. tostring(message) .. "\n")
                end
            end
        end
    end)
    return attach
end
