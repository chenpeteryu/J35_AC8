-- Sample the baked clip on the original component. Never switch visibility or move the aircraft.
return function(load, valid)
    local states = {}
    local function sample(state)
        local actor = state.actor
        local gear = actor.LandingGearOnMesh
        if not valid(gear) or not gear:IsVisible() or gear.bHiddenInGame then return end
        local rate = actor:GetGearDownRate()
        if type(rate) ~= "number" or rate ~= rate then return end
        rate = math.max(0,math.min(1,rate))
        if rate < 0.001 and actor:IsOnGround() then rate = 1 end
        local key = gear:GetAddress()
        if state.key ~= key then
            local clip = load("/Game/Mods/AC8J35/GearNative/A_J35_Gear_NativeDeploy", false)
            if not valid(clip) then return end
            state.duration = clip:GetPlayLength()
            gear:SetAnimationMode(1,true)
            gear:SetAnimation(clip)
            gear:Stop()
            state.key, state.rate = key, nil
        elseif gear:GetAnimationMode() ~= 1 then
            -- Avoid fighting an engine reset every frame.
            return
        end
        if state.rate ~= rate then
            gear:SetPosition(rate * state.duration, false)
            state.rate = rate
        end
    end
    LoopInGameThreadWithDelay(25,function()
        for id,state in pairs(states) do
            if not valid(state.actor) then states[id]=nil
            elseif not state.failed then
                local ok,err=pcall(sample,state)
                if not ok then
                    state.failed=true
                    print("[AC8J35 gear] " .. tostring(err) .. "\n")
                end
            end
        end
    end)
    return function(actor)
        local id=actor:GetAddress()
        if not states[id] then states[id]={actor=actor} end
    end
end
