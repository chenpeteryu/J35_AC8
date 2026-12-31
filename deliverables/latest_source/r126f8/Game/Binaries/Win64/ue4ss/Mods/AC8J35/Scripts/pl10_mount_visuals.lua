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
        local forward, aircraft = mesh:GetForwardVector(), body:GetForwardVector()
        local dot = forward.X*aircraft.X + forward.Y*aircraft.Y + forward.Z*aircraft.Z
        -- Align the visible round in aircraft space so different rack
        -- sockets and door motion cannot leave the two rounds splayed.
        if dot < 0.999999 then
            mesh:K2_SetWorldRotation(body:K2_GetComponentRotation(), false, {}, true)
        end
        if not state.raised then
            local parent = mesh:GetAttachParent()
            local km = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
            if not valid(parent) or not valid(km) then return end
            local point = mesh:K2_GetComponentLocation()
            local up = body:GetUpVector()
            local relative = km:InverseTransformLocation(parent:GetSocketTransform(mesh:GetAttachSocketName(), 0),
                {X=point.X+10*up.X,Y=point.Y+10*up.Y,Z=point.Z+10*up.Z})
            mesh:K2_SetRelativeLocation(relative, false, {}, true)
            state.raised = true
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

    local function fixFlight(projectile, state)
        local class = StaticFindObject("/Script/Engine.StaticMeshComponent")
        if not valid(class) then return end
        local components = projectile:GetComponentsByClass(class)
        for index = 1, components:GetArrayNum() do
            local component = components[index]
            local mesh = component.StaticMesh
            if valid(mesh) and mesh:GetFName():ToString() == "SM_PL10" then
                fixMaterial(component, state)
                return
            end
        end
    end

    local flightStates = {}
    return function(actor, entry)
        local base, body = actor.RootComponent, actor.PlaneBodyMesh
        if not valid(base) or not valid(body) then return end
        local states, seen = entry.pl10Mounts or {}, {}
        entry.pl10Mounts = states
        visit(base, body, states, seen)
        local now = actor:GetGameTimeSinceCreation()
        if not entry.nextPl10Flight or now >= entry.nextPl10Flight then
            entry.nextPl10Flight = now + 0.05
            local live = {}
            for _, projectile in ipairs(FindAllOf("BP_PL10_C") or {}) do
                if valid(projectile) then
                    local owner, instigator = projectile:GetOwner(), projectile:GetInstigator()
                    local actorId = actor:GetAddress()
                    if (valid(owner) and owner:GetAddress() == actorId)
                        or (valid(instigator) and instigator:GetAddress() == actorId) then
                        local id = projectile:GetAddress()
                        live[id] = true
                        flightStates[id] = flightStates[id] or {}
                        fixFlight(projectile, flightStates[id])
                    end
                end
            end
            for id in pairs(flightStates) do if not live[id] then flightStates[id] = nil end end
        end
        for address in pairs(states) do
            if not seen[address] then states[address] = nil end
        end
    end
end
