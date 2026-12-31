local source = debug.getinfo(1, "S").source
assert(source:sub(1, 1) == "@", "Cannot resolve AC8J35 Scripts directory")
local directory = assert(source:sub(2):gsub("\\", "/"):match("^(.*/)"))
local createRegistrar = dofile(directory .. "registration.lua")
local enginePath, retained, anchor, previousMessage
local assets, appliedManagers = {}, {}

local function valid(object)
    return object and object:IsValid()
end

local function load(package, class)
    local name = package:match("[^/]+$")
    local path = package .. "." .. name .. (class and "_C" or "")
    local cached = assets[path]
    if valid(cached) then return cached end
    local library = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
    assert(valid(library), "waiting for Kismet asset loader")
    local reference = library:Conv_SoftObjPathToSoftObjRef(library:MakeSoftObjectPath(path))
    local object = library:Conv_SoftObjectReferenceToObject(reference)
    if not valid(object) then object = library:LoadAsset_Blocking(reference) end
    assert(valid(object), "asset unavailable: " .. package)
    if not valid(anchor) then
        local class = StaticFindObject("/Script/Engine.ObjectReferencer")
        anchor = StaticConstructObject(class, object, FName("AC8J35RegistrationRefs"), 0x40, 0x40000000)
        assert(valid(anchor), "reference holder unavailable")
    end
    retained = anchor.ReferencedObjects
    retained[retained:GetArrayNum() + 1] = object
    assets[path] = object
    return object
end

local register, grantCampaignEquipment = createRegistrar(load)
local function livePlane(actor)
    if not valid(actor) then return false end
    local ok,dying=pcall(function() return actor:IsActorBeingDestroyed() end)
    return ok and not dying
end
local mountsPaused=false
local useHinges=false
local attachHinges=useHinges and dofile(directory.."hinge_surfaces.lua")(directory,load,valid,livePlane)
print("[F43] control="..(useHinges and "hinges" or "native").."\n")
-- Preserve the socket animation, visibility signal and attached payload.
local updateRails,maskStore,mountRail=dofile(directory .. "sp_rails.lua")(load,valid)
local function configureRack(a,s)
    local n=a.SWP4
    if not valid(n) then return "absent" end
    local mesh=n.SkeletalMesh
    if not valid(mesh) then return "unloaded" end
    local name=mesh:GetFName():ToString()
    if name~="SK_PP0021_su57_SWP4" then return name end
    local id=n:GetAddress()
    if s.rackId~=id then
        n:SetRenderInMainPass(false)
        n:SetRenderInDepthPass(false)
        n:SetCastShadow(false)
        n:SetCastHiddenShadow(false)
        n:SetVisibleInRayTracing(false)
        n:SetAffectDistanceFieldLighting(false)
        s.rackId=id
        print("[J35RACK] render disabled "..a:GetFullName().." "..name.."\n")
    end
    return name.." visible="..tostring(n:IsVisible()).." hidden="..tostring(n.bHiddenInGame)
end
local function onPlaneChange(a,s,raw,phase,visible)
    local ok,rack=pcall(configureRack,a,s)
    print(("[J35STATE] %s controlled=%s ground=%s visible=%s raw=%.3f phase=%.3f swp4=%s%s\n")
        :format(a:GetFullName(),tostring(s.player),tostring(s.ground),tostring(visible),raw,phase,
            ok and "" or "error ",tostring(rack)))
end
local function flightVisible(actor)
    local b=actor.PlaneBodyMesh
    return valid(b) and b:IsVisible() and not b.bHiddenInGame
end
local watchGear = dofile(directory .. "gear_motion.lua")(load, valid, livePlane, onPlaneChange)
local primeHud
local guardScene
local canopyPackage = "/Game/Vehicles/Aircraft/PP/PP0021_su57/Materials/Common/MI_PP0021_su57_Canopy1"
local watchCanopy = dofile(directory .. "canopy_motion.lua")(load,valid,nil,livePlane,canopyPackage)
local cachedEngine
local function currentEngine()
    if not valid(cachedEngine) and enginePath then cachedEngine=StaticFindObject(enginePath) end
    return cachedEngine
end
local fleet=dofile(directory.."aircraft_registry.lua")(valid,livePlane,currentEngine,function(actor)
    watchCanopy(actor)
    if primeHud then pcall(primeHud,actor) end
    if guardScene then pcall(guardScene,actor) end
    watchGear(actor)
end)
local bayModule = loadfile(directory .. "bay_visuals.lua")
local watchBay, bayControl
if bayModule then watchBay, bayControl = bayModule()(load, valid, livePlane) end
local nukeRuntime
if bayControl then nukeRuntime = dofile(directory .. "nuke_runtime.lua")(directory, load, valid, bayControl) end
local weaponRegistration = dofile(directory .. "xswl_registration.lua")
local xswlRegistrar = weaponRegistration.create()
local nukeRegistrar = weaponRegistration.create({
    weaponId = 115,
    enumName = "WID_nuke",
    rowKey = "NUKE",
    weaponStringId = "nuke",
    sourceTablePath = "/Game/Mods/AC8J35/Registration/DT_NUKE.DT_NUKE",
    logPrefix = "[AC8J35 NUKE]",
})
local aesmRegistrar = weaponRegistration.create({
    weaponId = 116,
    enumName = "WID_aesm",
    rowKey = "AESM",
    weaponStringId = "aesm",
    sourceTablePath = "/Game/Mods/AESM/Registration/DT_AESM.DT_AESM",
    logPrefix = "[AC8J35 AESM]",
})
local previousAesmError
local previousNukeError
local updatePl10Mount = dofile(directory .. "pl10_mount_visuals.lua")(load, valid)
local updateSpecialMounts = dofile(directory .. "special_mount_visuals.lua")(
    valid, dofile(directory .. "nuke_config.lua").weapon.mountedMeshScale, mountRail)
local updateHangarMounts = dofile(directory .. "hangar_mount_visuals.lua")(load, valid)
-- This component is the aircraft's auxiliary rack renderable, independent of
-- the weapon components and the hangar dolly. Do not propagate to children.
local function hideAuxiliaryRack(actor)
    -- Only suppress the two spare render components on J35 actors.
    -- Do not propagate into the active SWP slots or display trolley.
    for _, key in ipairs({"RackMesh", "PylonsMesh"}) do
        local ok, rack = pcall(function() return actor[key] end)
        local meshOk, mesh = pcall(function() return rack.StaticMesh end)
        local dolly = meshOk and valid(mesh) and mesh:GetFName():ToString():lower():find("dolly",1,true)
        if ok and not dolly and valid(rack) and rack:IsVisible() then
            rack:SetVisibility(false, false)
            print("[AC8J35 auxiliary rack] " .. rack:GetFullName() .. "\n")
        end
    end
