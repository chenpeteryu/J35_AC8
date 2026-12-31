-- ============================================================================
--  AESM - Active/Area Electronic Support Measures
-- ============================================================================
--  New weapon identity : id 116, enum WID_aesm, row key AESM, string "aesm"
--  Class               : /Game/Mods/AESM/Weapons/BP_AESM
--  Donor               : stock BP_plwp_esm_a0 (native LiveElectronicSupportMeasures)
--  Slot                : first special-weapon slot (default configs index 2)
--
--  Behaviour implemented by this script:
--    1. wait for J-35 to register the private weapon id and cooked row;
--    2. patch the cloned class default object so the native ESM field is
--       enabled with a very long support/jamming duration and a 600 m radius;
--    3. detect the single shot (ammo 1 -> 0, or the weapon actor creation) and
--       switch on a Lua-side field that never expires;
--    4. every 0.5 s apply damage to enemies inside the sphere;
--    5. every 0.10 s force enemy missiles inside the sphere to impact.
--
--  The native ESM field supplies the circle/HUD/post-process visuals and the
--  passive "no need to keep this weapon selected" area. The Lua field adds the
--  damage and the missile barrier. Single-player only.
-- ============================================================================
local TAG = '[AESM] '
local VERSION = '0.1.1'

local function scriptDir()
    local info = debug and debug.getinfo and debug.getinfo(1, 'S')
    local source = info and info.source or ''
    if source:sub(1, 1) == '@' then source = source:sub(2) end
    return source:match('^(.*[/\\])') or ''
end

local okCore, fieldCore = pcall(dofile, scriptDir() .. 'aesm_field.lua')
if not okCore or type(fieldCore) ~= 'table' then
    print(TAG .. 'FATAL cannot load aesm_field.lua: ' .. tostring(fieldCore) .. '\n')
    return
end

-- Optional independent field visuals (v0.1.1). Missing module/asset must never
-- break the weapon: the field then falls back to the native ESM circle.
local okFx, fxCore = pcall(dofile, scriptDir() .. 'aesm_fx.lua')
if not okFx or type(fxCore) ~= 'table' then
    print(TAG .. 'WARN cannot load aesm_fx.lua: ' .. tostring(fxCore) .. '\n')
    fxCore = nil
end

local FIELD_RADIUS_METERS = 600.0

local CONFIG = {
    weaponId = 116,
    classPath = '/Game/Mods/AESM/Weapons/BP_AESM',
    -- The selected slot comes from the J-35 blueprint and loadout.

    radiusMeter = FIELD_RADIUS_METERS,
    field = {
        damagePerTick = 15.0,   -- HP per pulse
        damageIntervalS = 0.5,  -- 30 HP/s
        missileIntervalS = 0.10,
        detonateMissiles = true,
    },

    -- Independent field visuals, adapted from the AC7 Arsenal Bird barrier
    -- (dome + two counter-rotating rings + pulse + impact ripple). The asset
    -- contract is documented in specs/vfx_field.md; when the BP is absent the
    -- field keeps the native ESM circle and only logs a warning.
    fx = {
        enabled = true,
        fieldClass = '/Game/Mods/AESM/FX/BP_AESM_Field',
        rippleClass = '/Game/Mods/AESM/FX/BP_AESM_Ripple',
        domeScale = 1.0,
        domeOpacity = 0.18,
        pulsePeriodS = 2.4,
        ringSpinDegPerS = 12.0,
        rippleScale = 0.035,
        rippleLifeS = 3.0,
    },

    -- Native ESM tuning. A very large timer means "for the rest of the mission".
    nativeFields = {
        { 'SupportTimeCampaign', 1.0e9 },
        { 'JammingTimeCampaign', 1.0e9 },
        { 'SupportEffectRangeMeter', FIELD_RADIUS_METERS },
        { 'JammingEffectRangeMeter', FIELD_RADIUS_METERS },
        { 'EffectRangeMeter', FIELD_RADIUS_METERS },
        { 'bSupportEnable', true },
        { 'bJammingEnable', true },
        { 'bLockonSeekerJamming', true },
        { 'PostProcessTime', 3.0 },
        { 'EffectPriority', 1 },
        { 'MaxLoadedCount', 1 },
        { 'LifeTime', 1.0e9 },
        { 'LoadTime', 1.0e9 },
    },
}

