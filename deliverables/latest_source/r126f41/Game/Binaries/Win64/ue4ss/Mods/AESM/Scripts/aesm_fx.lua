-- AESM field/ripple runtime visual controller (dependency-injected; testable offline).
--
-- The runtime Blueprint assets own their meshes/materials/components:
--   /Game/Mods/AESM/FX/BP_AESM_Field : 600 m shell + two counter-rotating rings
--   /Game/Mods/AESM/FX/BP_AESM_Ripple: 21 m card, self-animating material, 3 s
--
-- This module decides what happens when, using deps supplied by main.lua:
--   spawnField(center, radiusCm, cfg)      -> actor/nil
--   prepareField(actor, activationTime)    -> cache components/MIDs, zero pulse phase
--   setParam(actor, name, value)           -> Radius/Opacity/RingSpin adapters
--   spawnRipple(point, fullSizeCm, kind, t)-> actor/nil (billboard + StartTime + SizeScale)
--   scheduleDestroy(actor, seconds)        -> engine lifespan + backup timer
--   move/destroy/location/log
--
-- No engine access here; main.lua supplies the real implementation, selftests use mocks.
local M = {}

local TWO_PI = math.pi * 2.0

function M.create(config, deps)
    local cfg = {
        radiusCm = 60000.0,       -- 600 m, matches the damage sphere in aesm_field.lua
        domeScale = 1.0,
        domeOpacity = 0.18,       -- material ShellOpacity default
        pulsePeriodS = 2.4,       -- material Time-based pulse period
        pulseAmplitude = 0.12,    -- relative pulse amplitude (art spec)
        ringSpinDegPerS = 12.0,   -- +A / -B around field-local Z
        rippleLifeS = 3.0,        -- exact lifetime
        rippleScale = 0.035,      -- 60000 cm * 0.035 = 2100 cm = art card radius 21 m
        followPlayer = true,
        heightOffsetCm = 0.0,
        logPrefix = '[AESM] ',
    }
    for k, v in pairs(config or {}) do cfg[k] = v end

    local state = {
        active = false,
        spawned = false,
        fallback = false,
        activatedAt = nil,
        handle = nil,
        spinDeg = 0.0,
        pulse = 1.0,
        ripples = 0,
        errors = 0,
        lastCenter = nil,
        rippleHandles = {},
    }

    local function log(message)
        if deps.log then deps.log(cfg.logPrefix .. tostring(message)) end
    end

    local function warn(message)
        if state.errors < 8 then
            state.errors = state.errors + 1
            log('WARN fx ' .. tostring(message))
        end
    end

    local function call(fn, ...)
        if type(fn) ~= 'function' then return nil end
        local ok, value = pcall(fn, ...)
        if ok then return value end
        warn(tostring(value))
        return nil
    end

    local function pointOf(player)
        local p = call(deps.location, player)
        if p == nil then return nil end
        return { X = p.X or 0.0, Y = p.Y or 0.0, Z = (p.Z or 0.0) + cfg.heightOffsetCm }
    end

    local function setParam(name, value)
        if state.handle == nil then return end
        call(deps.setParam, state.handle, name, value)
    end

    -- ---------------------------------------------------------------- activate
    local function activate(now, player)
        if state.active then return false end
        state.active = true
        state.activatedAt = now or 0
        local center = pointOf(player)
        state.handle = call(deps.spawnField, center, cfg.radiusCm, cfg)
        state.spawned = state.handle ~= nil
        if not state.spawned then
            state.fallback = true
            log('field FX asset missing; keeping native ESM visuals (fallback)')
            return true
        end
        state.lastCenter = center
        -- Sets MID pulse phase from the activation time, so t=0 is exactly
        -- ShellOpacity (0.18). Ring rotation is driven from tick below.
        call(deps.prepareField, state.handle, state.activatedAt)
        setParam('Radius', cfg.radiusCm * cfg.domeScale)
        setParam('Opacity', cfg.domeOpacity)
        setParam('RingSpin', 0.0)
        log(string.format('field FX ACTIVE at %.2fs radius=%.0fm', state.activatedAt,
            cfg.radiusCm / 100.0))
        return true
    end

    -- -------------------------------------------------------------------- tick
    local function tick(now, player)
        if not (state.active and state.spawned) then return false end
        local t = math.max(0.0, (now or 0) - (state.activatedAt or 0))
        if cfg.followPlayer then
            local center = pointOf(player)
            if center ~= nil then
                state.lastCenter = center
                call(deps.move, state.handle, center)
            end
        end
        -- Absolute angle from elapsed time: exactly 12 deg/s and smooth even if
        -- the caller's tick cadence varies. Ring B is derived in the adapter
        -- as 90 - spin, giving the opposite direction.
        state.spinDeg = (cfg.ringSpinDegPerS * t) % 360.0
        state.pulse = 1.0 + cfg.pulseAmplitude * math.sin(TWO_PI * t / math.max(cfg.pulsePeriodS, 0.01))
        setParam('RingSpin', state.spinDeg)
        return true
    end

    -- ------------------------------------------------------------------ ripple
    local function ripple(now, point, kind)
        if not state.active then return false end
        if point == nil then return false end
        local size = cfg.radiusCm * cfg.rippleScale
        local handle = call(deps.spawnRipple, point, size, kind or 'missile',
            now or state.activatedAt or 0)
        if handle == nil then return false end
        state.ripples = state.ripples + 1
        state.rippleHandles[#state.rippleHandles + 1] = handle
        if deps.scheduleDestroy then
            call(deps.scheduleDestroy, handle, cfg.rippleLifeS,
                now or state.activatedAt or 0)
        end
        return true
    end

    -- ------------------------------------------------------------------- reset
    local function reset()
        if state.handle ~= nil then
            call(deps.destroy, state.handle)
        end
        for i = 1, #state.rippleHandles do
            if state.rippleHandles[i] ~= nil then
                call(deps.destroy, state.rippleHandles[i])
            end
        end
        state.rippleHandles = {}
        state.handle = nil
        state.active = false
        state.spawned = false
        state.lastCenter = nil
        state.spinDeg = 0.0
        state.pulse = 1.0
        log('field FX reset')
    end

    return {
        activate = activate,
        tick = tick,
        ripple = ripple,
        reset = reset,
        state = state,
        config = cfg,
    }
end

return M
