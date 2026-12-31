local callback, now, scans = nil, 0, 0
local level, lines = { GetAddress = function() return 100 end }, {}
local function param(value) return { get = function() return value end } end
local function actor(id, x, y, class, path)
    local object = {
        alive = true,
        air = true,
        IsAir = function(self) return self.air end,
        bIsEnemy = true,
        IsAlive = function(self) return self.alive end,
        IsActivated = function() return true end,
        IsActorBeingDestroyed = function() return false end,
        GetAddress = function() return id end,
        GetOuter = function() return level end,
        GetFullName = function() return path or "/Game/Maps/Ingame/Mission008/PL_Mission008.Actor" end,
        GetClass = function() return { GetFName = function()
            return { ToString = function() return class or "BP_Target_C" end }
        end } end,
        GetLeadPoint = function() return { X = x, Y = y, Z = 100 } end,
    }
    return object
end

local near = actor(2, 80000, 140)
local far = actor(3, 920000, 210)
local behind = actor(4, -100, 290)
local offscreen = actor(5, 100, 999)
local destroyed = actor(6, 100, 300)
destroyed.alive = false
local plane = actor(1, 0, 0, "BP_PlayerPlane_J350001_j35_C")
local ground = actor(7, 40000, 110)
local ship = actor(10, 20000, 320)
local unknown = actor(11, 9000, 440)
ground.air, ship.air, unknown.IsAir = false, false, nil
local candidates = { ground, unknown, near, behind, offscreen, destroyed, IsValid = function() return true end,
    GetArrayNum = function(self) return #self end }
plane.PlayerWeaponActivator = { CachedTargetSelection = { TargetCandidates = candidates } }
local pawn = plane
local camera = {
    GetCameraLocation = function() return { X = 0, Y = 0, Z = 0 } end,
    GetCameraRotation = function() return { Pitch = 0, Yaw = 0 } end,
}
local controller = {
    IsLocalController = function() return true end,
    K2_GetPawn = function() return pawn end,
    PlayerCameraManager = camera,
}
local hud = {
    GetOwningPlayerController = function() return controller end,
    Project = function(_, point) return { X = point.Y, Y = point.Z } end,
    DrawTexture = function(_, texture, x, y, w, h, u, v, du, dv, color, blend, scale, move, angle, pivot)
        assert(texture == "/Engine/EngineResources/WhiteSquareTexture")
        assert(color.G == 1 and h == 2 and math.abs(w - math.sqrt(200) - 0.01) < 1e-6)
        assert(pivot.X == 0.5 and pivot.Y == 0.5 and scale == 1 and not move)
        lines[#lines + 1] = {x + w / 2, y + h / 2, angle}
    end,
}

function StaticFindObject() return { GetTimeSeconds = function() return now end } end
function FindAllOf(class)
    assert(class == "LiveGameObject")
    scans = scans + 1
    return { near, far, plane, ship, unknown }
end
function RegisterHook(path, fn)
    assert(path == "/Script/Engine.HUD:ReceiveDrawHUD")
    callback = fn
end

esys.install(function(object) return object ~= nil end, function(path) return path end)
local function render()
    lines = {}
    callback(param(hud), param(640), param(360))
    return #lines
end

assert(render()==0 and scans==0)
now=3
assert(render() == 8 and scans == 1)
for index, x in ipairs({140, 210}) do
    for i, signs in ipairs({{1,-1}, {1,1}, {-1,1}, {-1,-1}}) do
        local side = lines[(index - 1) * 4 + i]
        local offset = 5 - 0.995 / math.sqrt(2)
        assert(math.abs(side[1] - x - signs[1] * offset) < 1e-6)
        assert(math.abs(side[2] - 100 - signs[2] * offset) < 1e-6)
        assert(side[3] == -45 * signs[1] * signs[2])
    end
end
now = 3.1
assert(render() == 8 and scans == 1)
near.air = false
assert(render() == 4)
near.air = true
near.alive = false
assert(render() == 4)
pawn = actor(8, 0, 0, "BP_PlayerPlane_PP0005_f22a_C")
assert(render() == 0)
pawn = actor(9, 0, 0, "BP_PlayerPlane_J350001_j35_C", "/Game/Maps/Hangar/X.Actor")
assert(render() == 0)
pawn = plane
now = 0
assert(render()==0 and scans==1)
now=3
assert(render() == 4 and scans == 2)
print("PASS ESYS air-only, unknown classes, scope, scan cadence, deduplication, clipping, lifecycle and fixed screen size")

local tick,count,visible=nil,0,0
local find=FindAllOf
function LoopInGameThreadWithDelay(ms,fn) assert(ms==33);tick=fn end
function FName(x) return x end
function controller:GetAddress() return 12 end
function controller:ProjectWorldLocationToScreen(p,out)
    out.X,out.Y=p.Y,p.Z
    return true
end
local noop=function()end
local size=function()return {X=640,Y=360} end
local canvas={GetOuter=noop,GetCachedGeometry=noop,IsVisible=function()return true end,
    GetFullName=function()return "HUD" end,GetOwningPlayer=function()return controller end,
    AddChildToCanvas=function()return {SetSize=noop,SetPosition=noop} end}
function FindAllOf(k)if k=="CanvasPanel" then return {canvas} end return find(k) end
function StaticFindObject()return {GetLocalSize=size,GetViewportSize=size,
    GetPlayerController=function()return controller end,GetTimeSeconds=function()return now end} end
function StaticConstructObject()
    count=count+1
    return {SetVisibility=function(self,v)self.on=v==3 end,SetBrushFromTexture=noop,
        SetColorAndOpacity=noop,SetRenderTransformAngle=noop,RemoveFromParent=function()count=count-1 end}
end
esys.install(function(o)return o~=nil end,function(p)return p end,function()return {GameViewport={}} end)
tick();assert(count==0);now=7;tick();assert(count==4);tick();assert(count==4)
pawn=nil;tick();assert(count==0)
print("PASS UMG fallback without HUD, pool and cleanup")
