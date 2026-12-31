-- PL10 display adjustments are limited to static meshes in the player's weapon rack tree.
return function(load, valid)
    local function fixMaterial(mesh, state)
        local current = mesh:GetMaterial(0)
        if not valid(current) or current:GetAddress() ~= state.material then
            local parent = load("/Game/Vehicles/Weapons/w_msl_r0/Materials/MI_w_msl_r0", false)
            local texture = load("/Game/Mods/PL10/Textures/T_PL10_D", false)
            local material = mesh:CreateDynamicMaterialInstance(0, parent, FName("J35PL10Mounted"))
            assert(valid(material), "could not create PL10 rack material")
            material:SetTextureParameterValue(FName("Basecolor"), texture)
            state.material = material:GetAddress()
        end

    end

    local function fixPose(mesh, body, state)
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

        local actual = mesh.RelativeRotation
        local function differs(a,b) return math.abs((a-b+180)%360-180)>1 end
        if differs(actual.Yaw,state.rotation.Yaw) or differs(actual.Pitch,state.rotation.Pitch)
            or differs(actual.Roll,state.rotation.Roll) then
            mesh:K2_SetRelativeRotation(state.rotation, false, {}, true)
            mesh:K2_SetRelativeLocation(state.location, false, {}, true)
        end
    end

    local stock = {SM_w_msl_r0=true, SM_w_msl_a0=true, SM_w_msl_f0=true, SM_w_msl_j0=true}
    local function visit(node, body, states, seen)
        local ok, mesh = pcall(function() return node.StaticMesh end)
        local name = ok and valid(mesh) and mesh:GetFName():ToString()
        if name == "SM_PL10" or stock[name] then
            local address = node:GetAddress()
            seen[address] = true
            if node:IsVisible() then
                local state = states[address] or {}
                if not states[address] then
                    print("[AC8J35 PL10 visual] found " .. name .. " " .. node:GetFullName() .. "\n")
                end
                states[address] = state
                local poseOk, poseError = pcall(fixPose, node, body, state)
                local skinOk, skinError = pcall(fixMaterial, node, state)
                local errorText = not poseOk and poseError or not skinOk and skinError or nil
                if errorText and state.errorText ~= errorText then
                    print("[AC8J35 PL10 visual] " .. tostring(errorText) .. "\n")
                end
                state.errorText = errorText
            end
        end
        for index = 0, node:GetNumChildrenComponents() - 1 do
            local child = node:GetChildComponent(index)
            if valid(child) then visit(child, body, states, seen) end
        end
    end

    return function(actor, entry)
        local base, body = actor.RootComponent, actor.PlaneBodyMesh
        if not valid(base) or not valid(body) then return end
        local states, seen = entry.pl10Mounts or {}, {}
        entry.pl10Mounts = states
        visit(base, body, states, seen)
        for address in pairs(states) do
            if not seen[address] then states[address] = nil end
        end
    end
end
