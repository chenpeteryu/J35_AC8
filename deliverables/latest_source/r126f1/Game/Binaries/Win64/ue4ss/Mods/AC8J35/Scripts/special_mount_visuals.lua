-- Correct only identified special-weapon visual components, including hangar previews.
return function(valid, nukeScale)
    local nuke = {
        SM_w_lacm_a0_Closed="round", SM_w_lacm_r0_Closed="round",
        SM_WR_lacm_r0="rack", SM_WR_lacm_a1="rack",
    }
    local aesm = {SM_w_sasm_r0="round", SM_WR_sasm_a0="rack", SM_WR_sasm_r0="rack"}
    local function hasAesm(actor)
        local activator = actor.PlayerWeaponActivator
        if not valid(activator) or not valid(activator.EquippedWeapons) then return false end
        local configs = activator.EquippedWeapons.Configs
        for index = 1, configs:GetArrayNum() do
            local cdo = configs[index].WeaponClassDefaultObject
            if valid(cdo) and cdo:GetClass():GetFName():ToString() == "BP_AESM_C" then return true end
        end
        return false
    end

    local function meshName(node)
        local ok, mesh = pcall(function() return node.StaticMesh end)
        if ok and valid(mesh) then return mesh:GetFName():ToString() end
    end

    local function collect(node, groups, includeAesm)
        local name = meshName(node)
        local group = nuke[name] and nuke or (includeAesm and aesm[name] and aesm)
        -- A rack can carry its own payload, but must not move an unrelated mesh.
        local descendants
        for index = 0, node:GetNumChildrenComponents() - 1 do
            local child = node:GetChildComponent(index)
            if valid(child) then
                local family = collect(child, groups, includeAesm)
                if family ~= nil then
                    if descendants == nil then descendants = family
                    elseif descendants ~= family then descendants = false end
                end
            end
        end
        if group then
            local rows = groups[group]
            rows[#rows + 1] = {node=node, kind=group[name],
                movable=descendants == nil or descendants == group}
        end
        if descendants == false or (name and not group) then return false end
        if group and descendants and group ~= descendants then return false end
        return group or descendants
    end

    local function delta(point)
        -- Keep the native movement inside the bay. Correct placements well outside its envelope.
        if math.abs(point.X-23.14) < 210 and math.abs(point.Y) < 100 and point.Z < 0 and point.Z > -145 then
            return nil
        end
        return {X=23.14-point.X, Y=(point.Y < 0 and -26 or 26.08)-point.Y, Z=-61.99-point.Z}
    end

    local function nearest(row, rows)
        local best, distance
        for _, candidate in ipairs(rows) do
            if candidate.kind == "round" then
                local p, q = row.point, candidate.point
                local d = (p.X-q.X)^2+(p.Y-q.Y)^2+(p.Z-q.Z)^2
                if not distance or d < distance then best, distance = candidate, d end
            end
        end
        -- Do not inherit offsets from a round at a different station.
        return distance and distance < 120^2 and best or nil
    end

    local function apply(rows, mathLib, transform, shrink)
        for _, row in ipairs(rows) do
            row.point = mathLib:InverseTransformLocation(transform, row.node:K2_GetComponentLocation())
            row.delta = delta(row.point)
        end
        local moving = {}
        for _, row in ipairs(rows) do
            local round = row.kind == "rack" and nearest(row, rows)
            local offset = row.delta
            if round then offset = round.delta end
            if row.movable and offset then moving[row.node:GetAddress()] = offset end
        end
        for _, row in ipairs(rows) do
            local node = row.node
            if shrink and row.kind == "round" then
                local size = node.RelativeScale3D
                local x, y, z = math.min(size.X, nukeScale), math.min(size.Y, nukeScale), math.min(size.Z, nukeScale)
                if x ~= size.X or y ~= size.Y or z ~= size.Z then node:SetRelativeScale3D({X=x,Y=y,Z=z}) end
            end
            local offset = moving[node:GetAddress()]
            local parent = node:GetAttachParent()
            while offset and valid(parent) do
                if moving[parent:GetAddress()] then offset = nil end
                parent = parent:GetAttachParent()
            end
            if offset then
                local p = row.point
                node:K2_SetWorldLocation(mathLib:TransformLocation(transform,
                    {X=p.X+offset.X, Y=p.Y+offset.Y, Z=p.Z+offset.Z}), false, {}, true)
            end
        end
    end

    return function(actor, display)
        local body = actor.PlaneBodyMesh
        local root = display and actor.RootComponent or actor.WeaponMeshBase
        if not valid(body) or not valid(root) then return end
        local groups = {[nuke]={}, [aesm]={}}
        collect(root, groups, display or hasAesm(actor))
        if #groups[nuke] == 0 and #groups[aesm] == 0 then return end
        local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        if not valid(mathLib) then return end
        local transform = body:K2_GetComponentToWorld()
        apply(groups[nuke], mathLib, transform, true)
        apply(groups[aesm], mathLib, transform, false)
    end
end
