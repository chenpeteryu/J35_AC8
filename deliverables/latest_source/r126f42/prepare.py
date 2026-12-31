from pathlib import Path
S=Path(__file__).resolve().parent
P=Path('Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts')
def patch(name,*pairs):
 b=(S.parent/'r126f40a'/P/name).read_bytes()
 for a,c in pairs:
  assert a.encode() in b
  b=b.replace(a.encode(),c.encode())
 (S/P/name).write_bytes(b)
patch('nuke_runtime.lua',('        spawnSystem = function(path, point, scale)', '''        spawnCloud = function(point, blast, lastFrame, fps)
            local mat = load("/Game/NukeBaked/M_J35E1", false)
            if not valid(mat) then log("E1 unavailable, retaining smoke") return nil end
            local cloud = component(current, "HeterogeneousVolumeComponent")
            if not valid(cloud) then return nil end
            local smoke = {"E_NUKE_SmokeColumn","E_NUKE_SmokeMid","E_NUKE_SmokePlume"}
            local ok, reason = pcall(function()
                cloud:SetAbsolute(true,true,true)
                cloud:SetCollisionEnabled(0)
                cloud:SetCastShadow(false)
                cloud.bPivotAtCentroid = true
                cloud:SetMaterial(0,mat)
                cloud:SetVolumeResolution({X=128,Y=224,Z=128})
                cloud:K2_SetWorldRotation({Pitch=0,Yaw=0,Roll=-90},true)
                cloud:SetWorldScale3D({X=1062.5,Y=138500/224,Z=1062.5})
                cloud:K2_SetWorldLocation({X=point.X,Y=point.Y,Z=point.Z+69250},false,{},true)
                cloud:SetPlaying(false)
                cloud:SetLooping(false)
                cloud:SetStartFrame(0)
                cloud:SetEndFrame(lastFrame)
                cloud:SetFrameRate(fps)
                cloud:SetFrame(0)
                cloud:SetVisibility(true,false)
                cloud:Play()
                if valid(blast) then
                    for _,name in ipairs(smoke) do blast:SetEmitterEnable(FName(name),false) end
                end
            end)
            if not ok then
                destroy(cloud)
                for _,name in ipairs(smoke) do pcall(function() blast:SetEmitterEnable(FName(name),true) end) end
                log("E1 fallback: "..tostring(reason))
                return nil
            end
            log("E1 volume started at impact")
            return cloud
        end,
        spawnSystem = function(path, point, scale)'''))
patch('nuke_launcher.lua',('        -- 白闪：','        -- 白闪：'),
("        log(string.format('impact at", """        if deps.spawnCloud then
            local lastFrame, fps = 289 - 1, 24 -- E1 partial bake
            entry.cloud = attempt('E1 volume', deps.spawnCloud, origin, entry.system, lastFrame, fps)
            entry.cloudDuration = lastFrame / fps
        end
        log(string.format('impact at"""),
('            local age = now - entry.t0','''            local age = now - entry.t0
            if entry.cloud and age >= entry.cloudDuration then
                deps.destroySystem(entry.cloud)
                entry.cloud = nil
            end'''),
('                if entry.system ~= nil then deps.destroySystem(entry.system) end','''                if entry.cloud then deps.destroySystem(entry.cloud) end
                if entry.system ~= nil then deps.destroySystem(entry.system) end'''))
