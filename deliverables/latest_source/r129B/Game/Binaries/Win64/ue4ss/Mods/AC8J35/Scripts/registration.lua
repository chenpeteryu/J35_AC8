-- Data registration for the locally inspected AC8 build. The rows come from cooked J-35 tables.
local root = "/Game/Mods/AC8J35/"
local planeID, skinID, unlockID = 935010, 93501001, 1393510
local planeName, shortName = "J350001_j35", "j35"
local reward = "Id:" .. planeName .. ",Mode:Campaign"
local weapons = {[116] = "aesm", [114] = "xswl"}
local weaponOrder = {114, 116, 115}
local entries = {
    {name="DT_LiveAircraft", dir="Player/", key="J35935010", id=planeID, idField="PlaneID",
     text=planeName, textField="PlaneStringID", cache="PlaneDataMap_", composite="CDT_LiveAircraft"},
    {name="DT_Skin", dir="Information/", key="I_EM_J3593501001", id=skinID, idField="SkinID",
     text=shortName, textField="PlaneStringID", cache="SkinDataMap_", composite="CDT_Skin"},
    {name="DT_LivePartsSlotSettings", dir="Information/", key="J35935010", id=planeID, idField="PlaneID",
     cache="PartsSlotMap_"},
    {name="DT_HangarAircraft", dir="Hangar/", key=planeName, composite="CDT_HangarAircraft"},
    {name="DT_LiveMenuAircraftTreeExNodeDataTable", dir="UI/Menu/HangerMenu/AircraftTree/",
     key="NewRow_AC8J35", id=planeID, idField="ReferenceId"},
    {name="DT_WingmanAircraft", dir="AI/DataInstance/", key="935010", composite="CDT_WingmanAircraft"},
}
local sceneTables = {
    {"Character/", "PilotCharacterAnimation", "su57", shortName},
    {"DFM/", "DFMCameraOffset", "PP0021_su57", planeName},
    {"Hangar/", "HangarCharacterLayoutForPlayer", "PP0021_su57", planeName},
    {"Hangar/", "HangarCharacterLayoutForWingman", "PP0021_su57", planeName},
    {"Hangar/", "HangarCharacterLayoutForWingman_Hangar001", "PP0021_su57", planeName},
    {"Hangar/", "HangarCharacterLayoutForWingman_Hangar002", "PP0021_su57", planeName},
    {"Hangar/", "HangarCharacterLayoutForWingman_Hangar003", "PP0021_su57", planeName},
}

local function asText(value)
    if type(value) == "string" then return value end
    return value:ToString()
end

local function check(row, entry)
    assert(row, "missing row " .. entry.key)
    if entry.idField then assert(row[entry.idField] == entry.id, "wrong numeric identity " .. entry.key) end
    if entry.textField then assert(asText(row[entry.textField]) == entry.text, "wrong string identity " .. entry.key) end
end

local function sameParts(left, right)
    for _, field in ipairs({"BodySlotNum", "ArmsSlotNum", "MiscSlotNum"}) do
        assert(left[field] == right[field], "parts cache conflict " .. field)
    end
end