local lastMessage, swappedPlane
local errors = {}
local ammoBaselinePending = false
local field -- assigned after the world-query helpers
local fx    -- optional field visual driver (aesm_fx.lua)

local function log(message)
    if message == lastMessage then return end
    lastMessage = message
    print(TAG .. tostring(message) .. '\n')
end

local function warn(message)
    local key = tostring(message)
    if errors[key] then return end
    errors[key] = true
    print(TAG .. 'WARN ' .. key .. '\n')
end

local function valid(object)
    if object == nil then return false end
    local ok, value = pcall(function() return object:IsValid() end)
    return ok and value == true
end

local function try(fn, ...)
    local ok, value = pcall(fn, ...)
    if ok then return value end
    return nil
end

local function classOf(object)
    return try(function() return object:GetClass():GetFName():ToString() end) or ''
end

local function loadAsset(path)
    local library = StaticFindObject('/Script/Engine.Default__KismetSystemLibrary')
    if not valid(library) then return nil end
    local ok, object = pcall(function()
        local soft = library:Conv_SoftObjPathToSoftObjRef(library:MakeSoftObjectPath(path))
        local asset = library:Conv_SoftObjectReferenceToObject(soft)
        if not valid(asset) then asset = library:LoadAsset_Blocking(soft) end
        return asset
    end)
    if ok and valid(object) then return object end
    return nil
end

local function findClass(path)
    local short = path:match('([^/]+)$')
    local full = path .. '.' .. short .. '_C'
    local class = try(function() return StaticFindObject(full) end)
    if valid(class) then return class, full end
    try(function() return loadAsset(full) end)
    class = try(function() return StaticFindObject(full) end)
    if valid(class) then return class, full end
    return nil, full
end

local function classCDO(path)
    local class = findClass(path)
    if valid(class) then
        local cdo = try(function() return class:GetCDO() end)
        if valid(cdo) then return cdo end
    end
    local short = path:match('([^/]+)$')
    local cdoPath = path .. '.Default__' .. short .. '_C'
    local cdo = try(function() return StaticFindObject(cdoPath) end)
    if valid(cdo) then return cdo end
    try(function() return loadAsset(cdoPath) end)
    return try(function() return StaticFindObject(cdoPath) end)
end

local function gameplay()
    return StaticFindObject('/Script/Engine.Default__GameplayStatics')
end

local function nowSeconds(actor)
    local statics = gameplay()
    if valid(statics) and actor ~= nil then
        return try(function() return statics:GetTimeSeconds(actor) end) or 0
    end
    return 0
end

local function closeEnough(current, value)
    if type(value) == 'boolean' then
        if type(current) == 'boolean' then return current == value end
        if type(current) == 'number' then return (current ~= 0) == value end
        return false
    end
    if type(current) ~= 'number' then return false end
    return math.abs(current - value) <= math.max(0.001, math.abs(value) * 1e-5)
end

local function applyNativeFields(object, label)
    if not valid(object) then return 0 end
    local applied = 0
    for _, pair in ipairs(CONFIG.nativeFields) do
        local field, value = pair[1], pair[2]
        local current = try(function() return object[field] end)
        if current == nil then
            warn(label .. ': ' .. field .. ' unavailable')
        elseif not closeEnough(current, value) then
            if pcall(function() object[field] = value end) then
                local read = try(function() return object[field] end)
                if closeEnough(read, value) then
                    applied = applied + 1
                else
                    warn(string.format('%s: %s did not stick (%s)', label, field, tostring(read)))
                end
            else
                warn(label .. ': cannot write ' .. field)
            end
        end
    end
    return applied
end

-- ---------------------------------------------------------------------------
-- 3) player / slot / ammo
-- ---------------------------------------------------------------------------
local function isPlayerPlane(actor)
    return valid(actor) and classOf(actor) == 'BP_PlayerPlane_J350001_j35_C'
        and actor:IsPlayerControlled() and actor:IsLocallyControlled()
