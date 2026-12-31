-- AC8 NUKE · 投放与爆点逻辑
-- 依赖注入（deps）把 UE4SS 原生调用挡在模块外，离线自检可用 mock 驱动同一份代码。
--
-- 必需 deps：
--   now(actor) -> seconds
--   readSelected(actor) -> string|nil          当前选中的武器类名
--   readAmmo(actor, weaponId) -> number|nil   原生弹量
--   requestBay(actor, active)                 舱门请求（由 J-35 bay 模块执行动画）
--   readBayFraction(actor) -> 0..1            舱门当前开度
--   spawnSystem(package, location, scale) -> handle
--   destroySystem(handle)
--   traceGround(location) -> {location={X,Y,Z}}|nil
--   spawnDecal(material, location, halfWidthCm, lifeS) -> handle
--   destroyDecal(handle)
--   spawnLight(location, params) -> handle
--   destroyLight(handle)
--   createTint(actor) -> handle                PostProcessComponent
--   setTintWeight(handle, weight)
--   destroyTint(handle)
--   cameraLocation() -> {X,Y,Z}
--   startCameraFade(strength, durationS)
--   collectTargets(point, radiusCm) -> array of
--        { actor=..., allied=bool, invincible=bool, health=n, minHealth=n, alive=bool }
--   applyDamage(target, floor)
--   log(message)
local M = {}

local function clamp01(x)
    if x < 0 then return 0 end
    if x > 1 then return 1 end
    return x
end

local function smooth(x)
    x = clamp01(x)
    return x * x * (3 - 2 * x)
end

local function distance(a, b)
    local dx, dy, dz = a.X - b.X, a.Y - b.Y, a.Z - b.Z
    return math.sqrt(dx * dx + dy * dy + dz * dz)
end

local function keyOf(actor)
    if actor.GetAddress ~= nil then return actor:GetAddress() end
    return tostring(actor)
end

-- 全屏染色包络：0 -> 0.12 s 上升 -> 25 s 保持 -> 30 s 归零
function M.tintEnvelope(age, tint)
    if age < 0 or age >= tint.endS then return 0 end
    if age < tint.inS then return smooth(age / tint.inS) end
    if age <= tint.holdS then return 1 end
    return 1 - smooth((age - tint.holdS) / (tint.endS - tint.holdS))
end

