from pathlib import Path
P=Path(__file__).parent/'Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts'
f=P/'bay_visuals.lua'
t=f.read_text()
i=t.index('    local left');j=t.index('    local openTime')
t=t[:i]+t[j:]
i=t.index('    local function rackMoved');j=t.index('    local function update(state)')
t=t[:i]+'''    local function selected(a)
        local av=a.PlayerWeaponActivator
        if not valid(av) or not valid(av.EquippedWeapons) then return end
        local slot=tonumber(av.XSWLSelectedWeaponSlotV1)
        local configs=av.EquippedWeapons.Configs
        if not slot or slot<0 or slot>2 or slot+2>configs:GetArrayNum() then return end
        local cdo=configs[slot+2].WeaponClassDefaultObject
        if valid(cdo) then return cdo:GetClass():GetFName():ToString() end
    end
    local function press(context)
        local a=context:get()
        if not live(a) then return end
        local s=states[a:GetAddress()]
        if not s or not s.player or not a:IsPlayerControlled() or not a:IsLocallyControlled()
            or not valid(s.door) or not s.body:IsVisible() or s.body.bHiddenInGame
            or a:IsOnGround() or selected(a)~="BP_PL10_C" then return end
        -- Commit open pose before native fire; do not synthesize or replay input.
        s.door:SetPosition(s.duration,false)
        s.fraction=1
        s.keepOpenUntil=a:GetGameTimeSinceCreation()+0.48
        print("[F39 bay] PL10 press\\n")
    end
    local ok,why=pcall(RegisterHook,"/Script/Live.LivePlayerPlane:OnWeaponFireMissilePressed",
        function(context)
            local success,err=pcall(press,context)
            if not success then print("[F39 bay] "..tostring(err).."\\n") end
        end)
    if not ok then print("[F39 bay] hook failed "..tostring(why).."\\n") end

'''+t[j:]
i=t.index('        if not state.player');j=t.index('        local fraction = state.fraction')
t=t[:i]+'''        local a=state.actor
        local now=a:GetGameTimeSinceCreation()
        local dt=math.max(0,math.min(now-(state.previousTime or now-0.025),0.1))
        state.previousTime=now
        local active=state.player and state.body:IsVisible() and not state.body.bHiddenInGame
            and a:IsPlayerControlled() and a:IsLocallyControlled() and not a:IsOnGround()
        local weapon=active and selected(a)
        if weapon~="BP_PL10_C" then state.keepOpenUntil=-math.huge end
        if not active or weapon=="BP_AESM_C" then
            if state.fraction~=0 then state.door:SetPosition(0,false) end
            state.fraction=0
            state.xswlRequested,state.nukeRequested=false,false
            return
        end
        local opening=(weapon=="BP_XSWL_C" and state.xswlRequested)
            or (weapon=="BP_NUKE_C" and state.nukeRequested)
            or (weapon=="BP_PL10_C" and now<state.keepOpenUntil)
'''+t[j:]
i=t.index('    local function checkBombs');j=t.index('        for id, state in pairs(states)',i)
t=t[:i]+'''    LoopInGameThreadWithDelay(25, function()
'''+t[j:]
t=t.replace('    local seenBombs = {}\n','').replace(', bombClearTime = 0.14, 0.18, 0.30','= 0.14, 0.18').replace('rack = false, keepOpenUntil = -math.huge, specialUntil = -math.huge, ammo = {}','keepOpenUntil = -math.huge').replace('observed native rack/release signals','selected SP requests and PL10 input')
f.write_text(t,encoding='utf8')
f=P/'main.lua';t=f.read_text().replace('entry.origin=nil','entry.origin=nil\n        entry.holdExpired=nil').replace('    if not entry.savedRate and now-o.t','''    if entry.savedRate and (now-o.t>180 or math.abs(p.Z-o.z)>300) then
        if a.CustomTimeDilation==entry.heldRate then a.CustomTimeDilation=entry.savedRate end
        entry.savedRate,entry.holdExpired=nil,true
    end
    if not entry.holdExpired and not entry.savedRate and now-o.t''')
f.write_text(t,encoding='utf8')