end

local function playerPlane()
    for _, actor in ipairs(FindAllOf('BP_PlayerPlane_J350001_j35_C') or {}) do
        if isPlayerPlane(actor) then return actor end
    end
end

local function configsOf(actor)
    local activator = try(function() return actor.PlayerWeaponActivator end)
    if not valid(activator) then return nil end
    local equipped = try(function() return activator.EquippedWeapons end)
    if not valid(equipped) then return nil end
    local configs = try(function() return equipped.Configs end)
    if configs == nil then return nil end
    return configs
end

local function readAmmo(actor)
    local activator = try(function() return actor.PlayerWeaponActivator end)
    if not valid(activator) then return nil end
    local configs = configsOf(actor)
    if not configs then return nil end
    local count = try(function() return configs:GetArrayNum() end) or 0
    for index = 1, count do
        local entry = try(function() return configs[index] end)
        local cdo = entry and try(function() return entry.WeaponClassDefaultObject end)
        if valid(cdo) and classOf(cdo) == 'BP_AESM_C' then
            local ammo = try(function() return activator:GetWeaponCount(index - 1) end)
            return ammo, index - 1
        end
    end
    return nil, nil
end

local function setAmmo(actor, slot, target)
    local activator = try(function() return actor.PlayerWeaponActivator end)
    if not valid(activator) then return false, false end
    local before = try(function() return activator:GetWeaponCount(slot) end)
    if before == target then return true, false end

    -- The exact setter name is not public; try the reflected candidates and
    -- verify by reading the native count back.
    for _, name in ipairs({ 'SetWeaponCount', 'SetWeaponAmmoCount', 'SetAmmoCount', 'SetAmmoMax', 'SetAmmoMin' }) do
        local ok = pcall(function() activator[name](activator, slot, target) end)
        if ok then
            local after = try(function() return activator:GetWeaponCount(slot) end)
            if after == target then return true, true end
        end
    end
    for _, property in ipairs({ 'WeaponCounts', 'WeaponAmmoCounts', 'AmmoCounts' }) do
        local array = try(function() return activator[property] end)
        if array ~= nil then
            if pcall(function() array[slot + 1] = target end) then
                local after = try(function() return activator:GetWeaponCount(slot) end)
                if after == target then return true, true end
            end
        end
    end
    return false, false
end

local function forceAmmo(actor, slot)
    return setAmmo(actor, slot, 1)
end

local function prepareEquippedWeapon(actor)
    local _, slot = readAmmo(actor)
    if slot == nil then return false, 'waiting for equipped AESM' end
    if swappedPlane ~= actor:GetAddress() then
        local enforced, changed = forceAmmo(actor, slot)
        if changed then ammoBaselinePending = true end
        if not enforced then warn('AESM single-round ammo setter unavailable') end
    end
    return true, 'AESM native loadout ready'
end

local function allyKeys(player)
    local keys = {}
    keys[tostring(player:GetAddress())] = true
    local activator = try(function() return player.PlayerWeaponActivator end)
    local selection = activator and try(function() return activator.CachedTargetSelection end)
    if valid(selection) then
        local allies = try(function() return selection.AllyGameObjects end)
        if valid(allies) then
            for i = 1, math.min(4096, allies:GetArrayNum()) do
                local ally = allies[i]
                if valid(ally) then keys[tostring(ally:GetAddress())] = true end
            end
        end
    end
    return keys
end

local function pointOf(object)
    local point = try(function() return object:GetLeadPoint() end)
    if point == nil then point = try(function() return object:K2_GetActorLocation() end) end
    return point
end

local function inRadius(point, center, radiusSq)
    if point == nil then return false end
    local dx, dy, dz = point.X - center.X, point.Y - center.Y, point.Z - center.Z
    return dx * dx + dy * dy + dz * dz <= radiusSq
end

