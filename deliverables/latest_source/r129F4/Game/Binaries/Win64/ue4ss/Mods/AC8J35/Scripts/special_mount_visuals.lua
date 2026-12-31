-- Correct only identified special-weapon visual components, including hangar previews.
return function(valid, nukeScale, mountRail)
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

    local function delta(point, travel)
        -- Keep the native movement inside the bay. Correct placements well outside its envelope.
        if math.abs(point.X-23.14) < 210 and math.abs(point.Y) < 100 and point.Z < 0 and point.Z >= (travel and -160 or -63) then
            return nil
        end
        if math.abs(point.X-23.14)<210 and math.abs(point.Y)<100 and point.Z < -63 then return {X=0,Y=0,Z=-61.99-point.Z} end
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

    local function apply(rows, mathLib, transform, shrink, travel)
        for _, row in ipairs(rows) do
            row.point = mathLib:InverseTransformLocation(transform, row.node:K2_GetComponentLocation())
            row.delta = delta(row.point, travel)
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

    -- Move only the existing per-weapon visual groups, never the SWP4 assembly.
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
        local includeAesm = hasAesm(actor)
        local hidden, seen = entry.hiddenMounts or {}, {}
        entry.hiddenMounts = hidden
        local stations=entry.stations or {}
        entry.stations=stations
        local pending={}
        local chosen
        local function filter(node, name)
            local show
            if nuke[name] then
                show = selected=="BP_NUKE_C" and nuke[name]=="round" and not chosen
                if show then
                    local id=node:GetAddress()
                    show=hidden[id]~=true and (hidden[id]==false or not node.bHiddenInGame) and node:IsVisible()
                    if show then chosen=id end
                end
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
            if show and mountRail and (nuke[name]=="round" or aesm[name]=="round" or slot==0) then
                pending[#pending+1]={node=node,height=nuke[name] and 19 or 12}
            end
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
        if #pending==0 and not next(stations) and #groups[nuke]==0 and #groups[aesm]==0 then return end
        local mathLib = StaticFindObject("/Script/Engine.Default__KismetMathLibrary")
        if not valid(mathLib) then return end
        local transform = body:K2_GetComponentToWorld()
        -- Never write a relative offset to a retracting station.
        if selected=="BP_NUKE_C" then
            for _,row in ipairs(groups[nuke]) do
                if row.node:GetAddress()==chosen then
                    apply({row},mathLib,transform,true,true)
                    local point=mathLib:InverseTransformLocation(transform,row.node:K2_GetComponentLocation())
                    if math.abs(point.Y)>0.05 then
                        row.node:K2_SetWorldLocation(mathLib:TransformLocation(transform,
                            {X=point.X,Y=0,Z=point.Z}),false,{},true)
                    end
                end
            end
            local now=actor:GetGameTimeSinceCreation()
            if not entry.probeAt then entry.probeAt=now+0.85 entry.probeLeft=2 end
            if entry.probeLeft>0 and now>=entry.probeAt then
                entry.probeLeft=entry.probeLeft-1
                entry.probeAt=now+0.8
                for _,row in ipairs(groups[nuke]) do
                    if row.kind=="round" and row.point then
                        local v=row.node.RelativeLocation
                        print(("[J35SP] NUKE bodyZ=%.2f relativeZ=%.2f"):format(row.point.Z,v.Z).."\n")
                    end
                end
            end
        else entry.probeAt=nil end
        apply(groups[aesm], mathLib, transform, false)
        -- Finish traversal before adding any component. Never parent a rail to a projectile.
        for _,item in ipairs(pending) do
            local node=item.node
            local parent=node:GetAttachParent()
            local socket=node:GetAttachSocketName()
            local name=socket:ToString()
            if valid(parent) and (name:match("^SOC_Swp_") or name:match("^SOC_Msl_")) then
                local key=parent:GetAddress().."/"..name
                local st=stations[key]
                if not st or not valid(st.rail) then
                    if not st or not st.retry or os.clock()>=st.retry then
                        stations[key]={retry=os.clock()+3}
                        local v=mathLib:InverseTransformLocation(transform,node:K2_GetComponentLocation())
                        local pl10=selected=="BP_PL10_C" and name:match("^SOC_Msl_0[1-4]$")
                        local world=mathLib:TransformLocation(transform,{X=v.X,Y=v.Y,Z=v.Z+(pl10 and 10 or item.height)})
                        local rail=mountRail(actor,parent,socket,{X=0,Y=0,Z=0},1)
                        local ok,err=pcall(function()
                            rail:K2_SetWorldLocationAndRotation(world,body:K2_GetComponentRotation(),false,{},true)
                            if pl10 then rail:SetRelativeScale3D({X=1,Y=1,Z=0.65}) end
                        end)
                        if not ok then rail:K2_DestroyComponent(actor) error(err) end
                        st={rail=rail,visible=true}
                        stations[key]=st
                        print("[J35SP] socket "..name.." "..selected.."\n")
                    end
                end
                if st then st.owner=selected st.source=node:GetAddress() end
            end
        end
        if chosen then entry.lastNuke=chosen end
        for _,st in pairs(stations) do
            local show=st.owner==selected and (selected~="BP_NUKE_C" or st.source==entry.lastNuke)
            if valid(st.rail) and st.visible~=show then
                st.rail:SetVisibility(show,false)
                st.visible=show
            end
        end
    end
end
