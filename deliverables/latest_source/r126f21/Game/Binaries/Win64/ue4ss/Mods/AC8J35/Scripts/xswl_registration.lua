-- Register the J-35 XSWL identity using the stock EML weapon row.
local M = {}

local DEFAULTS = {
    weaponId = 114,
    enumName = 'WID_xswl',
    rowKey = 'XSWL',
    weaponStringId = 'xswl',
    sourceTablePath = '/Game/Mods/AC8J35/Registration/DT_XSWL.DT_XSWL',
    tablePath = '/Game/Datatables/Information/DT_LiveWeapon.DT_LiveWeapon',
    aircraftId = 935010,
    replacingWeaponId = 10, -- 原 EML：XSWL 接管 J-35 的第 3 个专武槽
    displayName = 'XSWL',
    shortName = 'XSWL',
    description = 'Xeno electromagnetic Shockwave Weapon Laser. A bay-mounted emitter fires concentrated electromagnetic pulses at a single air or ground target.',
    hangarType = 'HangarWeaponType_Name_Other',
    displayFields = {
        { 'WeaponName', 'XSWL' },
        { 'WeaponNameString', 'XSWL' },
        { 'WeaponDisplayName', 'XSWL' },
        { 'WeaponShortName', 'XSWL' },
        { 'WeaponShortNameString', 'XSWL' },
        { 'WeaponExplanation', 'Xeno electromagnetic Shockwave Weapon Laser. A bay-mounted emitter fires concentrated electromagnetic pulses at a single air or ground target.' },
        { 'WeaponDescription', 'Xeno electromagnetic Shockwave Weapon Laser. A bay-mounted emitter fires concentrated electromagnetic pulses at a single air or ground target.' },
        { 'HangarWeaponTypeName', 'HangarWeaponType_Name_Other' },
    },
    logPrefix = '[AC8XSWL reg]',
}

local function merge(base, over)
    local out = {}
    for k, v in pairs(base) do out[k] = v end
    for k, v in pairs(over or {}) do out[k] = v end
    return out
end

local function valid(o)
    return o ~= nil and o:IsValid()
end

local function asText(value)
    return type(value) == "string" and value or value:ToString()
end

