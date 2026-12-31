-- AESM field VFX core (dependency-injected so it can be tested offline).
--
-- Visual layer for the AESM area: a sphere/dome + two counter-rotating rings,
-- adapted from the AC7 Arsenal Bird "Rectenna Barrier":
--   dome  : low-opacity energy sphere      (AC7 FAS_Barrier10 / M_FAS_barrier10)
--   rings : bright inner/outer halos       (AC7 FAS_ring10_* / M_FAS_ring10_*)
--   pulse : opacity/intensity breathing     (AC7 Timeline_Ring intensity 1..20)
--   ripple: short wave at a missile impact  (AC7 AIAS_BarrierRipple, 3 s)
--
-- This module never touches the engine directly. The UE4SS adapter in main.lua
-- (or the selftest mocks) supplies spawn/move/param/destroy through `deps`, so
-- the timing and radius logic is testable without the game.
--
-- The radius always comes from the same CONFIG.radiusMeter as the damage sphere:
-- visuals and damage must never diverge.
local M = {}

local TWO_PI = math.pi * 2.0

function M.create(config, deps)
    local cfg = {
        radiusCm = 320000.0,      -- 3200 m, must match the damage sphere
        domeScale = 1.0,          -- visual scale versus the collision sphere
        domeOpacity = 0.18,       -- 0..1, additive energy sphere
        pulsePeriodS = 2.4,       -- breathing period
        pulseMin = 0.35,
        pulseMax = 1.0,
        ringSpinDegPerS = 12.0,   -- inner ring +, outer ring - (counter-rotating)
        rippleLifeS = 3.0,        -- matches AC7 Timeline_0
        rippleScale = 0.035,      -- ripple size / radius
        followPlayer = true,
        heightOffsetCm = 0.0,
        logPrefix = '[AESM] ',
    }
    for k, v in pairs(config or {}) do cfg[k] = v end

    local state = {
        active = false,
        spawned = false,
        fallback = false,         -- true when the FX asset is unavailable
        activatedAt = nil,
        handle = nil,
        spinDeg = 0.0,
        pulse = cfg.pulseMax,
        ripples = 0,
        errors = 0,
        lastCenter = nil,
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
        setParam('Radius', cfg.radiusCm * cfg.domeScale)
        setParam('Opacity', cfg.domeOpacity)
        setParam('Pulse', cfg.pulseMax)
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
        -- Sine breathing, clamped to [pulseMin, pulseMax].
        local phase = 0.5 + 0.5 * math.sin(TWO_PI * t / math.max(cfg.pulsePeriodS, 0.01))
        state.pulse = cfg.pulseMin + (cfg.pulseMax - cfg.pulseMin) * phase
        state.spinDeg = (state.spinDeg + cfg.ringSpinDegPerS * 0.25) % 360.0
        setParam('Pulse', state.pulse)
        setParam('RingSpin', state.spinDeg)
        setParam('RingSpinOuter', (360.0 - state.spinDeg) % 360.0)
        return true
    end

    -- ------------------------------------------------------------------ ripple
    local function ripple(now, point, kind)
        if not state.active then return false end
        if point == nil then return false end
        local size = cfg.radiusCm * cfg.rippleScale
        local handle = call(deps.spawnRipple, point, size, kind or 'missile')
        state.ripples = state.ripples + 1
        if handle ~= nil then
            call(deps.scheduleDestroy, handle, cfg.rippleLifeS)
        end
        return handle ~= nil
    end

    -- ------------------------------------------------------------------- reset
    local function reset()
        if state.handle ~= nil then
            call(deps.destroy, state.handle)
        end
        state.handle = nil
        state.active = false
        state.spawned = false
        state.lastCenter = nil
        state.spinDeg = 0.0
        state.pulse = cfg.pulseMax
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
