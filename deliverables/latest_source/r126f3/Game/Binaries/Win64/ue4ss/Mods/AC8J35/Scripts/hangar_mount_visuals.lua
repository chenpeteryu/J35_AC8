-- Limit the hangar override to display meshes. Native exhibit transforms own the cart.
return function(load, valid)
    local exhibitScale = 0.8
    local racks = {
        SM_WR_lacm_r0=true, SM_WR_lacm_a1=true, SM_WR_sasm_a0=true, SM_WR_sasm_r0=true,
        SM_WR_eml_x0=true, SM_WR_msl_r0=true,
    }
    local function visit(node, transform, mathLib)
        local ok, mesh = pcall(function() return node.StaticMesh end)
        if ok and valid(mesh) then
            local name = mesh:GetFName():ToString()
            local point = mathLib:InverseTransformLocation(transform, node:K2_GetComponentLocation())
            if racks[name] and point.X < -400 and math.abs(point.Y) < 120 then
                node:SetVisibility(false, false)
            elseif name == "SM_w_eml_x0" and math.abs(point.Y) > 120 then
                local scale = node.RelativeScale3D
                if scale.X > exhibitScale then
                    local factor = exhibitScale / scale.X
                    node:SetRelativeScale3D({X=exhibitScale, Y=scale.Y*factor, Z=scale.Z*factor})
                end
            end
        end
        for index = 0, node:GetNumChildrenComponents() - 1 do
            local child = node:GetChildComponent(index)
            if valid(child) then visit(child, transform, mathLib) end
        end
    end
    return function(actor)
        local root, body = actor.RootComponent, actor.PlaneBodyMesh
        local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        if valid(root) and valid(body) and valid(mathLib) then
            visit(root, body:K2_GetComponentToWorld(), mathLib)
        end
    end
end
