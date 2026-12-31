-- AESM field core (dependency-injected so it can be tested offline).
--
-- The field is created once, when the AESM weapon is fired. It has no end
-- time: every tick it damages enemies inside a sphere and forces enemy
-- missiles inside the same sphere to impact.
--
-- All engine access goes through `deps`; the UE4SS module supplies the real
-- implementation and the selftest supplies mocks.
local M = {}

local function distanceSq(a, b)
    local dx, dy, dz = a.X - b.X, a.Y - b.Y, a.Z - b.Z
    return dx * dx + dy * dy + dz * dz
end

local function pointOf(object, deps)
    local p = deps.location(object)
    if p == nil then return nil end
    return p
end

function M.create(config, deps)
    local cfg = {
        radiusCm = 320000.0,       -- 3200 m
        damagePerTick = 15.0,      -- HP per damage pulse
        damageIntervalS = 0.5,     -- pulse cadence
        missileIntervalS = 0.25,   -- detonation scan cadence
        detonateMissiles = true,
        maxTargets = 512,
        maxMissiles = 256,
        logPrefix = '[AESM] ',
    }
    for k, v in pairs(config or {}) do cfg[k] = v end

    local state = {
        active = false,
        activatedAt = nil,
        lastDamageAt = -math.huge,
        lastMissileAt = -math.huge,
        damagePulses = 0,
        damageDealt = 0.0,
        missilesDetonated = 0,
        lastTargetCount = 0,
        lastMissileCount = 0,
        errors = 0,
    }

    local function log(message)
        if deps.log then deps.log(cfg.logPrefix .. tostring(message)) end
    end

    local function warn(message)
        if state.errors < 12 then
            state.errors = state.errors + 1
            log('WARN ' .. tostring(message))
        end
    end

    local function call(fn, ...)
        if type(fn) ~= 'function' then return nil end
        local ok, value = pcall(fn, ...)
        if ok then return value end
        warn(tostring(value))
        return nil
    end

    -- --------------------------------------------------------------- activate
    local function activate(now, source)
        if state.active then return false end
        state.active = true
        state.activatedAt = now or 0
        state.lastDamageAt = state.activatedAt
        state.lastMissileAt = state.activatedAt
        log(string.format('field ACTIVE at %.2fs (%s) radius=%.0fm', state.activatedAt,
            tostring(source or 'trigger'), cfg.radiusCm / 100.0))
        return true
    end

    -- ----------------------------------------------------------- area damage
    local function damagePulse(now, player)
        local targets = call(deps.enemiesInRadius, player, cfg.radiusCm) or {}
        local affected = 0
        local dealt = 0.0
        for i = 1, math.min(#targets, cfg.maxTargets) do
            local target = targets[i]
            if call(deps.eligible, target) then
                local health = call(deps.health, target)
                local floor = call(deps.minHealth, target)
                if health ~= nil and floor ~= nil and health > floor then
                    local amount = math.min(cfg.damagePerTick, health - floor)
                    if amount > 0 and call(deps.applyDamage, target, amount, player) then
                        affected = affected + 1
                        dealt = dealt + amount
                    end
                end
            end
        end
        state.lastTargetCount = affected
        state.damagePulses = state.damagePulses + 1
        state.damageDealt = state.damageDealt + dealt
        if affected > 0 then
            log(string.format('damage pulse %d: %d target(s), %.1f HP (total %.1f)',
                state.damagePulses, affected, dealt, state.damageDealt))
        end
    end

    -- ------------------------------------------------- force missile impact
    local function missileSweep(now, player)
        local missiles = call(deps.missilesInRadius, player, cfg.radiusCm) or {}
        local count = 0
        local impacted = 0
        for i = 1, math.min(#missiles, cfg.maxMissiles) do
            local missile = missiles[i]
            if call(deps.eligible, missile) then
                count = count + 1
                local result = call(deps.forceImpact, missile, player)
                if result then
                    impacted = impacted + 1
                    state.missilesDetonated = state.missilesDetonated + 1
                    log(string.format('missile forced down: %s (%s)',
                        tostring(call(deps.nameOf, missile) or 'missile'), tostring(result)))
                end
            end
        end
        state.lastMissileCount = count
    end

    -- ---------------------------------------------------------------- tick
    local function tick(now, currentPlayer)
        if not state.active then return end
        local player = currentPlayer or call(deps.player)
        if player == nil then return end

        if now - state.lastDamageAt >= cfg.damageIntervalS then
            state.lastDamageAt = now
            damagePulse(now, player)
        end

        if cfg.detonateMissiles and now - state.lastMissileAt >= cfg.missileIntervalS then
            state.lastMissileAt = now
            missileSweep(now, player)
        end
    end

    local function reset()
        state.active = false
        state.activatedAt = nil
        state.lastDamageAt = -math.huge
        state.lastMissileAt = -math.huge
    end

    return {
        activate = activate,
        tick = tick,
        reset = reset,
        state = state,
        config = cfg,
    }
end

-- Exported for the selftest / diagnostics.
M.distanceSq = distanceSq
M.pointOf = pointOf

return M
