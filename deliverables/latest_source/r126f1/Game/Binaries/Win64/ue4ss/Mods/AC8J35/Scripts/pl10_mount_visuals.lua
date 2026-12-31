-- PL10 display adjustments are limited to static meshes in the player's weapon rack tree.
return function(load, valid)
    local function fixMesh(mesh, body, state)
        local current = mesh:GetMaterial(0)
        if not valid(current) or current:GetAddress() ~= state.material then
            local parent = load("/Game/Vehicles/Weapons/w_msl_r0/Materials/MI_w_msl_r0", false)
            local texture = load("/Game/Mods/PL10/Textures/T_PL10_D", false)
            local material = mesh:CreateDynamicMaterialInstance(0, parent, FName("J35PL10Mounted"))
            assert(valid(material), "could not create PL10 rack material")
            material:SetTextureParameterValue(FName("Basecolor"), texture)
            state.material = material:GetAddress()
        end

        if not state.location then
            local parent = mesh:GetAttachParent()
            if not valid(parent) then return end
            local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
            assert(valid(mathLib), "Kismet math library unavailable")
            local bodyTransform = body:K2_GetComponentToWorld()
            local attachTransform = parent:GetSocketTransform(mesh:GetAttachSocketName(), 0)
            local point = mathLib:InverseTransformLocation(bodyTransform, mesh:K2_GetComponentLocation())
            point = {X=point.X, Y=point.Y, Z=point.Z + 10}
            state.location = mathLib:InverseTransformLocation(attachTransform,
                mathLib:TransformLocation(bodyTransform, point))
            local facing = mathLib:InverseTransformRotation(bodyTransform, mesh:K2_GetComponentRotation())
            state.rotation = mathLib:InverseTransformRotation(attachTransform,
                mathLib:TransformRotation(bodyTransform, {Pitch=facing.Pitch, Yaw=facing.Yaw + 180, Roll=facing.Roll}))
        end

        if not state.positioned then
            mesh:K2_SetRelativeRotation(state.rotation, false, {}, true)
            mesh:K2_SetRelativeLocation(state.location, false, {}, true)
            state.positioned = true
        end
    end

    local function visit(node, body, states, seen)
        local ok, mesh = pcall(function() return node.StaticMesh end)
        if ok and valid(mesh) and mesh:GetFName():ToString() == "SM_PL10" then
            local address = node:GetAddress()
            seen[address] = true
            if node:IsVisible() then
                local state = states[address] or {}
                states[address] = state
                fixMesh(node, body, state)
            end
        end
        for index = 0, node:GetNumChildrenComponents() - 1 do
            local child = node:GetChildComponent(index)
            if valid(child) then visit(child, body, states, seen) end
        end
    end

    return function(actor, entry)
        local base, body = actor.WeaponMeshBase, actor.PlaneBodyMesh
        if not valid(base) or not valid(body) then return end
        local states, seen = entry.pl10Mounts or {}, {}
        entry.pl10Mounts = states
        visit(base, body, states, seen)
        for address in pairs(states) do
            if not seen[address] then states[address] = nil end
        end
    end
end
