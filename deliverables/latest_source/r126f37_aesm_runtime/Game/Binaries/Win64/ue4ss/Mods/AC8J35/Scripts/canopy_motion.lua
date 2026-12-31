-- Use the baked J35 exterior lid for both display and player instances.
return function(load, valid, watchGear, live, canopyPackage)
    live=live or valid
    local states = {}
    local bone = FName("BN_Canopy_01")
    local none = FName("None")
    local path = "/Game/Mods/AC8J35/CanopyMotion/"
    local identity = {Translation={X=0,Y=0,Z=0},
        Rotation={X=0,Y=0,Z=0,W=1}, Scale3D={X=1,Y=1,Z=1}}

    local function restore(state)
        if valid(state.clip) then state.clip:SetVisibility(false, false) end
        if state.hidden and valid(state.body) then state.body:UnHideBoneByName(bone) end
        state.playing=false
        state.lastOpen = nil
        state.hidden = false
    end

    local function glass(state)
        if not canopyPackage then return end
        local body=state.body
        local index=body:GetMaterialIndex(FName("dynamic_glass_chrome"))
        if index<0 then return end
        local material=load(canopyPackage,false)
        local current=body:GetMaterial(index)
        if not valid(current) or current:GetAddress()~=material:GetAddress() then
            body:SetMaterial(index,material)
        end
        if valid(state.clip) and state.lidGlass~=material:GetAddress() then
            state.clip:SetMaterial(2,material)
            state.lidGlass=material:GetAddress()
        end
    end
    local function sync(state)
        local ok,err=pcall(glass,state)
        if not ok and not state.warned then
            state.warned=true
            print("[AC8J35 glass] "..tostring(err).."\n")
        end
    end

    local function prepare(state)
        local mesh = load(path .. "SK_J35_CanopyLid", false)
        local anim = load(path .. "A_J35_CanopyLid_Close", false)
        local class = StaticFindObject("/Script/Engine.SkeletalMeshComponent")
        assert(valid(class), "no skeletal component class")
        local clip = state.actor:AddComponentByClass(class, true, identity, false)
        assert(valid(clip), "no canopy component")
        state.clip = clip
        clip:SetVisibility(false, false)
        assert(clip:K2_AttachToComponent(state.body, none, 0, 0, 0, false) ~= false)
        clip:K2_SetRelativeTransform(identity, false, {}, true)
        clip:SetCollisionEnabled(0)
        clip:SetSkeletalMeshAsset(mesh)
        local idx = state.body:GetMaterialIndex(FName("dynamic_glass_chrome"))
        if idx >= 0 then
            local glass = state.body:GetMaterial(idx)
            if valid(glass) then clip:SetMaterial(2,glass) end
        end
        clip:SetAnimationMode(1, true)
        clip:SetAnimation(anim)
        clip:Stop()
        state.duration = anim:GetPlayLength()
        assert(state.duration > 3 and state.duration < 4, "unexpected canopy clip duration")
    end

    local function update(state)
        local body = state.body
        if not valid(body) or not body:IsVisible() or body.bHiddenInGame then
            if state.shown then restore(state) end
            state.shown=false
            return
        end
        if not state.shown then sync(state) state.shown=true end
        if not body:DoesSocketExist(bone) then return end
        -- Parent-space slide is an input only. The J35 clip contains the hinge and timing.
        local x = body:GetSocketTransform(bone, 3).Translation.X
        local open = math.max(0, math.min(1, (559.21466-x)/66.11768))
        -- Use the slide only for direction. Its moving interval is shorter than the lid clip.
        if not state.hidden then
            if open < 0.002 then state.lastOpen=0 return end
            if not valid(state.clip) then prepare(state) end
            state.clip:Stop()
            state.clip:SetPosition((1-(state.lastOpen or open))*state.duration,false)
            body:HideBoneByName(bone,0)
            state.hidden=true
            state.clip:SetVisibility(true,false)
            print("[AC8J35 canopy] continuous lid active x="..tostring(x).."\n")
        end
        -- Hold the native terminal pose, without changing renderers at the seam.
        if state.lastOpen and math.abs(open-state.lastOpen)>0.001 then
            local direction=open<state.lastOpen and 1 or -1
            if direction~=state.playing then
                state.clip:SetPlayRate(direction)
                state.clip:Play(false)
                state.playing=direction
            end
        end
        state.lastOpen = open
    end

    local function watch(actor)
        local id = actor:GetAddress()
        if not valid(actor.PlaneBodyMesh) then return end
        if not states[id] or not live(states[id].actor) or not valid(states[id].body) then
            states[id] = {actor=actor, body=actor.PlaneBodyMesh}
        end
        sync(states[id])
    end

    local nextDiscovery=0
    LoopInGameThreadWithDelay(25, function()
        if os.clock()>=nextDiscovery then
        nextDiscovery=os.clock()+0.2
        for _, actor in ipairs(FindAllOf("BP_PlayerPlane_J350001_j35_C") or {}) do
            if live(actor) then watch(actor) if watchGear then watchGear(actor) end end
        end
        end
        for id, state in pairs(states) do
            if not live(state.actor) then
                states[id] = nil
            elseif not state.failed then
                local ok, problem = pcall(update, state)
                if not ok then
                    pcall(restore, state)
                    state.failed = true
                    print("[AC8J35 canopy] native fallback: " .. tostring(problem) .. "\n")
                end
            end
        end
    end)
    return watch
end
