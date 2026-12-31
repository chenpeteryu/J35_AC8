-- XSWL 可收放 EML 发射器 · 运行时模块
-- 契约来源：J35_AC8/deliverables/J35-EML收放与舱门联动交接.md
--
-- 用法（主工程）：
--   local XSWL = dofile(root .. 'xswl_launcher.lua')
--   local launcher = XSWL.create(deps)
--   -- 每帧：
--   launcher.update(actor, dt)
--   -- 切换机体/销毁：
--   launcher.detach(actor)
--
-- deps 可注入：
--   load(path, optional) -> UObject
--   valid(obj) -> boolean
--   requestBay(actor, active)          -- 共享舱门开舱请求
--   readBayFraction(actor) -> 0..1    -- 共享舱门实际进度
--   readSelected(actor) -> string|nil -- 当前选中的专武类名
--   readLaunch(actor) -> {serial=n}|nil
--   log(message)
-- 未注入时使用下方默认实现（读取 LivePlayerWeaponActivator / 原生弹体）。
local M = {}

local function defaultValid(o)
    return o ~= nil and o:IsValid()
end

local function defaultLoad(path, optional)
    local ks = StaticFindObject('/Script/Engine.Default__KismetSystemLibrary')
    if not ks then
        if optional then return nil end
        error('KismetSystemLibrary unavailable')
    end
    local ok, asset = pcall(function()
        local soft = ks:Conv_SoftObjPathToSoftObjRef(ks:MakeSoftObjectPath(path))
        local obj = ks:Conv_SoftObjectReferenceToObject(soft)
        if obj == nil or not obj:IsValid() then obj = ks:LoadAsset_Blocking(soft) end
        return obj
    end)
    if not ok or asset == nil or not asset:IsValid() then
        if optional then return nil end
        error('missing asset ' .. tostring(path))
    end
    return asset
end

local function addr(o)
    local ok, value = pcall(function() return o:GetAddress() end)
    return ok and tostring(value) or nil
end

local function clamp01(x)
    if x < 0 then return 0 end
    if x > 1 then return 1 end
    return x
end

local function smooth(x)
    return x * x * (3 - 2 * x)
end

local function lerp(a, b, t)
    return a + (b - a) * t
end

-- 默认选中读取：EquippedWeapons.Configs[selected + 2] 的 WeaponClassDefaultObject。
-- 选中槽位偏移 0x308 与 PW-Mk.I 1.2.3 的 RGL 读取一致；J-35 使用同一 AC8 构建。
local selectedPropertyInstalled = false
local function ensureSelectedProperty()
    if selectedPropertyInstalled then return true end
    local ok = pcall(function()
        RegisterCustomProperty({
            Name = 'XSWLSelectedWeaponSlotV1',
            Type = PropertyTypes.IntProperty,
            BelongsToClass = '/Script/Live.LivePlayerWeaponActivator',
            OffsetInternal = 0x308,
        })
    end)
    selectedPropertyInstalled = ok
    return ok
end

local function defaultReadSelected(actor, cfg)
    if not defaultValid(actor) then return nil end
    local av = actor.PlayerWeaponActivator
    if not defaultValid(av) then
        av = actor:GetComponentByClass(StaticFindObject('/Script/Live.LivePlayerWeaponActivator'))
    end
    if not defaultValid(av) or not defaultValid(av.EquippedWeapons) then return nil end
    ensureSelectedProperty()
    local selected = tonumber(av.XSWLSelectedWeaponSlotV1)
    if selected == nil or selected < 0 or selected > 2 then return nil end
    local configs = av.EquippedWeapons.Configs
    local index = selected + 2
    if index > configs:GetArrayNum() then return nil end
    local cdo = configs[index].WeaponClassDefaultObject
    if not defaultValid(cdo) then return nil end
    local name = cdo:GetClass():GetFName():ToString()
    if cfg.classNames[name] then return name end
    return false -- 读取成功，但当前选中的不是 XSWL
