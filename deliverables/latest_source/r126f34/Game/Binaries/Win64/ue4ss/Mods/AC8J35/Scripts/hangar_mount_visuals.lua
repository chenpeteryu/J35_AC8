-- Keep display component transforms and substitute only its exhibit mesh.
return function(load, valid, rollPL10)
    local scaleLimit = 0.8
    local substitutes = {
        SM_w_sasm_r0 = "/Game/Vehicles/Weapons/w_iews_x0/Model/SM_w_iews_x0",
    }
    local function visit(node, transform, mathLib, onDolly)
        local ok, mesh = pcall(function() return node.StaticMesh end)
        if not ok or not valid(mesh) then
            ok, mesh = pcall(function() return node.SkeletalMesh end)
        end
        if ok and valid(mesh) then
            local name = mesh:GetFName():ToString()
            onDolly = onDolly or name:lower():find("dolly", 1, true) ~= nil
            local point = mathLib:InverseTransformLocation(transform, node:K2_GetComponentLocation())
            if name=="SM_PL10" and rollPL10 then pcall(rollPL10,node) end
            local normalized = name:lower()
            local weaponMesh = normalized:match("^s[mk]_wr_") or normalized:match("^s[mk]_w_")
                or normalized:match("rack") or normalized:match("pylon") or name == "SM_PL10"
            -- These donor meshes are attached directly to the airframe at its origin.
            -- They each carry forward and aft sockets, so origin-based filtering misses their geometry.
            local donorRack = normalized:match("^s[mk]_pp0021_su57_swp%d+$")
            -- Display-only rack often has its origin at the aircraft pivot.
            local lacmRack = normalized == "sm_wr_lacm_r0" or normalized == "sk_wr_lacm_r0"
            if not onDolly and (donorRack or (lacmRack and math.abs(point.Y) < 120 and point.X < -250)) then
                if node:IsVisible() then
                    node:SetVisibility(false, false)
                    print("[AC8J35 hangar donor rack] " .. name .. " " .. node:GetFullName() .. "\n")
                end
            elseif not onDolly and weaponMesh and point.X < -250 and math.abs(point.Y) < 120 then
                if node:IsVisible() then
                    print("[AC8J35 hangar tail] " .. name .. " " .. node:GetFullName() .. "\n")
                    node:SetVisibility(false, false)
                end
            elseif onDolly or math.abs(point.Y) > 120 then
                local replacement = substitutes[name]
                if replacement then
                    node:SetStaticMesh(load(replacement, false))
                    print("[AC8J35 exhibit] " .. name .. " -> " .. replacement .. "\n")
                elseif name == "SM_w_eml_x0" then
                    local scale = node.RelativeScale3D
                    if scale.X > scaleLimit then
                        local factor = scaleLimit / scale.X
                        node:SetRelativeScale3D({X=scaleLimit,Y=scale.Y*factor,Z=scale.Z*factor})
                    end
                end
            end
        end
        for index = 0, node:GetNumChildrenComponents() - 1 do
            local child = node:GetChildComponent(index)
            if valid(child) then visit(child, transform, mathLib, onDolly) end
        end
    end
    return function(actor)
        local root, body = actor.RootComponent, actor.PlaneBodyMesh
        local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        if valid(root) and valid(body) and valid(mathLib) then
            visit(root, body:K2_GetComponentToWorld(), mathLib, false)
        end
    end
end
