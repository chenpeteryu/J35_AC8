-- The private targeting class is passed only to the native target selector.
-- XSWL's equipped EML class, loadout, projectile and launcher stay independent.
return function(load, valid, log)
    local targetingPath = "/Game/Mods/AC8XSWL/V28/Weapons/BP_PW_RGL_Targeting"
    -- Degrees from the aircraft nose. The selector stores the full cone.
    local lockHalfAngle = 32.5
    local lockRangeCm = 1000000
    assert(lockHalfAngle>=0.1 and lockHalfAngle<=60,"invalid XSWL lock half-angle")
    local countersInstalled = false
    local api = {}

    local function installCounters()
        if countersInstalled then return end
        countersInstalled = true
        for _, property in ipairs({
            {"AC8XSWLSelectorMode", PropertyTypes.ByteProperty, 0x9c4},
            {"AC8XSWLActiveSeekers", PropertyTypes.IntProperty, 0x9c8},
            {"AC8XSWLSelectorFullAngle", PropertyTypes.FloatProperty, 0x830},
            {"AC8XSWLSelectorRange", PropertyTypes.FloatProperty, 0x838},
            {"AC8XSWLSelectorHeight", PropertyTypes.FloatProperty, 0x83c},
        }) do
            -- Current executable layout, verified against the native selector.
            pcall(RegisterCustomProperty, {
                Name = property[1], Type = property[2],
                BelongsToClass = "/Script/Live.LiveTargetSelectionComponent",
                OffsetInternal = property[3],
            })
        end
    end

    local function policy(equipped)
        local angle, range = lockHalfAngle, lockRangeCm
        local class = load(targetingPath, true)
        local defaults = class:GetCDO()
        assert(valid(defaults), "private targeting class defaults unavailable")
        log(("geometry before equipped %.3f deg %.1f cm, policy %.3f deg %.1f cm")
            :format(equipped.LockonAngle, equipped.LockonRange, defaults.LockonAngle, defaults.LockonRange))
        for _, cdo in ipairs({equipped, defaults}) do
            cdo.LockonAngle = angle
            cdo.LockonRange = range
            assert(math.abs(cdo.LockonAngle - angle) < 0.001 and math.abs(cdo.LockonRange - range) < 0.1,
                "acquisition geometry failed to read back")
        end
        log(("geometry applied to equipped and policy: %.3f deg %.1f cm"):format(angle, range))
        defaults.MaxLoadedCount = 1
        defaults.bShouldTreatAsOneWeapon = true
        assert(defaults.MaxLoadedCount == 1 and defaults.bShouldTreatAsOneWeapon == true,
            "single-target policy did not read back")
        return defaults
    end

    local function counters(selection)
        local ok, mode, active = pcall(function()
            return selection.AC8XSWLSelectorMode, selection.AC8XSWLActiveSeekers
        end)
        if not ok then return "mode=unavailable active=unavailable" end
        local slots = selection.LockonSeekers
        local capacity = slots and slots:GetArrayNum() or "unavailable"
        local angleOk, angle = pcall(function() return selection.AC8XSWLSelectorFullAngle end)
        return ("mode=%s active=%s capacity=%s full_angle=%s"):format(
            tostring(mode), tostring(active), tostring(capacity), tostring(angleOk and angle or "unavailable"))
    end

    local function readRangeFields(object)
        local fields={}
        for _,name in ipairs({"LockonRange","LockOnRange","LockonDistance","MaxLockonDistance","LockonAngle"}) do
            local ok,value=pcall(function() return object[name] end)
            fields[#fields+1]=name .. "=" .. (ok and type(value)=="number" and tostring(value) or "unavailable")
        end
        return table.concat(fields," ")
    end

    local function measureTarget(selection, selected, owner)
        local ok,meters,offAxis=pcall(function()
            owner=owner or selection:GetOwner()
            local a,b=owner:K2_GetActorLocation(),selected:K2_GetActorLocation()
            local f=owner:GetActorForwardVector()
            local x,y,z=b.X-a.X,b.Y-a.Y,b.Z-a.Z
            local length=math.sqrt(x*x+y*y+z*z)
            if length<1 then return 0,0 end
            local cos=math.max(-1,math.min(1,(x*f.X+y*f.Y+z*f.Z)/length))
            return length/100,math.deg(math.acos(cos))
        end)
        if ok then return meters,offAxis end
    end

    local function collectTargets(selection)
        local names, matching = {}, nil
        local ok, selected = pcall(function() return selection:GetSelectedTarget() end)
        local selectedId = ok and valid(selected) and selected:GetAddress() or nil
        for _, ref in ipairs(selection:GetAllLockedOnTargets() or {}) do
            local ok, target = pcall(function() return ref:get() end)
            if ok and valid(target) and not target:IsActorBeingDestroyed() then
                if target:GetAddress()==selectedId then matching=target end
                names[#names + 1] = target:GetFullName()
            end
        end
        return names, matching, selectedId and selected:GetFullName() or "none", selectedId and selected or nil
    end

    function api.clear(state)
        local cdo = state.aimCDO
        if valid(cdo) then
            cdo.bFCSUseBaseLockOn = false
            cdo.TargetToHome = nil
        end
        state.aimCDO, state.aimTarget = nil, nil
    end

    local function publishTarget(state, cdo, target)
        if not valid(target) then
            api.clear(state)
            return
        end
        if state.aimCDO and state.aimCDO ~= cdo then api.clear(state) end
        state.aimCDO = cdo
        local key = target:GetFullName()
        local assigned = cdo.TargetToHome
        if not valid(assigned) or assigned:GetAddress() ~= target:GetAddress() then
            cdo.TargetToHome = target
        end
        if not cdo.bFCSUseBaseLockOn then cdo.bFCSUseBaseLockOn = true end
        local actual = cdo.TargetToHome
        assert(cdo.bFCSUseBaseLockOn and valid(actual) and actual:GetAddress() == target:GetAddress(),
            "native launch target did not read back")
        if state.aimTarget ~= key then
            state.aimTarget = key
            log("native launch target assigned " .. key)
        end
    end

    function api.update(activator, state, now, actor)
        installCounters()
        local equipped = activator.EquippedWeapons
        local selection = activator.CachedTargetSelection
        local slot = activator.XSWLSelectedWeaponSlotV1
        if not valid(equipped) or not valid(selection) or type(slot) ~= "number" or slot < 0 or slot > 2 then api.clear(state); return end
        local configs = equipped.Configs
        local index = slot + 2
        if index > configs:GetArrayNum() then api.clear(state); return end
        local config = configs[index]
        local cdo = config.WeaponClassDefaultObject
        if not valid(cdo) then api.clear(state); return end

        local address = selection:GetAddress()
        if state.selector ~= address then
            api.clear(state)
            state.selector = address
            state.attempted, state.applied, state.summary = nil, nil, nil
        end
        local parameters = config.WeaponParameters
        if cdo:GetClass():GetFName():ToString() ~= "BP_XSWL_C" then
            api.clear(state)
            if state.applied and valid(parameters) then
                state.applied = nil
                selection:OnToggleWeapon(cdo, parameters, true)
                log("stock selector restored " .. counters(selection))
            end
            state.attempted, state.summary = nil, nil
            return
        end

        if not state.attempted and valid(parameters) then
            local defaults = policy(cdo)
            state.attempted = true
            log("range probe pre XSWL=" .. readRangeFields(parameters)
                .. " selector=" .. readRangeFields(selection))
            selection:OnToggleWeapon(defaults, parameters, true)
            state.applied = true
            local beforeRange = selection.AC8XSWLSelectorRange
            local height = selection.AC8XSWLSelectorHeight
            assert(type(beforeRange)=="number" and beforeRange>=0 and beforeRange<1e9
                and type(height)=="number" and math.abs(height)<1e9,
                "XSWL selector range or height unavailable")
            -- Reset propagates the distance to every existing native seeker.
            selection:Reset(lockRangeCm, true, height, false)
            assert(math.abs(selection.AC8XSWLSelectorRange-lockRangeCm)<0.5,
                "XSWL selector distance did not read back")
            log(("native selector range %.1f -> %.1f cm")
                :format(beforeRange,selection.AC8XSWLSelectorRange))
            local ok, actual = pcall(function() return selection.AC8XSWLSelectorFullAngle end)
            if ok and type(actual)=="number" and math.abs(actual-lockHalfAngle*2)>0.05 then
                selection.AC8XSWLSelectorFullAngle=lockHalfAngle*2
                assert(math.abs(selection.AC8XSWLSelectorFullAngle-lockHalfAngle*2)<0.05,
                    "XSWL selector angle did not read back")
            end
            log("range probe post selector=" .. readRangeFields(selection))
            log(("XSWL half_angle=%.2f after single-seeker policy "):format(lockHalfAngle) .. counters(selection))
        end
        if not state.applied then return end
        local targets, target, selectedName, selected = collectTargets(selection)
        local ok, message = pcall(publishTarget, state, cdo, target)
        if not ok then
            pcall(api.clear, state)
            if state.aimError ~= message then log("native launch target rejected: " .. tostring(message)) end
            state.aimError = message
        else
            state.aimError = nil
        end
        if state.nextSample and now < state.nextSample then return end
        state.nextSample = now + 0.1
        local summary = counters(selection) .. " selected=" .. selectedName .. " locked=" .. #targets .. " " .. table.concat(targets, ", ")
        local meters,angle=measureTarget(selection,selected,actor)
        local bucket=meters and math.floor(meters/250)
        if summary~=state.summary or bucket~=state.rangeBucket then
            state.summary,state.rangeBucket=summary,bucket
            local geometry=meters and (" range_m=%.1f off_axis_deg=%.2f"):format(meters,angle)
                or " range_m=unavailable"
            log(summary .. geometry)
        end
    end

    return api
end
