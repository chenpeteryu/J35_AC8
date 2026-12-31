-- Offline selftest for the F36-H1 AESM runtime adapter (Lua 5.4 / lupa).
local core = assert(dofile('scripts/aesm_fx.lua'))

local checks, failures = 0, 0
local function check(name, condition, detail)
    checks = checks + 1
    if not condition then
        failures = failures + 1
        print(string.format('FAIL %s%s', name, detail and (' :: ' .. tostring(detail)) or ''))
    end
end

local function build(config)
    local calls = {
        spawnField = 0, prepareField = 0, move = 0, setParam = 0,
        spawnRipple = 0, scheduleDestroy = 0, destroy = 0,
    }
    local last = { params = {}, spawnRippleArgs = nil, destroyed = {}, scheduled = {} }
    local log = {}
    local deps = {
        location = function(player) return player and player.pos or nil end,
        spawnField = function(center, radiusCm, cfg)
            calls.spawnField = calls.spawnField + 1
            last.fieldCenter = center
            last.radiusCm = radiusCm
            return { id = 'field' }
        end,
        prepareField = function(actor, now)
            calls.prepareField = calls.prepareField + 1
            last.prepareHandle = actor
            last.prepareNow = now
        end,
        move = function(actor, center)
            calls.move = calls.move + 1
            last.moveCenter = center
        end,
        setParam = function(actor, name, value)
            calls.setParam = calls.setParam + 1
            last.params[#last.params + 1] = { name = name, value = value }
        end,
        spawnRipple = function(point, size, kind, now)
            calls.spawnRipple = calls.spawnRipple + 1
            last.spawnRippleArgs = { point = point, size = size, kind = kind, now = now }
            if last.failRipple then return nil end
            return { id = 'ripple' .. calls.spawnRipple }
        end,
        scheduleDestroy = function(actor, life)
            calls.scheduleDestroy = calls.scheduleDestroy + 1
            last.scheduled[#last.scheduled + 1] = { actor = actor, life = life }
        end,
        destroy = function(actor)
            calls.destroy = calls.destroy + 1
            last.destroyed[#last.destroyed + 1] = actor
        end,
        log = function(message) log[#log + 1] = message end,
    }
    local cfg = config or {}
    return {
        fx = core.create(cfg, deps),
        player = { pos = { X = 100, Y = 200, Z = 300 } },
        calls = calls, last = last, log = log,
    }
end

local function param(t, name)
    for i = #t.last.params, 1, -1 do
        local p = t.last.params[i]
        if p.name == name then return p.value end
    end
    return nil
end

do
    local t = build()
    check('default.radius', t.fx.config.radiusCm == 60000.0, t.fx.config.radiusCm)
    check('default.ripple_size', t.fx.config.radiusCm * t.fx.config.rippleScale == 2100.0)
    check('default.ring_speed', t.fx.config.ringSpinDegPerS == 12.0)
    check('default.life', t.fx.config.rippleLifeS == 3.0)
end

do
    local t = build()
    check('activate.first', t.fx.activate(10.0, t.player) == true)
    check('activate.idempotent', t.fx.activate(11.0, t.player) == false)
    check('activate.spawnField', t.calls.spawnField == 1, t.calls.spawnField)
    check('activate.radius_arg', t.last.radiusCm == 60000.0, t.last.radiusCm)
    check('activate.prepare', t.calls.prepareField == 1 and t.last.prepareNow == 10.0,
        tostring(t.last.prepareNow))
    check('activate.radius_param', param(t, 'Radius') == 60000.0, tostring(param(t, 'Radius')))
    check('activate.opacity_param', param(t, 'Opacity') == 0.18, tostring(param(t, 'Opacity')))
    check('activate.spin_zero', param(t, 'RingSpin') == 0.0, tostring(param(t, 'RingSpin')))
    check('activate.active', t.fx.state.active == true and t.fx.state.spawned == true)
    check('activate.log', table.concat(t.log, '\n'):find('field FX ACTIVE') ~= nil)
end

do
    local t = build()
    t.fx.activate(10.0, t.player)
    t.player.pos = { X = 500, Y = 600, Z = 700 }
    check('tick.true', t.fx.tick(11.0, t.player) == true)
    check('tick.move', t.calls.move == 1)
    check('tick.center', t.last.moveCenter.X == 500 and t.last.moveCenter.Z == 700)
    check('tick.spin_12deg_s', math.abs(t.fx.state.spinDeg - 12.0) < 1e-9, t.fx.state.spinDeg)
    check('tick.spin_param', math.abs(param(t, 'RingSpin') - 12.0) < 1e-9, tostring(param(t, 'RingSpin')))
    local expected = 1.0 + 0.12 * math.sin(2.0 * math.pi * 1.0 / 2.4)
    check('tick.pulse_diag', math.abs(t.fx.state.pulse - expected) < 1e-9, t.fx.state.pulse)

    t.fx.tick(13.0, t.player)
    check('tick.spin_36deg', math.abs(t.fx.state.spinDeg - 36.0) < 1e-9, t.fx.state.spinDeg)
end

do
    local t = build()
    t.fx.activate(10.0, t.player)
    check('ripple.ok', t.fx.ripple(11.0, { X = 100, Y = 200, Z = 400 }, 'missile') == true)
    check('ripple.size', t.last.spawnRippleArgs.size == 2100.0, t.last.spawnRippleArgs.size)
    check('ripple.kind', t.last.spawnRippleArgs.kind == 'missile')
    check('ripple.now', t.last.spawnRippleArgs.now == 11.0, t.last.spawnRippleArgs.now)
    check('ripple.scheduled', t.calls.scheduleDestroy == 1, t.calls.scheduleDestroy)
    check('ripple.life', t.last.scheduled[1].life == 3.0, t.last.scheduled[1].life)
    check('ripple.count', t.fx.state.ripples == 1, t.fx.state.ripples)
end

do
    local t = build()
    t.fx.activate(10.0, t.player)
    t.last.failRipple = true
    check('ripple.fail', t.fx.ripple(11.0, { X = 0, Y = 0, Z = 0 }, 'missile') == false)
    check('ripple.fail_count', t.fx.state.ripples == 0, t.fx.state.ripples)
    check('ripple.fail_no_schedule', t.calls.scheduleDestroy == 0, t.calls.scheduleDestroy)
    check('ripple.fail_no_handle', #t.fx.state.rippleHandles == 0, #t.fx.state.rippleHandles)
end

do
    local t = build()
    check('ripple.inactive', t.fx.ripple(1.0, { X = 0, Y = 0, Z = 0 }) == false)
    t.fx.activate(10.0, t.player)
    check('ripple.nil_point', t.fx.ripple(11.0, nil) == false)
end

do
    local t = build()
    t.fx.activate(10.0, t.player)
    for i = 1, 3 do
        t.fx.ripple(11.0 + i, { X = 0, Y = 0, Z = i }, 'missile')
    end
    check('ripple.three', t.fx.state.ripples == 3 and t.calls.spawnRipple == 3)
    t.fx.reset()
    check('reset.field_destroyed', t.calls.destroy >= 4, t.calls.destroy)
    check('reset.inactive', t.fx.state.active == false and t.fx.state.spawned == false)
    check('reset.handles_cleared', #t.fx.state.rippleHandles == 0)
    check('reset.reactivate', t.fx.activate(20.0, t.player) == true)
end

do
    local t = build()
    t.fx.activate(10.0, t.player)
    check('ripple.without_scheduler', t.fx.ripple(11.0, { X = 0, Y = 0, Z = 0 }, 'missile') == true)
    check('ripple.counted_once', t.fx.state.ripples == 1)
end

do
    -- simulate a missing spawned field by overriding spawnField to return nil
    local calls = { log = 0 }
    local logs = {}
    local deps = {
        location = function() return { X = 0, Y = 0, Z = 0 } end,
        spawnField = function() return nil end,
        log = function(m) logs[#logs + 1] = m end,
    }
    local fx = core.create({}, deps)
    check('fallback.activate', fx.activate(0, {}) == true)
    check('fallback.state', fx.state.active == true and fx.state.spawned == false and fx.state.fallback == true)
    check('fallback.tick', fx.tick(1, {}) == false)
    check('fallback.log', table.concat(logs, '\n'):find('keeping native ESM visuals') ~= nil)
end

print(string.format('selftest: checks=%d failures=%d', checks, failures))
if failures > 0 then
    error(string.format('%d fx selftest failure(s)', failures))
end