local function planTarget(plan, owned, target, path, source, entry)
    assert(source.RowStruct:GetAddress() == target.RowStruct:GetAddress(), "row schema differs " .. path)
    local inserted = owned[path] == target:GetAddress()
    if target:FindRow(entry.key) then
        assert(inserted, "row key already in use " .. path .. "/" .. entry.key)
        check(target:FindRow(entry.key), entry)
    end
    if entry.idField then
        target:ForEachRow(function(key, row)
            if row[entry.idField] == entry.id
                or (entry.textField == "PlaneStringID" and entry.cache == "PlaneDataMap_"
                    and asText(row[entry.textField]):lower() == entry.text:lower()) then
                assert(inserted and asText(key) == entry.key, "identity already in use " .. path)
            end
        end)
    end
    plan[#plan + 1] = {target=target, path=path, source=source, entry=entry}
end

local function grantCampaignEquipment(save, xswlReady, nukeReady)
    local common = save.CommonSaveData
    local fleet = common.OwnedAircrafts
    if not fleet:Contains(planeID) then return false end
    local aircraft
    local records = save.CampaignSaveData.AircraftTypeRecords
    for index = 1, records:GetArrayNum() do
        local record = records[index]
        if record.PlaneID == planeID then
            assert(not aircraft, "multiple J-35 campaign ownership records")
            aircraft = record
        end
    end
    if not aircraft then return false end
    local current = fleet:Find(planeID)
    if type(current) ~= "number" then current = current:get() end
    local fleetChanged = current == 1 or current == 2 or current == 3
    if fleetChanged then
        fleet:Add(planeID, 4)
        local updated = fleet:Find(planeID)
        if type(updated) ~= "number" then updated = updated:get() end
        assert(updated == 4, "J-35 fleet grant readback failed")
    end
    local migrated = false
    if nukeReady then
        local function replaceXsdb(slots)
            for index = 1, slots:GetArrayNum() do
                if slots[index] == 31 then
                    slots[index] = 115
                    migrated = true
                end
            end
        end
        for index = 1, aircraft.PilotData:GetArrayNum() do
            replaceXsdb(aircraft.PilotData[index].SpWeaponIDs)
        end
        local sets = save.CampaignSaveData.AircraftSets
        for index = 1, sets:GetArrayNum() do
            if sets[index].PlaneID == planeID then replaceXsdb(sets[index].SpWeaponIDs) end
        end
    end
    local owned, present = aircraft.OwnedWeapons, {}
    for index = 1, owned:GetArrayNum() do present[owned[index]] = true end
    local changed = migrated
    for _, id in ipairs(weaponOrder) do
        if not present[id] and (id ~= 114 or xswlReady) and (id ~= 115 or nukeReady) then
            local index = owned:GetArrayNum() + 1
            owned[index] = id
            assert(owned[index] == id, "J-35 weapon ownership readback failed")
            changed = true
        end
    end
    return changed, fleetChanged
end

return function(load)
    local owned, rewardSlot, rewardAddress = {}, nil, nil

    return function(manager)
        -- The stock rows must already be present in this instance's information cache.
        for id, weapon in pairs(weapons) do
            if not manager.WeaponDataMap_:Contains(id) then return false, ("waiting for weapon cache id=%d (%s)"):format(id, weapon) end
            assert(asText(manager.WeaponDataMap_:Find(id):get().WeaponStringID):lower() == weapon,
                   "stock weapon identity mismatch " .. weapon)
        end

        local rewards = load("/Game/Unlock/DA_Unlock_AircraftTree")
        local list, plan, caches = rewards.ConfigurationEntryList, {}, {}
        local existingReward
        for i = 1, list:GetArrayNum() do
            local entry = list[i]
            if entry.ID == unlockID then
                assert(rewardAddress == rewards:GetAddress() and rewardSlot == i,
                       "unlock ID already in use")
                existingReward = entry
            end
            for j = 1, entry.ActionEntryList:GetArrayNum() do
                local parameters = asText(entry.ActionEntryList[j].Parameters)
                if entry.ActionEntryList[j].ActionType == 6 and
                    parameters:lower():find(("Id:" .. planeName):lower(), 1, true) then
                    assert(entry.ID == unlockID and existingReward, "aircraft reward already in use")
                end
            end
        end

        for _, entry in ipairs(entries) do
            local source = load(root .. "Registration/" .. entry.name)
            local row = source:FindRow(entry.key)
            if not row then
                local actual = {}
                source:ForEachRow(function(key)
                    actual[#actual + 1] = asText(key)
                end)
                error(entry.name .. " expected row " .. entry.key .. "; loaded keys: "
                    .. (#actual == 0 and "(none)" or table.concat(actual, ", ")))
            end
            check(row, entry)
            if entry.name=="DT_LiveAircraft" then
                row.bIsCarrierBasedPlane=true
                assert(row.bIsCarrierBasedPlane,"J35 carrier flag unavailable")
            end
            local directory = "/Game/Datatables/" .. entry.dir
            local path = directory .. entry.name
            local target = load(path)
            planTarget(plan, owned, target, path, source, entry)
            if entry.composite then
                local compositePath = directory .. entry.composite
                planTarget(plan, owned, load(compositePath), compositePath, source, entry)
            end
            if entry.cache then
                local cache = manager[entry.cache]
                if cache:Contains(entry.id) then
                    assert(owned[path] == target:GetAddress(), "preexisting cache identity " .. entry.cache)
                    local current = cache:Find(entry.id):get()
                    check(current, entry)
                    if entry.cache == "PartsSlotMap_" then sameParts(current, row) end
                end
                caches[#caches + 1] = {cache=cache, target=target, entry=entry}
            end
        end

        for _, definition in ipairs(sceneTables) do
            local directory, name, donor, key = table.unpack(definition)
            for _, prefix in ipairs({"DT_", "CDT_"}) do
                local path = "/Game/Datatables/" .. directory .. prefix .. name
                local target = load(path)
                assert(target:FindRow(donor), "missing Su-57 scene row " .. path)
                planTarget(plan, owned, target, path, target, {key=key, donor=donor})
            end
        end

        -- Perform table writes only after the full plan is validated. Rewards are last.
        for _, step in ipairs(plan) do
            local entry = step.entry
            if not step.target:FindRow(entry.key) then
                step.target:AddRow(entry.key, step.source:FindRow(entry.donor or entry.key))
                if step.target:FindRow(entry.key) then owned[step.path] = step.target:GetAddress() end
            end
            check(step.target:FindRow(entry.key), entry)
        end
        for _, step in ipairs(caches) do
            local entry = step.entry
            if not step.cache:Contains(entry.id) then
                step.cache:Add(entry.id, step.target:FindRow(entry.key))
            end
            local registeredRow=step.cache:Find(entry.id):get()
            check(registeredRow, entry)
            if entry.name=="DT_LiveAircraft" then
                if not registeredRow.bIsCarrierBasedPlane then registeredRow.bIsCarrierBasedPlane=true end
                assert(registeredRow.bIsCarrierBasedPlane,"carrier cache readback failed")
            end
        end
        if not existingReward then
            local nextSlot = list:GetArrayNum() + 1
            list[nextSlot] = {ID=unlockID, Meta=""}
            existingReward = list[nextSlot]
            assert(existingReward.ID == unlockID, "unlock row insertion failed")
            rewardSlot, rewardAddress = nextSlot, rewards:GetAddress()
        end
        local conditions, actions = existingReward.ConditionEntryList, existingReward.ActionEntryList
        if conditions:GetArrayNum() == 0 then conditions[1] = {ConditionType=1, Parameters=""} end
        if actions:GetArrayNum() == 0 then actions[1] = {ActionType=6, Parameters=reward} end
        assert(conditions:GetArrayNum() == 1 and conditions[1].ConditionType == 1 and
               actions:GetArrayNum() == 1 and actions[1].ActionType == 6 and
               asText(actions[1].Parameters) == reward, "unlock readback failed")

        return true, "aircraft, menu caches and campaign reward registered"
    end, grantCampaignEquipment
end