function M.create(options)
    local cfg = merge(DEFAULTS, options)
    local installedManager
    local rowsInstalled = false
    local enumInstalled = false
    local gameInstanceRef = nil
    local lastManagerAddress = nil
    local errors = {}

    local function log(message)
        if cfg.logPrefix then
            local text = cfg.logPrefix .. ' ' .. tostring(message)
            if cfg.log then cfg.log(text) else print(text .. '\n') end
        end
    end

    local function warn(message)
        if not errors[tostring(message)] then
            errors[tostring(message)] = true
            log('WARN ' .. tostring(message))
        end
    end

    -- 1) 武器枚举：在 WID_MAX 之前插入具名项，保持所有原版数值不变。
    local function installEnum()
        if enumInstalled then return true end
        local enum = StaticFindObject('/Script/Live.ELiveWeaponID')
        if not enum or not enum:IsValid() then
            warn('ELiveWeaponID unavailable')
            return false
        end
        local count = 0
        local maximumValue, maximumName = nil, nil
        enum:ForEachName(function(name, value)
            count = count + 1
            if name:ToString() == 'ELiveWeaponID::WID_MAX' then
                maximumValue, maximumName = value, name:ToString()
            end
        end)
        if maximumValue == nil then
            warn('WID_MAX missing')
            return false
        end
        local existing = enum:GetNameByValue(cfg.weaponId):ToString()
        local wanted = 'ELiveWeaponID::' .. cfg.enumName
        if existing ~= 'None' and existing ~= '' then
            if existing ~= wanted then
                warn('weapon enum ID conflict: ' .. existing)
                return false
            end
            enumInstalled = true
            return true
        end
        local lastIndex, lastValue = enum:GetEnumNameByIndex(count - 1)
        if lastValue ~= maximumValue or lastIndex:ToString() ~= maximumName then
            warn('WID_MAX is not the final enum entry')
            return false
        end
        enum:InsertIntoNames(wanted, cfg.weaponId, count - 1, false)
        if enum:GetNameByValue(cfg.weaponId):ToString() ~= wanted then
            warn('weapon enum registration failed')
            return false
        end
        enumInstalled = true
        log(string.format('enum %s = %d installed before WID_MAX(%d)', cfg.enumName, cfg.weaponId, maximumValue))
        return true
    end

    local function loadAsset(path, optional)
        local ks = StaticFindObject('/Script/Engine.Default__KismetSystemLibrary')
        if not ks then return nil end
        local ok, obj = pcall(function()
            local soft = ks:Conv_SoftObjPathToSoftObjRef(ks:MakeSoftObjectPath(path))
            local a = ks:Conv_SoftObjectReferenceToObject(soft)
            if a == nil or not a:IsValid() then a = ks:LoadAsset_Blocking(soft) end
            return a
        end)
        if not ok or obj == nil or not obj:IsValid() then
            if optional then return nil end
            warn('missing asset ' .. tostring(path))
            return nil
        end
        if obj:GetClass():GetFName():ToString() ~= 'DataTable' then
            warn('weapon table resolved to ' .. obj:GetFullName())
            return nil
        end
        return obj
    end

    local function matches(row)
        return row and tonumber(row.WeaponID) == cfg.weaponId and asText(row.WeaponStringID) == cfg.weaponStringId
    end

    local function installRows()
        if rowsInstalled then return true end
        local source = loadAsset(cfg.sourceTablePath)
        local target = loadAsset(cfg.tablePath)
        if not source or not target then return false end
        assert(source.RowStruct:GetAddress() == target.RowStruct:GetAddress(), "XSWL weapon table schema mismatch")
        local sourceRow = source:FindRow(cfg.rowKey)
        assert(matches(sourceRow), "XSWL cooked row identity mismatch")
        if not target:FindRow(cfg.rowKey) then
            log("copying cooked " .. cfg.rowKey .. " row to stock weapon table")
            target:AddRow(cfg.rowKey, sourceRow)
        end
        assert(matches(target:FindRow(cfg.rowKey)), "XSWL destination row identity mismatch")
        rowsInstalled = true
        log("cooked " .. cfg.rowKey .. " row registered")
        return true
    end

    local function installCache(manager)
        if not valid(manager) then return false end
        local cache = manager.WeaponDataMap_
        if not cache then return false end
        if cache:Contains(cfg.weaponId) then return matches(cache:Find(cfg.weaponId):get()) end
        local target = loadAsset(cfg.tablePath)
        local row = target and target:FindRow(cfg.rowKey) or nil
        if not row then
            warn('cannot add XSWL to WeaponDataMap_ without row')
            return false
        end
        cache:Add(cfg.weaponId, row)
        if not cache:Contains(cfg.weaponId) then
            warn('WeaponDataMap_ add failed')
            return false
        end
        log('WeaponDataMap_ cache registered id=' .. cfg.weaponId)
        return true
    end

    local api = {}

    function api.validateId(id)
        return type(id) == 'number' and id >= 0 and id <= 255 and id == math.floor(id)
    end

    function api.install(gameInstance)
        if not api.validateId(cfg.weaponId) then
            warn(string.format('weapon ID %s is not representable in AC8 (0..255); refusing to register',
                tostring(cfg.weaponId)))
            return false
        end
        local enumOk = installEnum()
        local manager = nil
        if gameInstance and gameInstance:IsValid() then
            gameInstanceRef = gameInstance
            manager = gameInstance.InformationManager_
        end
        if not installRows() then return false end
        if not valid(manager) or not installCache(manager) then return false end
        local address = manager:GetAddress()
        if enumOk and installedManager ~= address then
            installedManager = address
            log(string.format('installed id=%d enum=%s rows=%s cache=%s',
                cfg.weaponId, tostring(enumOk), tostring(rowsInstalled),
                tostring(valid(manager))))
        end
        return enumOk and rowsInstalled
    end

    function api.installRows(manager)
        if not api.validateId(cfg.weaponId) then
            warn(string.format('weapon ID %s is not representable in AC8 (0..255)', tostring(cfg.weaponId)))
            return false
        end
        if not installRows() then return false end
        if manager then installCache(manager) end
        return true
    end

    return api
end

return M
