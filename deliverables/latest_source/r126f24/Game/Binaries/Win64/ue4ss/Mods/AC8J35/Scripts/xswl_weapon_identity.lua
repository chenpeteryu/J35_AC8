return function(load, valid)
    local registered = false

    return function()
        local class = load("/Game/Mods/AC8J35/Weapons/BP_XSWL", true)
        local defaults = class:GetCDO()
        assert(valid(defaults) and defaults:GetClass():GetFName():ToString()=="BP_XSWL_C",
            "private XSWL defaults unavailable")
        local before = defaults:GetWeaponID()
        if before==114 then return "private XSWL GetWeaponID=114" end
        assert(before==2, "unexpected XSWL inherited ID " .. tostring(before))
        if not registered then
            RegisterCustomProperty({
                Name="AC8J35XswlNativeWeaponId",
                Type=PropertyTypes.ByteProperty,
                BelongsToClass="/Script/Live.LiveWeaponBase",
                OffsetInternal=0x2b1,
            })
            registered = true
        end
        assert(defaults.AC8J35XswlNativeWeaponId==before, "XSWL ID offset disagrees with native getter")
        defaults.AC8J35XswlNativeWeaponId=114
        assert(defaults:GetWeaponID()==114, "XSWL native ID override did not read back")
        return "private XSWL GetWeaponID=114"
    end
end