end

-- One launcher flash per observed firing batch. The stock EML class
-- owns every individual shot and its native effects independently.
local function defaultReadLaunch(state, actor, cfg)
    local av = actor.PlayerWeaponActivator
    if not defaultValid(av) or not defaultValid(av.EquippedWeapons) then return nil end
    local configs = av.EquippedWeapons.Configs
    for index = 1, configs:GetArrayNum() do
        local cdo = configs[index].WeaponClassDefaultObject
        if defaultValid(cdo) and cfg.classNames[cdo:GetClass():GetFName():ToString()] then
            local count = av:GetWeaponCount(index - 1)
            if type(count) ~= "number" or count < 0 then return nil end
            local key = addr(av)
            local previous = state.lastAmmo
            state.lastAmmo = { count = count, slot = index, activator = key }
            if previous and previous.activator == key and previous.slot == index and count < previous.count then
                state.ammoSerial = state.ammoSerial + 1
                return {serial = state.ammoSerial, source = "ammo", spent = previous.count - count}
            end
            return nil
        end
    end
    state.lastAmmo = nil
end

local function makeDeps(overrides, cfg)
    overrides = overrides or {}
    local deps = {
        load = overrides.load or defaultLoad,
        valid = overrides.valid or defaultValid,
        mountRail = overrides.mountRail, requestBay = overrides.requestBay,
        readBayFraction = overrides.readBayFraction,
        readSelected = overrides.readSelected,
        readLaunch = overrides.readLaunch,
        log = overrides.log,
        now = overrides.now,
    }
    deps.readSelected = deps.readSelected or function(actor) return defaultReadSelected(actor, cfg) end
    deps.readLaunch = deps.readLaunch or function(actor, state, now) return defaultReadLaunch(state, actor, cfg, now) end
    return deps
end