end
local lastPl10Status
local pl10PerformanceTargets = {}
local function configurePl10()
    local class = load("/Game/Mods/PL10/Weapons/BP_PL10", true)
    local cdo = class:GetCDO()
    assert(valid(cdo), "PL10 defaults unavailable")
    local tuning = {
        {"MaxLoadedCount", 4},
        {"bShouldTreatAsOneWeapon", false},
        {"LockonRange", 500000},
        {"HomingForesightAmount", 0.85},
        {"bShouldDetonateOnMiss", true},
        {"ExplosionRadius", 5000},
        {"AreaOfEffectDamage", 30},
    }
    -- Cache the original private CDO values so retries cannot multiply them again.
    local address = cdo:GetAddress()
    local targets = pl10PerformanceTargets[address]
    if not targets then
        targets = {}
        pl10PerformanceTargets[address] = targets
    end
    local unresolved = {}
    for _, field in ipairs({"InitialSpeed", "SpeedMaximum", "Acceleration", "MaxRotationAngle"}) do
        local ok, current = pcall(function() return cdo[field] end)
        if ok and type(current) == "number" and current >= 0 and current < math.huge then
            if targets[field] == nil then targets[field] = current * 2 end
            tuning[#tuning + 1] = {field, targets[field]}
        else
            unresolved[#unresolved + 1] = field
        end
    end
    for _, value in ipairs(tuning) do
        local field, wanted = value[1], value[2]
        local ok, matched = pcall(function()
            local previous = cdo[field]
            if previous == nil then return false end
            if previous ~= wanted then cdo[field] = wanted end
            local actual = cdo[field]
            return actual == wanted or (type(actual) == "number" and type(wanted) == "number"
                and math.abs(actual - wanted) < 0.0001)
        end)
        if not ok or not matched then unresolved[#unresolved + 1] = field end
    end
    return #unresolved == 0 and "private class parameters verified (PL10 speed and turn rate x2)"
        or "unverified parameters: " .. table.concat(unresolved, ", ")
end
local xswl = dofile(directory .. "xswl_launcher.lua").create({
    config = dofile(directory .. "xswl_config.lua"),
    deps = {mountRail=mountRail, requestBay = bayControl.request, readBayFraction = bayControl.fraction},
})
local xswlSingleSeeker = dofile(directory .. "xswl_single_seeker.lua")(load, valid, function(text)
    print("[AC8XSWL seeker] " .. text .. "\n")
end)
local xswlMissile = dofile(directory .. "xswl_missile_tuning.lua")(valid, function(text)
    print("[AC8XSWL missile] " .. text .. "\n")
end)
local xswlVisuals = dofile(directory .. "xswl_launch_visuals.lua")(load, valid, xswl, function(text)
    print("[AC8XSWL visuals] " .. text .. "\n")
end)
local xswlActors = {}
local previousXswlError
local configureXswlIdentity = dofile(directory .. "xswl_weapon_identity.lua")(load, valid)
local previousXswlIdentityStatus

local readyCounts={BP_PL10_C=4,BP_NUKE_C=1,BP_XSWL_C=1}
local reportedReady={}
local function readyPolicy(cdo)
    local name=cdo:GetClass():GetFName():ToString()
    local wanted=readyCounts[name]
    if not wanted then return end
    local grouped=wanted==1
    if cdo.MaxLoadedCount~=wanted or cdo.bShouldTreatAsOneWeapon~=grouped then
        cdo.MaxLoadedCount=wanted
        cdo.bShouldTreatAsOneWeapon=grouped
    end
    assert(cdo.MaxLoadedCount==wanted and cdo.bShouldTreatAsOneWeapon==grouped,name)
    if not reportedReady[name] then
        reportedReady[name]=true
        print(("[J35 ready] %s MaxLoadedCount=%d\n"):format(name,cdo.MaxLoadedCount))
    end
end
local xswlHudPropertyReady
local function updateWeaponHud(activator, configs)
    if not xswlHudPropertyReady then
        RegisterCustomProperty({
            Name = "AC8J35CachedWeaponNames",
            Type = PropertyTypes.ArrayProperty,
            BelongsToClass = "/Script/Live.LivePlayerWeaponActivator",
            OffsetInternal = 0x480,
            ArrayProperty = {Type = PropertyTypes.StrProperty},
        })
        xswlHudPropertyReady = true
    end
    local names = activator.AC8J35CachedWeaponNames
    local count = names:GetArrayNum()
    if count < 2 or count > 6 or count ~= configs:GetArrayNum() then return end
    local ready=true
    for index = 1, count do
        local cdo = configs[index].WeaponClassDefaultObject
        if valid(cdo) then
            local ok,err=pcall(readyPolicy,cdo)
            if not ok then ready=false print("[J35 ready] "..tostring(err).."\n") end
        end
        if not valid(cdo) or names[index]:ToString()=="" then ready=false end
        if valid(cdo) and cdo:GetClass():GetFName():ToString() == "BP_XSWL_C"
            and names[index]:ToString():lower():gsub("_","") ~= "xswl" then
            names[index] = "XSWL"
            assert(names[index]:ToString() == "XSWL", "XSWL name cache write failed")
            print("[AC8XSWL] HUD label set to XSWL\n")
        end
        if index == 2 and valid(cdo) and cdo:GetClass():GetFName():ToString() == "BP_PL10_C"
            and names[index]:ToString() ~= "PL10" then
            names[index] = "PL10"
            assert(names[index]:ToString() == "PL10", "PL10 name cache write failed")
            print("[AC8J35 PL10] HUD label set to PL10\n")
        end
        if valid(cdo) and cdo:GetClass():GetFName():ToString() == "BP_AESM_C"
            and names[index]:ToString() ~= "AESM" then
            names[index] = "AESM"
            print("[AC8J35 AESM] HUD label set to AESM\n")
        end
        if valid(cdo) and cdo:GetClass():GetFName():ToString() == "BP_NUKE_C" then
            local cached = names[index]:ToString()
            if cached ~= "NUKE" then
                names[index] = "NUKE"
                print("[AC8J35 NUKE] HUD label set to NUKE (cached was " .. cached .. ")\n")
            end
        end
    end
    return ready
end

-- Prime during discovery, including the hidden pre-control actor, before loadout logging.
local enableEodas=true
local eodasStarted=false
print("[J35 r129F4] EODAS enabled="..tostring(enableEodas).."\n")
primeHud=function(actor)
    if not actor:IsLocallyControlled() or not actor:GetFullName():find("/Ingame/",1,true) then return end
    local id=actor:GetAddress()
    local entry=xswlActors[id] or {actor=actor}
    xswlActors[id]=entry
    local activator=actor.PlayerWeaponActivator
    if not valid(activator) or not valid(activator.EquippedWeapons) then return end
    local now=actor:GetGameTimeSinceCreation()
    local equipment=activator.EquippedWeapons:GetAddress()
    if entry.hudId==activator:GetAddress() and entry.equipment==equipment and now<(entry.hudDue or 0) then return end
    entry.equipment,entry.hudDue=equipment,now+0.4
    if updateWeaponHud(activator,activator.EquippedWeapons.Configs) then
        entry.hudId=activator:GetAddress()
        if enableEodas and not eodasStarted and now>=5 and actor:IsPlayerControlled() then
            eodasStarted=true
            print("[J35 ESYS] installing after equipment ready\n")
            local ok,err=pcall(function() dofile(directory.."esys.lua").install(valid,load,currentEngine) end)
            if not ok then print("[J35 ESYS] install failed "..tostring(err).."\n") end
        end
    end
end

local function traceXswlLoadout(actor, entry)
    local activator = actor.PlayerWeaponActivator
    if not valid(activator) or not valid(activator.EquippedWeapons) then return end
    local configs = activator.EquippedWeapons.Configs
    local slots = {}
    for index = 1, configs:GetArrayNum() do
        local config = configs[index]
        local cdo = config.WeaponClassDefaultObject
        local ok, id = pcall(function() return config.WeaponID end)
        local name = valid(cdo) and cdo:GetClass():GetFName():ToString() or "none"
        if name=="BP_PL10_C" and not entry.pl10Count then
            entry.pl10Count=true
            local function count(fn)
                local ok,n=pcall(fn)
                return ok and n or "unavailable"
            end
            print(("[J35 PL10] loaded=%s slots=%s sockets=%s\n"):format(cdo.MaxLoadedCount,
                count(function()return config.WeaponSlots:GetArrayNum() end),
                count(function()return config.WeaponSockets:GetArrayNum() end)))
        end
        slots[#slots + 1] = string.format("%d id=%s class=%s ammo=%s", index - 1,
            tostring(ok and id or "NA"), name, tostring(activator:GetWeaponCount(index - 1)))
    end
    pcall(updateWeaponHud, activator, configs)
    local signature = table.concat(slots, " | ")
    if signature ~= entry.loadoutSignature then
        entry.loadoutSignature = signature
        print("[AC8XSWL loadout] " .. actor:GetFullName() .. " " .. signature .. "\n")
    end
end


LoopInGameThreadWithDelay(16, function()
    for _, entry in pairs(xswlActors) do
        local actor=entry.actor
        if livePlane(actor) and actor:IsPlayerControlled() and actor:IsLocallyControlled() and flightVisible(actor) then
            local now=actor:GetGameTimeSinceCreation()
            local scanned,shots=pcall(FindAllOf,"BP_XSWL_C")
            if not scanned then
                if entry.scanError~=shots then print("[F43 XSWL] "..tostring(shots).."\n") end
                entry.scanError=shots
                return false
            end
            entry.scanError=nil
            shots=shots or {}
            local ok, err=pcall(xswlVisuals.update,actor,now,shots)
            if not entry.scanDue or now>=entry.scanDue or now<entry.scanDue-0.05 then
                entry.scanDue=now+0.025
                local tuned,why=pcall(xswlMissile.update,actor,now,shots)
                if not tuned and why~=entry.tuneError then print("[F43 tune] "..tostring(why).."\n") end
                entry.tuneError=not tuned and why or nil
            end
            if not ok and err~=entry.visualError then
                print("[AC8XSWL visuals] " .. tostring(err) .. "\n")
            end
            entry.visualError=not ok and err or nil
        elseif livePlane(actor) then
            xswlVisuals.detach(actor:GetAddress(),true)
        end
    end
end)

-- A hidden, previously grounded local pawn kept travelling during rearm.
-- Only slow that pawn, never the world or the visible cinematic actor.
local function rearm(entry,a)
    local localPlayer=a:IsPlayerControlled() and a:IsLocallyControlled()
    local hidden=localPlayer and not flightVisible(a)
    local now=a:GetGameTimeSinceCreation()
    if not hidden then
        if entry.savedRate then
            if a.CustomTimeDilation==entry.heldRate then a.CustomTimeDilation=entry.savedRate end
            print("[F39 rearm] released\n")
            entry.savedRate=nil
        end
        if entry.origin then entry.hudId=nil entry.lastGround=nil end
        entry.origin=nil
        entry.holdExpired=nil
        if localPlayer and a:IsOnGround() then entry.lastGround=now end
        return
    end
    if not entry.lastGround or now-entry.lastGround>4 and not entry.origin then return end
    if now>=(entry.nextHud or 0) then
        entry.hudId=nil
        pcall(primeHud,a)
        entry.nextHud=now+0.05
    end
    local p=a:K2_GetActorLocation()
    if not entry.origin then entry.origin={x=p.X,y=p.Y,z=p.Z,t=now} end
    local o=entry.origin
    local distance=math.sqrt((p.X-o.x)^2+(p.Y-o.y)^2)
    if entry.savedRate and (now-o.t>180 or math.abs(p.Z-o.z)>300) then
        if a.CustomTimeDilation==entry.heldRate then a.CustomTimeDilation=entry.savedRate end
        entry.savedRate,entry.holdExpired=nil,true
    end
    if not entry.holdExpired and not entry.savedRate and now-o.t>0.6 and distance>3000 and math.abs(p.Z-o.z)<100
        and a.CustomTimeDilation==1 then
        entry.savedRate=1
        a.CustomTimeDilation=0.0001
        entry.heldRate=a.CustomTimeDilation
    end
    if now>=(entry.reportAt or 0) then
        print(("[F39 rearm] hidden=%.2f horizontal=%.1fcm rate=%s\n"):format(now-o.t,distance,tostring(a.CustomTimeDilation)))
        entry.reportAt=now+2
    end
end

LoopInGameThreadWithDelay(25, function()
    for id, entry in pairs(xswlActors) do
        local actor = entry.actor
        local alive=livePlane(actor)
        if alive then
            local ok,err=pcall(rearm,entry,actor)
            if not ok and not entry.rearmError then print("[F39 rearm] "..tostring(err).."\n") entry.rearmError=true end
        end
        if not alive then
            xswlVisuals.detach(id)
            xswl.detach(actor, id, true)
            if nukeRuntime then nukeRuntime.detach(actor, id) end
            if entry.seeker then pcall(xswlSingleSeeker.clear, entry.seeker) end
            xswlActors[id] = nil
        elseif not actor:IsPlayerControlled() or not actor:IsLocallyControlled() or not flightVisible(actor) then
            if entry.seeker then pcall(xswlSingleSeeker.clear,entry.seeker) entry.seeker=nil end
            if entry.time then entry.hudId=nil end
            entry.time=nil
        else
            local now = actor:GetGameTimeSinceCreation()
            entry.time=entry.time or now
            pcall(primeHud,actor)
            local refreshMounts=not mountsPaused and now >= (entry.mountDue or 0)
            if refreshMounts then entry.mountDue=now+0.15 end

            local ok, message = pcall(xswl.update, actor, now - entry.time)
            local activator = actor.PlayerWeaponActivator
            if valid(activator) and actor:IsPlayerControlled() and actor:IsLocallyControlled() then
                if refreshMounts then
                local pl10Ok, pl10Error = pcall(updatePl10Mount, actor, entry)
                if not pl10Ok and pl10Error ~= entry.pl10MountError then
                    print("[AC8J35 PL10 mount] " .. tostring(pl10Error) .. "\n")
                end
                entry.pl10MountError = not pl10Ok and pl10Error or nil
                end
                entry.seeker = entry.seeker or {}
                local seekerOk, seekerError = pcall(xswlSingleSeeker.update, activator, entry.seeker, now, actor)
                if not seekerOk and seekerError ~= entry.seekerError then
                    print("[AC8XSWL seeker] " .. tostring(seekerError) .. "\n")
                end
                entry.seekerError = not seekerOk and seekerError or nil
            elseif entry.seeker then
                pcall(xswlSingleSeeker.clear, entry.seeker)
            end
            local mountOk, mountError = true, nil
            if refreshMounts then
                mountOk, mountError = pcall(function()
                    updateSpecialMounts(actor, entry, xswl.readSelected(actor))
                end)
            end
            if not mountOk and mountError ~= entry.mountError then
                print("[AC8J35 mounts] " .. tostring(mountError) .. "\n")
            end
            entry.mountError = not mountOk and mountError or nil
            if nukeRuntime then
                local nukeOk, nukeError = pcall(nukeRuntime.update, actor, now - entry.time)
                if not nukeOk and entry.nukeError ~= nukeError then print("[AC8J35 NUKE] " .. tostring(nukeError) .. "\n") end
                entry.nukeError = not nukeOk and nukeError or nil
            end
            if not entry.nextLoadoutProbe or now >= entry.nextLoadoutProbe then
                entry.nextLoadoutProbe = now + 1
                pcall(traceXswlLoadout, actor, entry)
            end
            entry.time = now
            if not ok and entry.error ~= message then print("[AC8XSWL] " .. tostring(message) .. "\n") end
            entry.error = ok and nil or message
        end
    end
end)

local meshPrefix = "/Game/Mods/AC8J35/Meshes/"

local bodySockets = {
    {"SOC_Msl_01", 66.683113, -127.185287, 202.261551, 0, -90, "BN_MissileCover_18"},
    {"SOC_Msl_02", 66.683105, -127.185181, -202.261597, 0, -90, "BN_MissileCover_17"},
    {"SOC_Msl_03", 86.154846, -101.063980, 176.131516, 0, -90, "BN_MissileCover_18"},
    {"SOC_Msl_04", 86.154823, -101.063866, -176.131561, 0, -90, "BN_MissileCover_17"},
    -- BN_Body local axes map (x, y, z) to component (x, z, -y).
    {"SOC_EF_Burner_03", -636, 16, -39, 180, -90},
    {"SOC_EF_Burner_04", -636, 16, 69, 180, -90},
}
local configuredMesh
local previousVisualError
local positionedDisplays = {}
-- Frame 81 tire plane. Refine only after the display mesh evaluates.
local hangarPitchDown = 0.165
local hangarLift = 31.55

local function settleDisplay(actor)
    local gear = watchGear(actor,true)
    if not valid(gear) or not gear:IsVisible() then return false end
    local function tire(suffix,radius)
        local bone = FName("J35_Gear_wheel_" .. suffix)
        if not gear:DoesSocketExist(bone) then return end
        local v = gear:GetSocketTransform(bone,0).Translation
        return {X=v.X,Y=v.Y,Z=v.Z-radius}
    end
    local f,l,r = tire("c",28.4166),tire("l",41.2577),tire("r",41.2577)
    if not f or not l or not r then return false end
    local pos = actor:K2_GetActorLocation()
    local rot = actor.RootComponent.RelativeRotation
    local yaw = math.rad(rot.Yaw or actor.RootComponent.RelativeRotation.Yaw)
    local function longitudinal(v)
        return (v.X-pos.X)*math.cos(yaw)+(v.Y-pos.Y)*math.sin(yaw)
    end
    local xf = longitudinal(f)
    local xr = (longitudinal(l)+longitudinal(r))/2
    local span = xf-xr
    local rear = (l.Z+r.Z)/2
    if span < 460 or span > 610 or math.abs(l.Z-r.Z)>1 or math.abs(f.Z-rear)>25
        or math.abs(pos.Z-rear-247)>16 then return false end
    local ks = StaticFindObject("/Script/Engine.Default__KismetSystemLibrary")
    local function floorAt(v)
        local hit, color = {}, {R=1,G=1,B=1,A=1}
        if ks:LineTraceSingle(actor,{X=v.X,Y=v.Y,Z=v.Z+20},{X=v.X,Y=v.Y,Z=v.Z-20},
            0,false,{actor},0,hit,true,color,color,0) and hit.ImpactNormal.Z>0.98 then
            return hit.ImpactPoint.Z
        end
    end
    local ok,a,b,c = pcall(function() return floorAt(f),floorAt(l),floorAt(r) end)
    print("[AC8J35 ground] trace=" .. tostring(a) .. "," .. tostring(b) .. "," .. tostring(c) .. "\n")
    local slope = (rear-f.Z)/span
    local dy = -xr*slope
    local mode = "height unchanged"
    if ok and a and b and c and math.max(a,b,c)-math.min(a,b,c)<0.8 then
        local delta = (a+b+c)/3 - (rear+xr*slope)
        if math.abs(delta)<=9 then dy=delta mode="floor" end
    end
    print(string.format("[AC8J35 ground] front=%.2f left=%.2f right=%.2f pitchDelta=%.3f lift=%.2f %s\n",
        f.Z,l.Z,r.Z,math.deg(math.atan(slope)),dy,mode))
    if math.abs(slope)>0.0002 or math.abs(dy)>0.1 then
        actor:K2_SetActorLocationAndRotation({X=pos.X,Y=pos.Y,Z=pos.Z+dy},
            {Pitch=rot.Pitch+math.deg(math.atan(slope)),Yaw=rot.Yaw,Roll=0},false,{},true)
    end
    return true
end

local function applyHangarVisuals(actor)
    if not actor:GetFullName():find("/Hangar/",1,true) then return end
    if not valid(watchGear(actor,true)) then return end
    local name = actor:GetFullName()
    if not positionedDisplays[name] then
        local root = actor.RootComponent
        local point = actor:K2_GetActorLocation()
        local angle = root.RelativeRotation
        local positioned = actor:K2_SetActorLocationAndRotation(
            {X = point.X, Y = point.Y, Z = point.Z + hangarLift},
            {Pitch = -hangarPitchDown, Yaw = angle.Yaw, Roll = 0},
            false, {}, true)
        assert(positioned ~= false, "could not set J-35 hangar ground pose")
        positionedDisplays[name] = -1
    elseif positionedDisplays[name] == -1 then
        positionedDisplays[name] = 0
    elseif positionedDisplays[name] < 4 then
        positionedDisplays[name] = positionedDisplays[name] + 1
        local ok, done = pcall(settleDisplay, actor)
        if ok and done then positionedDisplays[name] = 4 end
        if not ok then print("[AC8J35 ground] " .. tostring(done) .. "\n") end
    end
    local refuel = actor.RefuelOffMesh
    if valid(refuel) then refuel:SetVisibility(false, false) end
    local function hideMissileMeshes(component)
        if not valid(component) then return end
        if component:GetClass():GetFullName():find("StaticMeshComponent", 1, true) then
            local mesh = component.StaticMesh
            if valid(mesh) and mesh:GetFullName():lower():find("/w_msl_r0/", 1, true) then
                component:SetVisibility(false, false)
            end
        end
        for index = 1, component:GetNumChildrenComponents() do
            hideMissileMeshes(component:GetChildComponent(index - 1))
        end
    end
    local root = actor.RootComponent
    hideMissileMeshes(root)
end

local function configureBodySockets()
    local mesh = load(meshPrefix .. "SK_J35_Body", false)
    if configuredMesh == mesh:GetAddress() then return end
    local class = StaticFindObject("/Script/Engine.SkeletalMeshSocket")
    assert(valid(class), "skeletal mesh socket class unavailable")
    local sockets = mesh.Sockets
    local count = sockets:GetArrayNum()
    local existing = {}
    for index = 1, count do
        local socket = sockets[index]
        if valid(socket) then existing[socket.SocketName:ToString()] = socket end
    end
    for _, row in ipairs(bodySockets) do
        local original=existing[row[1]]
        if original and row[1]:match("^SOC_Msl_0[1-4]$") then
            original.RelativeLocation={X=row[2],Y=row[3],Z=row[4]}
        elseif not original then
            local socket = StaticConstructObject(class, mesh, FName("AC8J35_" .. row[1]), 0, 0)
            assert(valid(socket), "could not construct " .. row[1])
            socket.SocketName = FName(row[1])
            socket.BoneName = FName(row[7] or "BN_Body")
            socket.RelativeLocation = {X = row[2], Y = row[3], Z = row[4]}
            local inner = row[1]=="SOC_Msl_03" and existing.SOC_Msl_01
                or row[1]=="SOC_Msl_04" and existing.SOC_Msl_02
            if inner then
                local r=inner.RelativeRotation
                socket.RelativeRotation={Pitch=r.Pitch,Yaw=r.Yaw,Roll=r.Roll}
            else
                socket.RelativeRotation = {Pitch = 0, Yaw = row[5], Roll = row[6]}
            end
            socket.RelativeScale = {X = 1, Y = 1, Z = 1}
            count = count + 1
            sockets[count] = socket
        end
    end
    configuredMesh = mesh:GetAddress()
    print("[AC8J35 visuals] J-35 body socket overrides installed\n")
end

local function hideScenePart(node)
    if not valid(node) then return end
    if not node.bHiddenInGame then node:SetHiddenInGame(true,false) end
    if node:IsVisible() then node:SetVisibility(false,false) end
    if node.CastShadow then node:SetCastShadow(false) end
    if node.bCastHiddenShadow then node.bCastHiddenShadow=false end
end

local cinematicStores,cleanupSP=dofile(directory .. "sp_scene.lua")(valid,maskStore)
guardScene=function(actor)
    if not actor:GetFullName():find("/Ingame/",1,true) then return end
    if actor:IsPlayerControlled() then cinematicStores(actor,true) return end
    if not flightVisible(actor) then return end
    pcall(cinematicStores,actor)
    pcall(hideScenePart,actor.RefuelOffMesh)
    pcall(hideScenePart,actor.RefuelOnMesh)

end

-- Only strings cross the discovery/key boundary. Never retain actor handles.
local modelCache,cacheAt,sampleNumber="",nil,0
local function rememberPlane(rows,a,kind)
    local id=a:GetFullName()
    local status=kind
    if kind=="Player" then
        status=status.." controlled="..tostring(a:IsPlayerControlled()).." gear="..tostring(a:GetGearDownRate())
    end
    rows[#rows+1]="ACTOR "..id.." "..status
    for _,key in ipairs({"PlaneBodyMesh","LandingGearOnMesh","LandingGearOffMesh","RefuelOffMesh","RefuelOnMesh","SWP5","SWP4","SWP6","RackMesh","PylonsMesh"}) do
        local ok,line=pcall(function()
            local n=a[key]
            if not valid(n) then return end
            local asset
            if key:find("Refuel") then asset=n.StaticMesh
            elseif key:find("PlaneBody") or key:find("LandingGear") then asset=n.SkeletalMesh
            else
                local class=n:GetClass():GetFName():ToString()
                if class=="StaticMeshComponent" then asset=n.StaticMesh
                elseif class=="SkeletalMeshComponent" then asset=n.SkeletalMesh end
            end
            return "PART "..key.." asset="..(valid(asset) and asset:GetFullName() or "?")
                .." visible="..tostring(n:IsVisible()).." hidden="..tostring(n.bHiddenInGame)
        end)
        if ok and line then rows[#rows+1]=line end
    end
end
RegisterKeyBind(Key.F7,function()
    ExecuteInGameThread(function()
        sampleNumber=sampleNumber+1
        print(("[F43PERF] discovery avg=%.3fms peak=%.3fms\n"):format((fleet.totalMs or 0)/math.max(1,fleet.probes),fleet.peakMs or 0))
        print(("[F43PERF] mode=%s probes=%d scans=%d players=%d display=%d\n"):format(tostring(fleet.mode),fleet.probes,fleet.scans,#fleet.Player,#fleet.Display))
        local age=cacheAt and string.format("%.2f",os.clock()-cacheAt) or "?"
        print("[J35MODEL "..sampleNumber.."] BEGIN F43 cache_age_s="..age.."\n"
            ..(modelCache~="" and modelCache or "NO J35 DATA").."\n[J35MODEL "..sampleNumber.."] END\n")
    end)
end)

local function applyCanopy()
    local liveSP={}
    local rows={}
    for _, kind in ipairs({"Player", "Display"}) do
        for _, actor in ipairs(fleet[kind]) do
            if livePlane(actor) then
                pcall(rememberPlane,rows,actor,kind)
                if kind=="Display" then watchCanopy(actor) end
                hideAuxiliaryRack(actor)
                liveSP[actor:GetFullName()]=true
                if kind=="Player" and actor:IsPlayerControlled() then pcall(cinematicStores,actor,true) end
                updateRails(actor,kind)
                if attachHinges then attachHinges(actor) end
                if watchBay then watchBay(actor, kind) end
                if kind == "Display" then
                    applyHangarVisuals(actor)
                    updateHangarMounts(actor)
                else

                    if actor:IsLocallyControlled() and actor:GetFullName():find("/Ingame/", 1, true) then
                        local id = actor:GetAddress()
                        xswlActors[id] = xswlActors[id] or {actor = actor, time = actor:GetGameTimeSinceCreation()}
                    end
                    for _, name in ipairs({"RefuelOffMesh", "RefuelOnMesh"}) do
                        local component = actor[name]
                        if valid(component) then component:SetVisibility(false, false) end
                    end
                end
            end
        end
    end
    cleanupSP(liveSP)
    modelCache=table.concat(rows,"\n")
    cacheAt=os.clock()

end

local previousXswlSaveSlots
local function grantCampaignBenefits(instance, xswlReady, nukeReady)
    local library = StaticFindObject("/Script/Engine.Default__SubsystemBlueprintLibrary")
    local class = StaticFindObject("/Script/Live.LiveSaveDataManager")
    if not valid(library) or not valid(class) then return end
    local manager = library:GetGameInstanceSubsystem(instance, class)
    if not valid(manager) then return end
    local save = manager.CampaignSaveGame
    if not valid(save) then return end
    pcall(function()
        local aircraft = save.CampaignSaveData.AircraftTypeRecords
        for index = 1, aircraft:GetArrayNum() do
            local record = aircraft[index]
            if record.PlaneID == 935010 then
                local values = {}
                for pilot = 1, record.PilotData:GetArrayNum() do
                    local slots = record.PilotData[pilot].SpWeaponIDs
                    local selected = {}
                    for slot = 1, slots:GetArrayNum() do selected[slot] = tostring(slots[slot]) end
                    values[pilot] = table.concat(selected, ",")
                end
                local signature = table.concat(values, " | ")
                if signature ~= previousXswlSaveSlots then
                    previousXswlSaveSlots = signature
                    print("[AC8XSWL save slots] J-35 pilots " .. signature .. "\n")
                end
                break
            end
        end
    end)
    local weaponsChanged, fleetChanged = grantCampaignEquipment(save, xswlReady, nukeReady)
    if weaponsChanged then
        print("[AC8J35] Campaign weapon ownership updated\n")
    end
    if fleetChanged then print("[AC8J35] Campaign fleet expanded to four J-35s\n") end
end

local function rememberEngine(engine)
    if not valid(engine) or engine:GetClass():GetFName():ToString() ~= "LiveGameEngine" then return end
    local path = engine:GetFullName():match("^%S+ (.+)$")
    if path and not path:find(":", 1, true) and not path:find("Default__", 1, true) then
        enginePath = path
        cachedEngine=nil
    end
end

local lastFleetError
-- Creation notifications only mark the registry dirty. Unsupported classes keep the timed fallback.
for _,kind in ipairs({"Player","Display"}) do
    local name="BP_"..kind.."Plane_J350001_j35"
    local ok,why=pcall(NotifyOnNewObject,"/Game/Mods/AC8J35/Blueprints/"..name.."."..name.."_C",fleet.invalidate)
    if not ok then print("[F43 fleet] "..kind.." timed discovery "..tostring(why).."\n") end
end
LoopInGameThreadWithDelay(200,function()
    local before=os.clock()
    local ok,why=pcall(fleet.poll,before)
    local ms=(os.clock()-before)*1000
    fleet.totalMs=(fleet.totalMs or 0)+ms
    fleet.peakMs=math.max(fleet.peakMs or 0,ms)
    if not ok and why~=lastFleetError then print("[F43 fleet] "..tostring(why).."\n") end
    lastFleetError=not ok and why or nil
    return false
end)
local idleManager,idleDue=nil,0
local function tick()
    if not enginePath then return "waiting for LiveGameEngine" end
    local engine = currentEngine()
    if not valid(engine) then return "waiting for engine object" end
    local instance = engine.GameInstance
    if not valid(instance) then return "waiting for game instance" end
    local manager = instance.InformationManager_
    if not valid(manager) then return "waiting for information manager" end
    local idle=fleet.mode=="other" and #fleet.Player==0 and #fleet.Display==0
    if idle and idleManager==manager:GetAddress() and os.clock()<idleDue
        and manager.PlaneDataMap_:Contains(935010) and manager.SkinDataMap_:Contains(93501001)
        and manager.PartsSlotMap_:Contains(935010) then
        return "aircraft, menu caches and campaign reward registered"
    end
    idleManager=nil
    local pl10Ok, pl10Result = pcall(configurePl10)
    local pl10Status = (pl10Ok and "" or "tuning failed: ") .. tostring(pl10Result)
    if pl10Status ~= lastPl10Status then
        print("[AC8J35 PL10] " .. pl10Status .. "\n")
        lastPl10Status = pl10Status
    end
    local nukeOk, nukeResult = pcall(nukeRegistrar.install, instance)
    local nukeReady = nukeOk and nukeResult == true
    if nukeReady then
        local ok,err=pcall(function()
            readyPolicy(load("/Game/Mods/AC8J35/Weapons/BP_NUKE",true):GetCDO())
        end)
        if not ok then print("[J35 NUKE ready] "..tostring(err).."\n") end
    end
    local nukeError = not nukeOk and tostring(nukeResult) or not nukeReady and "waiting for NUKE registration" or nil
    if nukeError and nukeError ~= previousNukeError then print("[AC8J35 NUKE] " .. nukeError .. "\n") end
    previousNukeError = nukeError
    local identityOk, identityResult = pcall(configureXswlIdentity)
    local identityStatus = (identityOk and "" or "identity check failed: ") .. tostring(identityResult)
    if identityStatus ~= previousXswlIdentityStatus then
        print("[AC8XSWL identity] " .. identityStatus .. "\n")
        previousXswlIdentityStatus = identityStatus
    end
    local xswlOk, xswlResult = pcall(xswlRegistrar.install, instance)
    local xswlReady = xswlOk and xswlResult == true
    local xswlError = not xswlOk and tostring(xswlResult) or not xswlReady and "waiting for XSWL registration" or nil
    if xswlError and xswlError ~= previousXswlError then print("[AC8XSWL] " .. xswlError .. "\n") end
    previousXswlError = xswlError
    local aesmOk, aesmResult = pcall(aesmRegistrar.install, instance)
    local aesmError = not aesmOk and tostring(aesmResult)
        or aesmResult ~= true and "waiting for AESM registration" or nil
    if aesmError and aesmError ~= previousAesmError then
        print("[AC8J35 AESM] " .. aesmError .. "\n")
    end
    previousAesmError = aesmError
    local socketOk, socketError = pcall(configureBodySockets)
    local canopyOk, canopyError = pcall(applyCanopy)
    local visualError = (socketOk and "" or tostring(socketError))
        .. (canopyOk and "" or " " .. tostring(canopyError))
    if visualError ~= "" and visualError ~= previousVisualError then
        print("[AC8J35 visuals] " .. visualError .. "\n")
    end
    previousVisualError = visualError
    local address = manager:GetAddress()
    if appliedManagers[address] and manager.PlaneDataMap_:Contains(935010)
        and manager.SkinDataMap_:Contains(93501001) and manager.PartsSlotMap_:Contains(935010) then
        grantCampaignBenefits(instance, xswlReady, nukeReady)
        if idle and nukeReady and xswlReady and aesmOk and aesmResult==true and pl10Ok and socketOk and canopyOk then
            idleManager,idleDue=address,os.clock()+10
        end
        return "aircraft, menu caches and campaign reward registered"
    end
    local complete, message = register(manager)
    if complete then
        appliedManagers[address] = true
        grantCampaignBenefits(instance, xswlReady, nukeReady)
    end
    return message
end

NotifyOnNewObject("/Script/Live.LiveGameEngine", rememberEngine)
rememberEngine(FindFirstOf("LiveGameEngine"))
local ready,why=pcall(function() dofile(directory.."aesm_runtime.lua")(fleet,currentEngine) end)
if not ready then print("[F43 AESM] "..tostring(why).."\n") end
LoopInGameThreadWithDelay(1000, function()
    local ok, message = pcall(tick)
    if not ok then message = tostring(message) end
    if message ~= previousMessage then
        print("[AC8J35] " .. tostring(message) .. "\n")
        previousMessage = message
    end
    return false
end)

-- F31 manual capture. All UObject references expire when this call returns.
RegisterKeyBind(Key.F6,function() ExecuteInGameThread(function()
    mountsPaused=not mountsPaused
    print("[J35MODEL] mountsPaused="..tostring(mountsPaused).."\n")
end) end)

local probeAssets = {
    "Textures/T_J35_Body_C",
    "Textures/T_J35_Body_N",
    "Textures/T_J35_Body_MRO",
    "Materials/MI_J35_Default",
    "Meshes/SK_J35_Body",
    "Meshes/SK_J35_Gear",
    "Meshes/SM_J35_GearOff",
    "Blueprints/BP_DisplayPlane_J350001_j35",
    "Blueprints/BP_PlayerPlane_J350001_j35",
}
local probeIndex
local function field(label, read)
    local ok, value = pcall(read)
    return label .. "=" .. (ok and tostring(value) or ("unavailable (" .. tostring(value) .. ")"))
end

local function vector(point)
    return string.format("(%.4f, %.4f, %.4f)", point.X, point.Y, point.Z)
end

local function rotation(angle)
    return string.format("(pitch=%.4f, yaw=%.4f, roll=%.4f)", angle.Pitch, angle.Yaw, angle.Roll)
end

local sockets = {"BN_Body", "BN_F_Tire_01", "BN_L_Tire_01", "BN_R_Tire_01",
                 "BN_L_Aileron_01", "BN_R_Aileron_01", "BN_L_Flap_01", "BN_R_Flap_01",
                 "BN_L_FrontFlap_01", "BN_R_FrontFlap_01",
                 "BN_F_Suspension_02", "BN_L_Suspension_01", "BN_R_Suspension_01",
                 "SOC_EF_Burner_01", "SOC_EF_Burner_02", "SOC_EF_Burner_03", "SOC_EF_Burner_04",
                 "SOC_HangerOrigin", "SOC_Pilot_Origin_01", "SOC_Cam_Cockpit",
                 "SOC_Cam_Pilot", "SOC_Msl_01", "SOC_Msl_02",
                 "SOC_Swp_1001", "SOC_Swp_1002", "SOC_Swp_1003", "SOC_Swp_1004",
                 "SOC_Swp_2001", "SOC_Swp_2002", "SOC_Swp_3001", "SOC_Swp_3002"}
local componentNames = {"RootComponent", "PlaneBodyMesh", "LandingGearOnMesh", "LandingGearOffMesh",
                        "CinemaSocketMesh", "CockpitMesh", "CockpitCamera", "FirstPersonCamera",
                        "PilotCharacterActivator", "PlayerWeaponActivator", "WeaponMeshBase",
                        "PylonsMesh", "RackMesh", "SWP4", "SWP6", "OverlapCollision"}

local function inspectComponent(prefix, component)
    print(prefix .. " " .. table.concat({
        field("visible", function() return component:IsVisible() end),
        field("hidden_in_game", function() return component.bHiddenInGame end),
        field("relative_cm", function() return vector(component.RelativeLocation) end),
        field("relative_rotation", function() return rotation(component.RelativeRotation) end),
        field("relative_scale", function() return vector(component.RelativeScale3D) end),
        field("world_cm", function() return vector(component:K2_GetComponentLocation()) end),
        field("world_rotation", function() return rotation(component:K2_GetComponentRotation()) end),
        field("world_scale", function() return vector(component:K2_GetComponentScale()) end),
        field("parent", function()
            local parent = component:GetAttachParent()
            return valid(parent) and parent:GetFullName() or "None"
        end),
        field("attach_socket", function() return component:GetAttachSocketName():ToString() end),
        field("collision_mode", function() return component:GetCollisionEnabled() end),
        field("simulating_physics", function() return component:IsSimulatingPhysics(FName("None")) end),
    }, " ") .. "\n")
end

local function inspectSockets(prefix, component)
    local ok, exists = pcall(function() return component:DoesSocketExist(FName("BN_Body")) end)
    if not ok then return end
    for _, name in ipairs(sockets) do
        local socket = FName(name)
        print(prefix .. " " .. name .. " " .. field("socket", function()
            if not component:DoesSocketExist(socket) then return "missing" end
            local transform = component:GetSocketTransform(socket, 2) -- RTS_Component
            return "component_cm=" .. vector(transform.Translation)
                .. " component_scale=" .. vector(transform.Scale3D)
                .. field(" quaternion", function()
                    local q = transform.Rotation
                    return string.format("(%.5f, %.5f, %.5f, %.5f)", q.X, q.Y, q.Z, q.W)
                end)
        end) .. "\n")
    end
end

local function inspectAttachedWeapons(node)
    local ok, asset = pcall(function() return node.StaticMesh end)
    if not ok or not valid(asset) then ok, asset = pcall(function() return node.SkeletalMesh end) end
    if ok and valid(asset) then
        local name = asset:GetFName():ToString()
        local lower = name:lower()
        if lower:match("rack") or lower:match("pylon") or lower:match("^s[mk]_w")
            or lower:match("_swp%d") or lower:match("^sm_j35_aligned_wheel_") or name == "SM_PL10" then
            inspectComponent("[AC8J35 attached] " .. name .. " " .. node:GetFullName(), node)
            local parent = node:GetAttachParent()
            if valid(parent) then
                local staticOk, parentMesh = pcall(function() return parent.StaticMesh end)
                if not staticOk or not valid(parentMesh) then
                    staticOk, parentMesh = pcall(function() return parent.SkeletalMesh end)
                end
                local label = staticOk and valid(parentMesh) and parentMesh:GetFName():ToString()
                if label then inspectComponent("[AC8J35 parent] " .. label .. " " .. parent:GetFullName(), parent) end
            end
        end
    end
    for index = 0, node:GetNumChildrenComponents() - 1 do
        local child = node:GetChildComponent(index)
        if valid(child) then inspectAttachedWeapons(child) end
    end
end

local function inspectPlanes()
    local count = 0
    for _, kind in ipairs({"Display", "Player"}) do
        for _, suffix in ipairs({"J350001_j35", "PP0021_su57"}) do
            local class = "BP_" .. kind .. "Plane_" .. suffix .. "_C"
            for _, actor in ipairs(FindAllOf(class) or {}) do
                if valid(actor) then
                    count = count + 1
                    local prefix = "[AC8J35 transform] " .. actor:GetFullName()
                    print(prefix .. " " .. table.concat({
                        field("actor_world_cm", function() return vector(actor:K2_GetActorLocation()) end),
                        field("actor_world_rotation", function() return rotation(actor:K2_GetActorRotation()) end),
                        field("actor_world_scale", function() return vector(actor:GetActorScale3D()) end),
                        field("game_grounded", function() return actor:IsOnGround() end),
                        field("gear_down_rate", function() return actor:GetGearDownRate() end),
                        field("gear_anim_mode", function() return actor.LandingGearOnMesh:GetAnimationMode() end),
                    }, " ") .. "\n")
                    if valid(actor.RootComponent) then inspectAttachedWeapons(actor.RootComponent) end
                    for _, name in ipairs(componentNames) do
                        local ok, component = pcall(function() return actor[name] end)
                        if ok and valid(component) then
                            inspectComponent(prefix .. " " .. name, component)
                            inspectSockets(prefix .. " " .. name, component)
                        end
                    end
                end
            end
        end
    end
    print("[AC8J35 transform] actors inspected=" .. count .. "\n")
end
RegisterKeyBind(Key.F8, function()
    ExecuteInGameThread(function()
        print("[AC8J35 transform] F8 pressed\n")
        inspectPlanes()
    end)
end)

-- Trace cockpit and control surfaces without changing render or flight state.
local motionBones = {
    "BN_Canopy_01", "BN_Canopy_02", "BN_Canopy_03", "BN_Canopy_04",
    "BN_L_Aileron_01", "BN_R_Aileron_01", "BN_L_Flap_01", "BN_R_Flap_01",
    "BN_L_FrontFlap_01", "BN_R_FrontFlap_01", "BN_L_Elevator_01", "BN_R_Elevator_01",
    "BN_L_Rudder_01", "BN_R_Rudder_01",
}
local motionRemaining, motionPrevious = 0, {}
RegisterKeyBind(Key.F10, function()
    ExecuteInGameThread(function()
        motionRemaining, motionPrevious = 400, {}
        print("[AC8J35 motion] F10 start\n")
    end)
end)
LoopInGameThreadWithDelay(50, function()
    if motionRemaining == 0 then return end
    motionRemaining = motionRemaining - 1
    for _, class in ipairs({"BP_DisplayPlane_J350001_j35_C", "BP_PlayerPlane_J350001_j35_C"}) do
        for _, actor in ipairs(FindAllOf(class) or {}) do
            if valid(actor) then
                local ok, message = pcall(function()
                    local mesh = actor.PlaneBodyMesh
                    if not valid(mesh) then return end
                    local instance = mesh:GetAnimInstance()
                    local parts = {valid(instance) and instance:GetClass():GetFullName() or "no_anim_instance"}
                    for _, name in ipairs(motionBones) do
                        local bone = FName(name)
                        if mesh:DoesSocketExist(bone) then
                            local q = mesh:GetSocketTransform(bone, 1).Rotation
                            parts[#parts + 1] = string.format("%s=(%.5f,%.5f,%.5f,%.5f)", name, q.X, q.Y, q.Z, q.W)
                        end
                    end
                    local sample = table.concat(parts, " ")
                    local id = actor:GetAddress()
                    if motionPrevious[id] ~= sample then
                        motionPrevious[id] = sample
                        print("[AC8J35 motion] " .. actor:GetFullName() .. " " .. sample .. "\n")
                    end
                end)
                if not ok then
                    print("[AC8J35 motion] sampling stopped: " .. tostring(message) .. "\n")
                    motionRemaining = 0
                    return
                end
            end
        end
    end
    if motionRemaining == 0 then print("[AC8J35 motion] F10 end\n") end
end)

-- A short, read-only trace of standard missile attachment and cover motion.
local bayNames = {"BN_MissileCover_15", "BN_MissileCover_16", "BN_MissileCover_17",
                  "BN_MissileCover_18", "SOC_Msl_01", "SOC_Msl_02"}
local bayRemaining, bayActor, bayPrevious = 0, nil, nil
local bayHooksInstalled = false
local bayProjectileClass = "BP_plwp_msl_r0_C"
local bayProjectiles = {}
local function installBayEventProbe()
    if bayHooksInstalled then return end
    bayHooksInstalled = true
    local candidates = {
        "/Script/Live.LivePlayerPlane:OnWeaponFireMissilePressed",
        "/Script/Live.LivePlayerPlane:OnWeaponFireMissileReleased",
        "/Script/Live.LivePlayerWeaponActivator:MainWeaponPressed",
        "/Script/Live.LivePlayerWeaponActivator:MainWeaponReleased",
    }
    for _, path in ipairs(candidates) do
        local fn = StaticFindObject(path)
        if valid(fn) then
            local function logEvent(phase, context)
                if bayRemaining == 0 then return end
                local actor = context:get()
                if valid(actor) then
                    print("[AC8J35 bay event] " .. phase .. " " .. path .. " " .. actor:GetFullName() .. "\n")
                end
            end
            local ok, err = pcall(RegisterHook, path,
                function(context) logEvent("enter", context) end,
                function(context) logEvent("return", context) end)
            if not ok then print("[AC8J35 bay event] " .. tostring(err) .. "\n") end
        else
            print("[AC8J35 bay event] unresolved " .. path .. "\n")
        end
    end
end
RegisterKeyBind(Key.F9, function()
    bayRemaining, bayActor, bayPrevious = 120, nil, nil
end)
LoopInGameThreadWithDelay(50, function()
    if bayRemaining == 0 then return false end
    local sample = 121 - bayRemaining
    bayRemaining = bayRemaining - 1
    local ok, error = pcall(function()
        if sample == 1 then
            installBayEventProbe()
            for _, suffix in ipairs({"J350001_j35", "PP0021_su57"}) do
                for _, actor in ipairs(FindAllOf("BP_PlayerPlane_" .. suffix .. "_C") or {}) do
                    if valid(actor) and actor:IsLocallyControlled() then
                        bayActor = actor
                        break
                    end
                end
                if bayActor then break end
            end
            assert(valid(bayActor), "no locally controlled J-35 or Su-57")
            print("[AC8J35 bay] sampling " .. bayActor:GetFullName() .. "\n")
        end
        assert(valid(bayActor), "player aircraft no longer valid")
        for _, projectile in ipairs(FindAllOf(bayProjectileClass) or {}) do
            if valid(projectile) then
                local name = projectile:GetFullName()
                local owner = projectile:GetOwner()
                local instigator = projectile:GetInstigator()
                if valid(owner) and owner:GetAddress() == bayActor:GetAddress()
                    or valid(instigator) and instigator:GetAddress() == bayActor:GetAddress() then
                    if not bayProjectiles[name] then
                        bayProjectiles[name] = true
                        print("[AC8J35 bay projectile] sample=" .. sample .. " " .. name
                            .. " world_cm=" .. vector(projectile:K2_GetActorLocation())
                            .. (sample == 1 and " present_at_start" or " first_seen") .. "\n")
                    end
                end
            end
        end
        local mesh = bayActor.PlaneBodyMesh
        local values = {}
        for _, name in ipairs(bayNames) do
            local socket = FName(name)
            if mesh:DoesSocketExist(socket) then
                local transform = mesh:GetSocketTransform(socket, 2)
                local q = transform.Rotation
                values[#values + 1] = name .. "=" .. vector(transform.Translation)
                    .. string.format("(%.4f,%.4f,%.4f,%.4f)", q.X, q.Y, q.Z, q.W)
            end
        end
        local line = table.concat(values, " ")
        if line ~= bayPrevious then
            print("[AC8J35 bay] sample=" .. sample .. " " .. line .. "\n")
            bayPrevious = line
        end
    end)
    if not ok then
        bayRemaining = 0
        print("[AC8J35 bay] " .. tostring(error) .. "\n")
    elseif bayRemaining == 0 then
        print("[AC8J35 bay] sampling complete\n")
    end
    if bayRemaining == 0 then
        bayActor = nil
        bayProjectiles = {}
    end
    return false
end)
LoopInGameThreadWithDelay(600, function()
    if not probeIndex then return false end
    local relative = probeAssets[probeIndex]
    if not relative then
        print("[AC8J35 probe] all assets loaded\n")
        local ok, message = pcall(inspectPlanes)
        if not ok then print("[AC8J35 transform] " .. tostring(message) .. "\n") end
        probeIndex = nil
        return false
    end
    print("[AC8J35 probe] loading " .. relative .. "\n")
    local ok, result = pcall(load, "/Game/Mods/AC8J35/" .. relative, relative:match("^Blueprints/") ~= nil)
    print("[AC8J35 probe] " .. (ok and "loaded " .. relative or tostring(result)) .. "\n")
    if ok then probeIndex = probeIndex + 1 else probeIndex = nil end
    return false
end)

