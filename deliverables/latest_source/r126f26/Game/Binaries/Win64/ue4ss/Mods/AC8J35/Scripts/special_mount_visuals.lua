-- Correct only identified special-weapon visual components, including hangar previews.
return function(valid, nukeScale)
    local nuke = {
        SM_w_lacm_a0_Closed="round", SM_w_lacm_r0_Closed="round",
        SM_WR_lacm_r0="rack", SM_WR_lacm_a1="rack",
        SK_WR_lacm_r0="rack", SK_WR_lacm_a1="rack",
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
        if not ok or not valid(mesh) then ok, mesh = pcall(function() return node.SkeletalMesh end) end
        if ok and valid(mesh) then return mesh:GetFName():ToString() end
    end

    local function collect(node, groups, includeAesm, filter)
        local name = meshName(node)
        filter(node, name)
        local group = nuke[name] and nuke or (includeAesm and aesm[name] and aesm)
        -- A rack can carry its own payload, but must not move an unrelated mesh.
        local descendants
        for index = 0, node:GetNumChildrenComponents() - 1 do
            local child = node:GetChildComponent(index)
            if valid(child) then
                local family = collect(child, groups, includeAesm, filter)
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
            if round and round.delta then offset = round.delta end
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

    local function positionAesmRack(actor, entry, selected, body)
        local previous = entry.aesmRack
        if selected ~= "BP_AESM_C" then
            if previous and valid(previous.node) then
                previous.node:K2_SetRelativeLocation(previous.location, false, {}, true)
            end
            entry.aesmRack = nil
            return
        end

        local rack = actor.SWP4
        local base = actor.WeaponMeshBase
        if not valid(rack) or not valid(base) or not rack:IsVisible() or rack.bHiddenInGame then return end
        if meshName(rack) ~= "SK_PP0021_su57_SWP4" then return end
        local parent = rack:GetAttachParent()
        if not valid(parent) or parent:GetAddress() ~= base:GetAddress() then return end

        local left, right = FName("SOC_Swp_2001"), FName("SOC_Swp_2002")
        if not rack:DoesSocketExist(left) or not rack:DoesSocketExist(right) then return end
        local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        if not valid(mathLib) then return end
        local basis = body:K2_GetComponentToWorld()
        local l = mathLib:InverseTransformLocation(basis, rack:GetSocketTransform(left, 0).Translation)
        local r = mathLib:InverseTransformLocation(basis, rack:GetSocketTransform(right, 0).Translation)
        if l.X >= -250 or r.X >= -250 or math.abs(l.Y) >= 120 or math.abs(r.Y) >= 120 then return end

        local origin = mathLib:InverseTransformLocation(basis, rack:K2_GetComponentLocation())
        if not previous or previous.node:GetAddress() ~= rack:GetAddress() then
            local location = rack.RelativeLocation
            entry.aesmRack = {node=rack, location={X=location.X, Y=location.Y, Z=location.Z}}
            print("[AC8J35 AESM rack] moving SWP4 aft socket pair into bay\n")
        end
        rack:K2_SetWorldLocation(mathLib:TransformLocation(basis, {
            X=origin.X + 23.14 - (l.X+r.X)*0.5,
            Y=origin.Y - (l.Y+r.Y)*0.5,
            Z=origin.Z - 61.99 - (l.Z+r.Z)*0.5,
        }), false, {}, true)
    end

    return function(actor, entry, xswlSelected)
        local body, root = actor.PlaneBodyMesh, actor.RootComponent
        if not valid(body) or not valid(root) then return end
        local av = actor.PlayerWeaponActivator
        if not valid(av) or not valid(av.EquippedWeapons) then return end
        local configs = av.EquippedWeapons.Configs
        local slot = tonumber(av.XSWLSelectedWeaponSlotV1)
        if not slot or slot < 0 or slot > 2 or slot + 2 > configs:GetArrayNum() then return end
        local cdo = configs[slot+2].WeaponClassDefaultObject
        if not valid(cdo) then return end
        local selected = xswlSelected and "BP_XSWL_C" or cdo:GetClass():GetFName():ToString()
        if entry.visualSelectedClass ~= selected then
            print("[AC8J35 visual selection] slot=" .. slot .. " " .. selected .. "\n")
            entry.visualSelectedClass = selected
        end
        positionAesmRack(actor, entry, selected, body)
        local includeAesm = hasAesm(actor)
        local hidden, seen = entry.hiddenMounts or {}, {}
        entry.hiddenMounts = hidden
        local function filter(node, name)
            local show
            if name == "SK_PP0021_su57_SWP5" or name == "SM_PP0021_su57_SWP5" then
                if hidden[node:GetAddress()] == nil then
                    pcall(function() node:SetCastShadow(false) end)
                    pcall(function() node.bCastHiddenShadow = false end)
                end
                show = false
            elseif nuke[name] then show = selected == "BP_NUKE_C"
            elseif includeAesm and aesm[name] then show = selected == "BP_AESM_C"
            elseif name == "SM_PL10" or (name and name:match("^SM_w_msl_[afjr]0$")) then show = slot == 0
            elseif name and name:match("^S[MK]_[Ww][Rr]_") then
                local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
                if not valid(mathLib) then return end
                local point = mathLib:InverseTransformLocation(body:K2_GetComponentToWorld(), node:K2_GetComponentLocation())
                if point.X >= -250 or math.abs(point.Y) >= 120 then return end
                show = false
            elseif name == "SM_w_eml_x0" then
                local parent = node:GetAttachParent()
                if valid(parent) and parent:GetAddress() == body:GetAddress() then return end
                show = false
            else return end
            local id = node:GetAddress()
            seen[id] = true
            if not show then
                if hidden[id] == nil then hidden[id] = node.bHiddenInGame == true end
                if not node.bHiddenInGame then node:SetHiddenInGame(true, false) end
            elseif hidden[id] ~= nil then
                node:SetHiddenInGame(hidden[id], false)
                hidden[id] = nil
            end
        end
        local groups = {[nuke]={}, [aesm]={}}
        collect(root, groups, includeAesm, filter)
        for id in pairs(hidden) do if not seen[id] then hidden[id] = nil end end
        if #groups[nuke] == 0 and #groups[aesm] == 0 then return end
        local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        if not valid(mathLib) then return end
        local transform = body:K2_GetComponentToWorld()
        apply(groups[nuke], mathLib, transform, true)
        apply(groups[aesm], mathLib, transform, false)
    end
end