function M.create(options)
    options = options or {}
    local cfg = options.config
    if cfg == nil then
        local configPath = options.configPath
        if configPath == nil then
            local info = debug.getinfo(1, 'S')
            local source = info and info.source or ''
            local directory = source:sub(1, 1) == '@' and source:sub(2):match('^(.*[/\\])') or nil
            configPath = (directory or '') .. 'xswl_config.lua'
        end
        cfg = dofile(configPath)
    end
    local deps = makeDeps(options and options.deps, cfg)
    local states = {}
    local logPrefix = cfg.logPrefix

    local function log(message)
        if logPrefix then
            local text = logPrefix .. ' ' .. tostring(message)
            if deps.log then deps.log(text) else print(text .. '\n') end
        end
    end

    local function valid(o)
        local ok, result = pcall(deps.valid, o)
        return ok and result
    end

    local function nowFor(actor)
        if deps.now then return deps.now(actor) end
        local ok, value = pcall(function()
            return actor:GetGameTimeSinceCreation()
        end)
        if ok and type(value) == 'number' then return value end
        return os.clock()
    end

    local function stateFor(actor)
        if not valid(actor) then return nil end
        local key = addr(actor)
        if not key then return nil end
        local state = states[key]
        if state and state.actor ~= actor then
            -- 地址复用：旧状态属于已销毁实例。
            states[key] = nil
            state = nil
        end
        if not state then
            state = {
                actor = actor,
                key = key,

                fraction = 0,
                visible = false,

                ammoSerial = 0,
                lastAmmo = nil,

                fxUntil = 0,
                lastSelected = nil,
                bayRequested = false,
                releaseAt = nil,
            }
            states[key] = state
        end
        return state
    end

    local function bodyOf(actor)
        if valid(actor.PlaneBodyMesh) then return actor.PlaneBodyMesh end
        local ok, body = pcall(function() return actor:GetComponentByClass(StaticFindObject('/Script/Engine.SkeletalMeshComponent')) end)
        if ok and valid(body) then return body end
        return nil
    end

    local function loadMesh()
        local mesh = deps.load(cfg.meshPath, true)
        if valid(mesh) then return mesh end
        if cfg.meshFallbackPath then
            mesh = deps.load(cfg.meshFallbackPath, true)
            if valid(mesh) then return mesh end
        end
        return nil
    end

    local function ensureComponent(state)
        if valid(state.comp) then return state.comp end
        if state.meshFailed then return nil end
        local actor = state.actor
        local body = bodyOf(actor)
        if not valid(body) then return nil end
        local mesh = loadMesh()
        if not valid(mesh) then
            state.meshFailed = true
            log('launcher mesh unavailable: ' .. tostring(cfg.meshPath))
            return nil
        end
        local cls = StaticFindObject('/Script/Engine.StaticMeshComponent')
        if not cls then
            log('StaticMeshComponent class unavailable')
            return nil
        end
        local identity = {
            Translation = { X = 0, Y = 0, Z = 0 },
            Rotation = { X = 0, Y = 0, Z = 0, W = 1 },
            Scale3D = { X = 1, Y = 1, Z = 1 },
        }
        local comp = actor:AddComponentByClass(cls, false, identity, false)
        if not valid(comp) then
            log('launcher component creation failed')
            return nil
        end
        pcall(function() comp:SetMobility(2) end) -- Movable
        comp:SetCollisionEnabled(0)
        comp:SetCastShadow(false)
        comp:SetVisibility(false, false)
        comp:SetStaticMesh(mesh)
        local attached = comp:K2_AttachToComponent(body, FName('None'), 0, 0, 0, false)
        if attached == false then
            state.meshFailed = true
            log('launcher attach failed')
            pcall(function() comp:K2_DestroyComponent(actor) end)
            return nil
        end
        state.comp = comp
        state.body = body
        log('launcher attached ' .. tostring(actor:GetFullName()))
        return comp
    end

    local function applyFraction(state, fraction, selected)
        local comp = ensureComponent(state)
        if not valid(comp) then return end
        local alpha = smooth(clamp01(fraction))
        local loc = {
            X = lerp(cfg.stowed.X, cfg.deployed.X, alpha),
            Y = lerp(cfg.stowed.Y, cfg.deployed.Y, alpha),
            Z = lerp(cfg.stowed.Z, cfg.deployed.Z, alpha),
        }
        local rot = {
            Pitch = lerp(cfg.stowedRotation.Pitch, cfg.deployedRotation.Pitch, alpha),
            Yaw = lerp(cfg.stowedRotation.Yaw, cfg.deployedRotation.Yaw, alpha) + (cfg.meshYawDeg or 0),
            Roll = lerp(cfg.stowedRotation.Roll, cfg.deployedRotation.Roll, alpha),
        }
        comp:K2_SetRelativeLocation(loc, false, {}, true)
        comp:K2_SetRelativeRotation(rot, false, {}, true)
        local scale = cfg.meshScale or 1
        comp:SetRelativeScale3D({ X = scale, Y = scale, Z = scale })
        local show = selected and fraction > 0.001
        -- Attach after launcher scale and pose are set. Repair first-show visibility once at deployment.
        if show and deps.mountRail and not valid(state.rail) and (not state.retryRail or os.clock()>=state.retryRail) then
            state.retryRail=os.clock()+1
            local ok,rail=pcall(deps.mountRail,state.actor,comp,FName('None'),{X=0,Y=0,Z=30},2)
            if ok and valid(rail) then
                state.rail=rail
                state.railReady=false
                log('rail attached')
            else log('rail failed '..tostring(rail)) end
        end
        if not show then state.railReady=false state.railShown=false end
        if show and valid(state.rail) and not state.railReady and (not state.railShown or fraction>=1) then
            state.railShown=true
            state.rail:SetHiddenInGame(false,false)
            state.rail:SetVisibility(true,false)
            state.railReady=fraction>=1
            if state.railReady then log('rail deployed') end
        end
        if state.visible ~= show then
            comp:SetVisibility(show, false)
            if valid(state.rail) then state.rail:SetVisibility(show,false) end
            state.visible = show
        end
    end

    local function ensureFireFx(state)
        if valid(state.fireComp) then return state.fireComp end
        local comp = state.comp
        if not valid(comp) then return nil end
        local cls = StaticFindObject('/Script/Niagara.NiagaraComponent')
        if not cls then return nil end
        local asset = deps.load(cfg.fireFx, true)
        if not valid(asset) then
            log('fire FX unavailable: ' .. tostring(cfg.fireFx))
            return nil
        end
        local identity = {
            Translation = { X = 0, Y = 0, Z = 0 },
            Rotation = { X = 0, Y = 0, Z = 0, W = 1 },
            Scale3D = { X = 1, Y = 1, Z = 1 },
        }
        local fx = state.actor:AddComponentByClass(cls, false, identity, false)
        if not valid(fx) then return nil end
        fx.bAutoActivate = false
        fx.bAutoDestroy = false
        fx:SetCollisionEnabled(0)
        fx:SetCastShadow(false)
        fx:SetVisibility(false, false)
        local attached = fx:K2_AttachToComponent(comp, FName('None'), 0, 0, 0, false)
        if attached == false then
            pcall(function() fx:K2_DestroyComponent(state.actor) end)
            return nil
        end
        fx:K2_SetRelativeLocation(cfg.muzzleOffsetCm, false, {}, true)
        fx:K2_SetRelativeRotation({ Pitch = 0, Yaw = 0, Roll = 0 }, false, {}, true)
        if cfg.fireFxScale and cfg.fireFxScale ~= 1.0 then
            fx:SetRelativeScale3D({ X = cfg.fireFxScale, Y = cfg.fireFxScale, Z = cfg.fireFxScale })
        end
        local assigned, reason = pcall(function() fx:SetAsset(asset, true) end)
        if not assigned then
            pcall(function() fx:K2_DestroyComponent(state.actor) end)
            log("Niagara muzzle asset assignment failed: " .. tostring(reason))
            return nil
        end
        state.fireComp = fx
        log('fire FX bound at muzzle: ' .. tostring(cfg.fireFx))
        return fx
    end

    local function playFireFx(state, now)
        local fx = ensureFireFx(state)
        if not valid(fx) then return end
        pcall(function() fx:DeactivateImmediate() end)
        fx:SetVisibility(true, false)
        fx:Activate(true)
        state.fxUntil = now + (cfg.fireFxSeconds or 0.22)
        return true
    end

    local api = {}

    function api.flash(actor, now)
        local state = stateFor(actor)
        return state and playFireFx(state, now)
    end

    function api.getMuzzleTransform(actor)
        local state = stateFor(actor)
        if not state then return nil end
        local comp = state.comp or ensureComponent(state)
        if not valid(comp) then return nil end
        local km = StaticFindObject('/Script/Engine.Default__KismetMathLibrary')
        local transform = comp:K2_GetComponentToWorld()
        if km then
            local offset = cfg.muzzleOffsetCm
            local world = km:TransformLocation(transform, offset)
            transform.Translation = world
        end
        return transform
    end

    function api.setLauncherFraction(actor, fraction)
        local state = stateFor(actor)
        if not state then return nil end
        state.fraction = clamp01(fraction)
        local selected = api.readSelected(actor)
        applyFraction(state, state.fraction, selected ~= nil and selected ~= false)
        return state.fraction
    end

    function api.readSelected(actor)
        local state = stateFor(actor)
        local selected = deps.readSelected(actor)
        if selected ~= nil then
            if state then state.lastSelected = selected end
            return selected
        end
        if state then return state.lastSelected end
    end

    function api.readLaunch(actor)
        local state = stateFor(actor)
        if not state then return nil end
        local now = nowFor(actor)
        local launch = deps.readLaunch(actor, state, now)
        return launch
    end

    function api.requestBay(actor, active)
        local state = stateFor(actor)
        if not state then return end
        if deps.requestBay then
            deps.requestBay(actor, active)
            state.bayRequested = active
        end
    end

    function api.readBayFraction(actor)
        if deps.readBayFraction then
            local ok, value = pcall(deps.readBayFraction, actor)
            if ok and type(value) == 'number' then return clamp01(value) end
        end
        return 0
    end

    function api.update(actor, dt)
        local state = stateFor(actor)
        if not state then return end
        dt = math.max(0, math.min(tonumber(dt) or 0.016, 0.25))
        local now = nowFor(actor)
        local selected = api.readSelected(actor)
        local isSelected = selected ~= nil and selected ~= false

        if isSelected then api.requestBay(actor, true) end

        local bay = api.readBayFraction(actor)
        local target = 0
        if isSelected and bay >= (cfg.doorOpenThreshold or 0.995) then
            target = 1
        end

        local previous = state.fraction
        if target > state.fraction then
            state.fraction = clamp01(state.fraction + dt / (cfg.deploySeconds or 0.45))
        elseif target < state.fraction then
            state.fraction = clamp01(state.fraction - dt / (cfg.retractSeconds or 0.38))
        end

        if selected ~= nil then state.lastSelected = selected end
        applyFraction(state, state.fraction, isSelected)

        if state.fraction == 1 and previous < 1 then
            log(string.format('deployed selected=%s', tostring(selected)))
        elseif state.fraction == 0 and previous > 0 then
            log(string.format('stowed selected=%s bay=%.3f', tostring(selected), bay))
        end

        -- 未选中且已收妥：保持请求到收妥，然后释放共享舱门。
        if not isSelected and state.fraction == 0 then
            if state.bayRequested then
                if state.releaseAt == nil then state.releaseAt = now + (cfg.doorCloseDelay or 0.0) end
                if now >= state.releaseAt then
                    api.requestBay(actor, false)
                    state.releaseAt = nil
                end
            end
            if state.visible then
                if valid(state.rail) then state.rail:SetVisibility(false,false) end
                if valid(state.comp) then state.comp:SetVisibility(false, false) end
                state.visible = false
            end
        else
            state.releaseAt = nil
        end

        -- 发射事件：以原生确认事件为准；弹量差仅补触发。
        local launch = not cfg.externalFireFx and api.readLaunch(actor)
        if launch and launch.serial ~= state.lastLaunchSerial then
            state.lastLaunchSerial = launch.serial
            if isSelected then
                playFireFx(state, now)
                log(string.format('launch serial=%d source=%s fraction=%.3f', launch.serial, tostring(launch.source), state.fraction))
            else
                log(string.format('launch ignored before deploy serial=%d source=%s', launch.serial, tostring(launch.source)))
            end
        end
        if valid(state.fireComp) and state.fxUntil > 0 and now >= state.fxUntil then
            pcall(function() state.fireComp:Deactivate() end)
            pcall(function() state.fireComp:SetVisibility(false, false) end)
            state.fxUntil = 0
        end
    end

    function api.detach(actor, id, retired)
        local key = id or addr(actor)
        local state = key and states[key] or nil
        if not state then return end
        if retired then states[key]=nil return end
        if state.bayRequested and deps.requestBay then pcall(deps.requestBay, actor, false) end
        if valid(state.rail) then pcall(function() state.rail:K2_DestroyComponent(actor) end) end
        if valid(state.fireComp) then pcall(function() state.fireComp:K2_DestroyComponent(actor) end) end
        if valid(state.comp) then pcall(function() state.comp:K2_DestroyComponent(actor) end) end
        states[key] = nil
        log('detached ' .. tostring(key))
    end

    function api.states()
        return states
    end

    return api
end

return M