local function isEligible(object)
    if not valid(object) then return false end
    if try(function() return object:IsActorBeingDestroyed() end) == true then return false end
    local class = classOf(object)
    if class:find('plwp_', 1, true) or class:find('Missile', 1, true) then
        -- Projectile classes are not guaranteed to implement the game-object
        -- alive/activated pair; validity + not-being-destroyed is enough.
        return true
    end
    if object.bIsInvincible == true then return false end
    local alive = try(function() return object:IsAlive() end)
    if alive == false then return false end
    local activated = try(function() return object:IsActivated() end)
    if activated == false then return false end
    return true
end

local function isAirDamageTarget(target)
    if not isEligible(target) then return false end
    local class = classOf(target):lower()
    if class:find('plwp_', 1, true) or class:find('missile', 1, true) then return false end
    return try(function() return target:IsAir() end) == true
end

local function enemiesInRadius(player, radiusCm)
    local activator = try(function() return player.PlayerWeaponActivator end)
    local selection = activator and try(function() return activator.CachedTargetSelection end)
    if not valid(selection) then return {} end
    local center = try(function() return player:K2_GetActorLocation() end)
    if center == nil then return {} end
    local allies = allyKeys(player)
    local radiusSq = radiusCm * radiusCm
    local result, seen = {}, {}
    local arrays = { 'TargetCandidates', 'UnTargetableCandidates', 'MainTargetObjects', 'SubTargetObjects' }
    for _, name in ipairs(arrays) do
        local array = try(function() return selection[name] end)
        if valid(array) then
            for i = 1, math.min(4096, array:GetArrayNum()) do
                local target = array[i]
                if valid(target) then
                    local key = tostring(target:GetAddress())
                    if not seen[key] and not allies[key] and target.bIsAlly ~= true then
                        seen[key] = true
                        if isAirDamageTarget(target) and inRadius(pointOf(target), center, radiusSq) then
                            result[#result + 1] = target
                        end
                    end
                end
            end
        end
    end
    return result
end

local NON_MISSILE_HINTS = {
    'esm', 'ecm', 'iews', 'flare', 'gun', 'mgp', 'bomb', 'ugb', 'gpb', 'sffs', 'sod', 'faeb', 'uav',
}
local MISSILE_HINTS = {
    'msl', 'aam', 'agm', 'lacm', 'lasm', 'sasm', 'saam', 'laam', 'qaam', 'hcaa', 'hpaa', 'hvaa',
    'admm', 'mpbm', 'rkt',
}

local function looksLikeMissile(class)
    local lower = string.lower(class)
    for _, hint in ipairs(NON_MISSILE_HINTS) do
        if lower:find('plwp_' .. hint, 1, true) then return false end
    end
    for _, hint in ipairs(MISSILE_HINTS) do
        if lower:find('plwp_' .. hint, 1, true) or lower:match('plwp_%d+' .. hint) then return true end
    end
    if lower:find('missile', 1, true) then return true end
    if lower:find('bp_ai_', 1, true) and (lower:find('aam', 1, true) or lower:find('sam', 1, true)) then
        return true
    end
    return false
end

local sweepAt,reportAt,phase=nil,0,0
local function missilesInRadius(player, radiusCm)
    local started=os.clock()
    local gap=sweepAt and started-sweepAt or 0
    sweepAt=started
    local center = try(function() return player:K2_GetActorLocation() end)
    if center == nil then return {} end
    local allies
    local radiusSq = radiusCm * radiusCm
    local result, seen = {}, {}

    local candidates = {}
    local ok, all = pcall(function() return FindAllOf('LiveWeaponBase') end)
    if ok and all ~= nil then
        for _, object in ipairs(all) do candidates[#candidates + 1] = object end
    end
    local baseCount=#candidates
    if baseCount==0 then
        phase=(phase+1)%3
        for i, class in ipairs({
            'BP_plwp_msl_a0_C', 'BP_plwp_msl_a1_C', 'BP_plwp_msl_f0_C', 'BP_plwp_msl_r0_C',
            'BP_plwp_msl_Bot_C', 'BP_plwp_4aam_a0_C', 'BP_plwp_6aam_a0_C', 'BP_plwp_8aam_a0_C',
            'BP_plwp_saam_a0_C', 'BP_plwp_qaam_a0_C', 'BP_plwp_laam_a0_C', 'BP_plwp_sasm_a0_C',
            'BP_plwp_lacm_a0_C', 'BP_plwp_lasm_a0_C', 'BP_plwp_lagm_a0_C', 'BP_plwp_4agm_a0_C',
        }) do
            if i<=5 or i%3==phase then
                for _, object in ipairs(FindAllOf(class) or {}) do candidates[#candidates + 1] = object end
            end
        end
    end

    for _, missile in ipairs(candidates) do
        if valid(missile) then
            local key = tostring(missile:GetAddress())
            if not seen[key] and missile ~= player and looksLikeMissile(classOf(missile))
                and inRadius(try(function() return missile:K2_GetActorLocation() end), center, radiusSq) then
                allies=allies or allyKeys(player)
                seen[key] = true
                local owner = try(function() return missile.OwningGameObject end)
                    or try(function() return missile:GetOwner() end)
                local ownerKey = valid(owner) and tostring(owner:GetAddress()) or nil
                local isAlly = missile.bIsAlly == true or (ownerKey ~= nil and allies[ownerKey])
                local isEnemy = missile.bIsEnemy == true or (valid(owner) and owner.bIsEnemy == true)
                if not isEnemy and not isAlly and valid(owner) then
                    local ownerClass = classOf(owner)
                    if ownerClass:find('AI', 1, true) or ownerClass:find('Enemy', 1, true) then
                        isEnemy = true
                    end
                end
                if not isAlly and isEnemy and isEligible(missile) then
                    result[#result + 1] = missile
                end
            end
        end
    end
    if started>=reportAt then
        log(('sweep gap=%.3fs base=%d candidates=%d eligible=%d cost=%.2fms'):format(
            gap,baseCount,#candidates,#result,1000*(os.clock()-started)))
        reportAt=started+5
    end
    return result
end

local function forceImpact(missile, player)
    local location = try(function() return missile:K2_GetActorLocation() end)
    if location == nil then return nil end

    local hit = {}
    local white = { R = 1, G = 1, B = 1, A = 1 }
    local library = StaticFindObject('/Script/Engine.Default__KismetSystemLibrary')
    if valid(library) then
        local below = { X = location.X, Y = location.Y, Z = location.Z - 2000000.0 }
        local traced = try(function()
            return library:LineTraceSingle(player, location, below, 0, false, { player }, 0, hit, true, white, white, 0)
        end)
        if traced then
            if pcall(function() missile:OnImpact(hit) end) then return 'terrain-impact' end
        end
    end

    -- Barrier-style mid-air detonation: the barrier is not terrain, so fall
    -- back to a synthetic hit at the missile position.
    local synthetic = {
        ImpactPoint = location,
        ImpactNormal = { X = 0, Y = 0, Z = 1 },
        bBlockingHit = true,
        bStartPenetrating = false,
        Time = 0,
        Distance = 0,
    }
    if pcall(function() missile:OnImpact(synthetic) end) then return 'barrier-impact' end

    -- Last resort so a missile can never remain inside the field.
    if pcall(function() missile:K2_DestroyActor() end) then return 'destroyed' end
    return nil
end

-- A missile that survives a failed OnImpact must not be hammered every
-- 0.25 s. Keep a short per-actor cooldown so the native callback can settle.
local impactAttempts = {}
local function forceImpactThrottled(missile, player)
    local key = tostring(missile:GetAddress())
    local now = nowSeconds(player)
    local previous = impactAttempts[key]
    if previous ~= nil and now>=previous and now-previous<0.20 then return nil end
    impactAttempts[key] = now
    local point = try(function() return missile:K2_GetActorLocation() end)
    local result = forceImpact(missile, player)
    if result ~= nil and fx ~= nil and point ~= nil then
        pcall(function()
            fx.ripple(now, { X = point.X, Y = point.Y, Z = point.Z }, 'missile')
        end)
    end
    return result
end

-- ---------------------------------------------------------------------------
-- 5) field lifecycle
-- ---------------------------------------------------------------------------
field = fieldCore.create({
    radiusCm = CONFIG.radiusMeter * 100.0,
    damagePerTick = CONFIG.field.damagePerTick,
    damageIntervalS = CONFIG.field.damageIntervalS,
    missileIntervalS = CONFIG.field.missileIntervalS,
    detonateMissiles = CONFIG.field.detonateMissiles,
    logPrefix = TAG,
}, {
    player = function() return playerPlane() end,
    enemiesInRadius = enemiesInRadius,
    missilesInRadius = missilesInRadius,
    eligible = isEligible,
    health = function(object) return try(function() return object:GetHealth() end) end,
    minHealth = function(object) return try(function() return object:GetMinHealth() end) end,
    applyDamage = function(target, amount, attacker)
        if not isAirDamageTarget(target) then return false end
        return pcall(function() target:ModifyHealth(-amount, attacker, true) end)
    end,
    forceImpact = forceImpactThrottled,
    nameOf = function(object) return classOf(object) end,
    log = function(message) print(message .. '\n') end,
})

-- ---------------------------------------------------------------------------
-- 5b) field visuals (adapted from the AC7 Arsenal Bird Rectenna Barrier)
-- ---------------------------------------------------------------------------
local function spawnActorFromClass(classPath, location, rotation)
    local class = findClass(classPath)
    if class == nil then return nil end
    local statics = gameplay()
    if not valid(statics) then return nil end
    local ok, actor = pcall(function()
        return statics:SpawnActorFromClass(class, location, rotation, false, nil)
    end)
    if ok and valid(actor) then return actor end
    return nil
end

local function fieldParam(actor, name, value)
    if not valid(actor) then return end
    -- Asset contract: BP_AESM_Field exposes SetFieldParam(Name, Value) which
    -- forwards to its material instances. A missing function is equivalent to
    -- "visual asset not built yet" and must stay silent for gameplay.
    pcall(function() actor:SetFieldParam(name, value) end)
end

if fxCore ~= nil and CONFIG.fx.enabled then
    fx = fxCore.create({
        radiusCm = CONFIG.radiusMeter * 100.0,
        domeScale = CONFIG.fx.domeScale,
        domeOpacity = CONFIG.fx.domeOpacity,
        pulsePeriodS = CONFIG.fx.pulsePeriodS,
        ringSpinDegPerS = CONFIG.fx.ringSpinDegPerS,
        rippleScale = CONFIG.fx.rippleScale,
        rippleLifeS = CONFIG.fx.rippleLifeS,
        logPrefix = TAG,
    }, {
        location = function(actor)
            return try(function() return actor:K2_GetActorLocation() end)
        end,
        spawnField = function(center, radiusCm, cfg)
            return spawnActorFromClass(CONFIG.fx.fieldClass, center,
                { Pitch = 0, Yaw = 0, Roll = 0 })
        end,
        move = function(actor, center)
            pcall(function() actor:SetActorLocation(center, false, nil, true) end)
        end,
        setParam = fieldParam,
        spawnRipple = function(point, size, kind)
            return spawnActorFromClass(CONFIG.fx.rippleClass, point,
                { Pitch = 0, Yaw = 0, Roll = 0 })
        end,
        destroy = function(actor)
            pcall(function() actor:K2_DestroyActor() end)
        end,
        log = function(message) print(message .. '\n') end,
    })
end

local function fxActivate(actor)
    if fx == nil then return end
    pcall(function() fx.activate(nowSeconds(actor), actor) end)
end

local lastAmmo, armed
local function observeAmmo(actor)
    local ammo, slot = readAmmo(actor)
    if ammo == nil then return end
    if ammoBaselinePending then
        lastAmmo = ammo
        armed = ammo > 0
        ammoBaselinePending = false
        return
    end
    if lastAmmo == nil then lastAmmo = ammo end
    if ammo > 0 then armed = true end
    if armed and ammo < lastAmmo then
        field.activate(nowSeconds(actor), 'ammo-drop')
        fxActivate(actor)
        -- Enforce the single-shot contract even when the donor slot started
        -- with more than one round.
        if slot ~= nil and ammo > 0 then
            local _, changed = setAmmo(actor, slot, 0)
            if changed then
                lastAmmo = 0
                return
            end
        end
    end
    lastAmmo = ammo
end

local function activateFromWeapon(context)
    local weapon = context:get()
    if valid(weapon) and classOf(weapon) == 'BP_AESM_C' then
        local player = playerPlane()
        if not valid(player) then return end
        local owner = weapon.OwningGameObject
        if not valid(owner) or owner:GetAddress() ~= player:GetAddress() then return end
        local ammo = readAmmo(player)
        -- Do not activate merely because the class was loaded/equipped. The
        -- shot is only confirmed once the native count is already zero; the
        -- ammo-drop watcher is the primary trigger.
        if ammo == 0 then
            field.activate(nowSeconds(player), 'weapon-created-ammo0')
            fxActivate(player)
        end
    end
end

for _, functionName in ipairs({ 'OnCreateWeapon_BP', 'OnInitialized' }) do
    local ok, err = pcall(function()
        RegisterHook('/Script/Live.LiveWeaponBase:' .. functionName, function(context)
            local okCall, message = pcall(activateFromWeapon, context)
            if not okCall then warn('activation hook: ' .. tostring(message)) end
        end)
    end)
    if not ok then warn('cannot hook ' .. functionName .. ': ' .. tostring(err)) end
end

-- A field belongs to one mission. Reset when the player actor ends (mission
-- change / death), not when the player merely switches weapons.
local okEndPlay, endPlayError = pcall(function()
    RegisterHook('/Script/Engine.Actor:ReceiveEndPlay', function(context)
        local actor = context:get()
        if isPlayerPlane(actor) then
            field.reset()
            if fx ~= nil then pcall(function() fx.reset() end) end
            lastAmmo = nil
            armed = false
            ammoBaselinePending = false
            for key in pairs(impactAttempts) do impactAttempts[key] = nil end
            log('player endplay: AESM field reset')
        end
    end)
end)
if not okEndPlay then warn('cannot hook ReceiveEndPlay: ' .. tostring(endPlayError)) end

-- ---------------------------------------------------------------------------
-- 6) registration / tick loops
-- ---------------------------------------------------------------------------
local function registrationTick()
    local engine = FindFirstOf('LiveGameEngine')
    if not valid(engine) then return 'waiting for LiveGameEngine' end
    local instance = try(function() return engine.GameInstance end)
    if not valid(instance) then return 'waiting for game instance' end
    local manager = try(function() return instance.InformationManager_ end)
    if not valid(manager) then return 'waiting for information manager' end

    local cache = manager.WeaponDataMap_
    if not cache or not cache:Contains(CONFIG.weaponId) then return 'waiting for J-35 weapon registration' end
    local actor = playerPlane()
    if not valid(actor) then return 'waiting for player aircraft' end
    applyNativeFields(classCDO(CONFIG.classPath), 'AESM CDO')
    local swapped, message = prepareEquippedWeapon(actor)
    if not swapped then return message end
    swappedPlane = actor:GetAddress()
    return message
end

LoopInGameThreadWithDelay(1000, function()
    local ok, message = pcall(registrationTick)
    if not ok then message = tostring(message) end
    if message ~= lastMessage then log(message) end
    return false
end)

local nextAmmoAt=0
LoopInGameThreadWithDelay(100, function()
    local stamp=os.clock()
    local due=stamp>=nextAmmoAt
    if not due and not field.state.active then return false end
    local ok, message = pcall(function()
        if due then nextAmmoAt=stamp+0.24 end
        local actor = playerPlane()
        if not valid(actor) then return end
        local now=nowSeconds(actor)
        if due then observeAmmo(actor) end
        if not field.state.active then return end
        local body=actor.PlaneBodyMesh
        if valid(body) and (body.bHiddenInGame or not body:IsVisible()) then return end
        field.tick(now,actor)
        if due and fx ~= nil then pcall(function() fx.tick(now, actor) end) end
    end)
    if not ok then warn('field tick: ' .. tostring(message)) end
    return false
end)

print(TAG .. 'v' .. VERSION .. ' loaded; weapon id ' .. CONFIG.weaponId ..
    ', radius ' .. CONFIG.radiusMeter .. ' m, single-shot infinite field\n')
