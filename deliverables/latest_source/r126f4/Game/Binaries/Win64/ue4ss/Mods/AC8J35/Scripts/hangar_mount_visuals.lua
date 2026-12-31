-- Keep display component transforms and substitute only its exhibit mesh.
return function(load, valid)
    local scaleLimit = 0.8
    local substitutes = {
        SM_w_lacm_a0_Closed = "/Game/Vehicles/Weapons/w_lacm_r0/Model/SM_w_lacm_r0_Closed",
        SM_w_sasm_r0 = "/Game/Vehicles/Weapons/w_iews_x0/Model/SM_w_iews_x0",
    }
    local function visit(node, transform, mathLib, onDolly)
        local ok, mesh = pcall(function() return node.StaticMesh end)
        if ok and valid(mesh) then
            local name = mesh:GetFName():ToString()
            onDolly = onDolly or name == "SM_HAN_WeaponDolly001_I24"
            local point = mathLib:InverseTransformLocation(transform, node:K2_GetComponentLocation())
            local weaponMesh = name:match("^SM_[Ww][Rr]_") or name:match("^SM_w_") or name == "SM_PL10"
            if not onDolly and weaponMesh and point.X < -250 and math.abs(point.Y) < 120 then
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