function M.create(config, deps)
    local cfg = config.weapon
    local fx = config.fx
    local dmg = config.damage
    local states = {}   -- actorKey -> 挂载/舱门状态
    local effects = {}  -- actorKey -> { entry, ... }
    local seen = {}     -- weaponKey -> true（每次激活只消费一次）

    local function log(message)
        if deps.log then deps.log(message) end
    end

    local function stateFor(actor)
        local k = keyOf(actor)
        local s = states[k]
        if s == nil then
            s = {
                fraction = 0,
                requesting = false,
                holdUntil = -math.huge,
                lastAmmo = nil,
                released = 0,
                releaseBlocked = 0,
                cycles = 0,
            }
            states[k] = s
        end
        return s
    end

    local function effectsFor(actor)
        local k = keyOf(actor)
        local list = effects[k]
        if list == nil then
            list = {}
            effects[k] = list
        end
        return list
    end

    ------------------------------------------------------------------ 舱门/投放
    local function updateMount(actor, dt)
        local s = stateFor(actor)
        local now = deps.now(actor)
        local selected = deps.readSelected(actor) == cfg.projectileClass
        local ammo = deps.readAmmo(actor, config.identity.weaponId)

        local dropped = false
        if ammo ~= nil and s.lastAmmo ~= nil and ammo < s.lastAmmo then
            dropped = true
            s.released = s.released + 1
            s.holdUntil = now + cfg.postReleaseHoldS
            if s.fraction < cfg.openGate then
                s.releaseBlocked = s.releaseBlocked + 1
                log(string.format('WARN release while bay %.2f open (gate %.2f)', s.fraction, cfg.openGate))
            end
        end
        if ammo ~= nil then s.lastAmmo = ammo end

        local wantOpen = (selected or dropped) or now < s.holdUntil
        if wantOpen ~= s.requesting then
            s.requesting = wantOpen
            deps.requestBay(actor, wantOpen)
            if wantOpen then s.cycles = s.cycles + 1 end
        end

        -- 舱门开度由 bay 模块推进；这里只读并记录
        local fraction = deps.readBayFraction(actor)
        if fraction ~= nil then s.fraction = clamp01(fraction) end
        return s, dropped
    end

    ---------------------------------------------------------------- 爆点与毁伤
    -- 可选视觉调用一律经 attempt()，失败只记日志，不打断命中结算。
    local function attempt(label, fn, ...)
        local ok, result = pcall(fn, ...)
        if not ok then
            log('WARN ' .. label .. ': ' .. tostring(result))
            return nil
        end
        return result
    end

    -- 把粒子组件的可观测状态压成一行日志，用于判断"生成了但看不见"到底卡在哪一层。
    local function describe(system)
        if system == nil then return 'nil' end
        local parts = {}
        local function add(label, fn)
            local ok, value = pcall(fn)
            if ok and value ~= nil then parts[#parts + 1] = label .. '=' .. tostring(value) end
        end
        add('name', function() return system:GetFullName() end)
        add('template', function() local t = system.Template; return t and t:IsValid() and t:GetFullName() or nil end)
        add('world', function()
            local p = system:K2_GetComponentLocation()
            return string.format('%.0f,%.0f,%.0f', p.X, p.Y, p.Z)
        end)
        add('active', function() return system:IsActive() end)
        add('visible', function() return system:IsVisible() end)
        add('particles', function() return system:GetNumActiveParticles() end)
        add('emitters', function() return system:GetNumEmitters() end)
        add('hidden', function() return system.bHiddenInGame end)
        add('bounds', function()
            local b = system.Bounds
            return string.format('%.0f,%.0f,%.0f/%.0f,%.0f,%.0f',
                b.Origin.X, b.Origin.Y, b.Origin.Z, b.BoxExtent.X, b.BoxExtent.Y, b.BoxExtent.Z)
        end)
        if #parts == 0 then return 'unreadable' end
        return table.concat(parts, ' ')
    end

    local function spawnImpact(actor, weaponKey, hit)
        local point = hit and hit.ImpactPoint or nil
        if point == nil then return nil end
        if seen[weaponKey] then return nil end
        seen[weaponKey] = true

        local now = deps.now(actor)
        local origin = {
            X = point.X + fx.blast.offsetCm.X,
            Y = point.Y + fx.blast.offsetCm.Y,
            Z = point.Z + fx.blast.offsetCm.Z,
        }
        local entry = { t0 = now, point = origin, decals = {}, damageDone = false, tint = nil, system = nil, light = nil }
        -- 先登记，再做视觉：r49 的崩溃就是视觉报错把整条命中链一起带走了。
        effectsFor(actor)[#effectsFor(actor) + 1] = entry

        entry.system = attempt('blast ' .. fx.blast.package, deps.spawnSystem,
            fx.blast.package, origin, fx.blast.scale)
        if entry.system == nil then
            log('ERROR blast ' .. fx.blast.package .. ' did not spawn')
        else
            log('blast ' .. describe(entry.system))
        end

        -- 记录相机与爆点的关系：如果距离/方位本身就不对，粒子再多也看不见。
        local view = attempt('camera', deps.cameraLocation)
        if view ~= nil then
            log(string.format('impact distance from camera = %.0f m', distance(view, origin) / 100))
        end

        -- 点光源：+50 m，3 s + 3 s 淡出
        local lightAt = {
            X = origin.X + fx.light.offsetCm.X,
            Y = origin.Y + fx.light.offsetCm.Y,
            Z = origin.Z + fx.light.offsetCm.Z,
        }
        entry.light = attempt('light', deps.spawnLight, lightAt, fx.light)

        -- 地面贴花：向下检测，命中才放
        local ground = attempt('ground trace', deps.traceGround, origin)
        if ground ~= nil and ground.location ~= nil then
            entry.decals[#entry.decals + 1] = attempt('scorch decal', deps.spawnDecal,
                fx.decals.scorch.material, ground.location, fx.decals.scorch.halfWidthCm, fx.decals.scorch.lifeS)
            entry.decals[#entry.decals + 1] = attempt('glow decal', deps.spawnDecal,
                fx.decals.glow.material, ground.location, fx.decals.glow.halfWidthCm, fx.decals.glow.lifeS)
        end

        -- 白闪：按相机距离衰减
        local camera = attempt('camera', deps.cameraLocation)
        if camera ~= nil then
            local d = distance(camera, origin)
            local strength = clamp01((fx.flash.farCm - d) / (fx.flash.farCm - fx.flash.nearCm))
            if strength > 0 then attempt('flash', deps.startCameraFade, strength, fx.flash.durationS) end
        end

        if deps.spawnCloud then
            local lastFrame, fps = 289 - 1, 24 -- E1 partial bake
            entry.cloud = attempt('E1 volume', deps.spawnCloud, origin, entry.system, lastFrame, fps)
            entry.cloudDuration = lastFrame / fps
        end
        log(string.format('impact at (%.1f, %.1f, %.1f): blast=%s light=%s decals=%d',
            origin.X, origin.Y, origin.Z,
            entry.system ~= nil and 'ok' or 'nil',
            entry.light ~= nil and 'ok' or 'nil', #entry.decals))
        return entry
    end

    local function applyAreaDamage(actor, entry)
        if entry.damageDone then return 0 end
        entry.damageDone = true
        local targets = deps.collectTargets(entry.point, dmg.radiusCm) or {}
        local affected = 0
        for _, target in ipairs(targets) do
            local ok = target.alive ~= false
            if ok and dmg.excludeAllied and target.allied then ok = false end
            if ok and dmg.excludeInvincible and target.invincible then ok = false end
            if ok and target.location ~= nil then
                if distance(target.location, entry.point) > dmg.radiusCm then ok = false end
            end
            if ok then
                local floor = math.max(0, target.minHealth or 0)
                if (target.health or 0) > floor then
                    deps.applyDamage(target, floor)
                    affected = affected + 1
                end
            end
        end
        log(string.format('area damage: radius=%.0f cm affected=%d', dmg.radiusCm, affected))
        return affected
    end

    local function updateEffects(actor, dt)
        local list = effectsFor(actor)
        local now = deps.now(actor)
        for i = #list, 1, -1 do
            local entry = list[i]
            local age = now - entry.t0
            if entry.cloud and age >= entry.cloudDuration then
                deps.destroySystem(entry.cloud)
                entry.cloud = nil
            end

            if not entry.damageDone and age >= dmg.delayS then
                applyAreaDamage(actor, entry)
            end

            -- 命中 1 s 后回采一次粒子状态：区分"没生成""生成了但 0 粒子""正常播放"。
            if entry.system ~= nil and not entry.probed and age >= 1.0 then
                entry.probed = true
                local ok, count = pcall(function() return entry.system:GetNumActiveParticles() end)
                local live = ok and tonumber(count) or nil
                if live == nil or live <= 0 then
                    log('BLAST EMPTY after 1s: ' .. describe(entry.system))
                else
                    log('blast alive after 1s: particles=' .. live)
                end
            end

            if entry.light and deps.updateLight then
                local remaining = 1 - clamp01((age - fx.light.lifeS) / fx.light.fadeS)
                deps.updateLight(entry.light, remaining)
                if remaining == 0 then
                    deps.destroyLight(entry.light)
                    entry.light = nil
                end
            end
            local weight = M.tintEnvelope(age, fx.tint)
            if weight > 0 then
                if entry.tint == nil then
                    entry.tint = deps.createTint(actor)
                end
                if entry.tint ~= nil then deps.setTintWeight(entry.tint, weight) end
            elseif entry.tint ~= nil then
                deps.destroyTint(entry.tint)
                entry.tint = nil
            end

            if age >= fx.blast.lifetimeS then
                if entry.cloud then deps.destroySystem(entry.cloud) end
                if entry.system ~= nil then deps.destroySystem(entry.system) end
                if entry.light ~= nil then deps.destroyLight(entry.light) end
                for _, decal in ipairs(entry.decals) do deps.destroyDecal(decal) end
                if entry.tint ~= nil then deps.destroyTint(entry.tint) end
                table.remove(list, i)
            end
        end
    end

    -------------------------------------------------------------------- public
    local api = {}

    function api.update(actor, dt)
        updateMount(actor, dt)
        updateEffects(actor, dt)
    end

    function api.onCapturedImpact(actor, weaponKey, point)
        return spawnImpact(actor, weaponKey, {ImpactPoint=point})
    end

    function api.clear(actor, id)
        local k = id or keyOf(actor)
        local list = effects[k]
        if list then
            for _, entry in ipairs(list) do
                if entry.cloud then deps.destroySystem(entry.cloud) end
                if entry.system ~= nil then deps.destroySystem(entry.system) end
                if entry.light ~= nil then deps.destroyLight(entry.light) end
                if entry.tint ~= nil then deps.destroyTint(entry.tint) end
                for _, decal in ipairs(entry.decals) do deps.destroyDecal(decal) end
            end
        end
        effects[k] = nil
        states[k] = nil
        if not id then
            deps.requestBay(actor, false)
        end
    end

    function api.state(actor)
        local s = states[keyOf(actor)]
        if s == nil then return nil end
        return {
            fraction = s.fraction,
            requesting = s.requesting,
            released = s.released,
            releaseBlocked = s.releaseBlocked,
            cycles = s.cycles,
        }
    end

    function api.effectCount(actor)
        local list = effects[keyOf(actor)]
        return list and #list or 0
    end

    function api.forgetWeapon(weapon)
        seen[keyOf(weapon)] = nil
    end

    function api.resetSeen()
        seen = {}
    end

    api.tintEnvelope = M.tintEnvelope
    return api
end

return M
