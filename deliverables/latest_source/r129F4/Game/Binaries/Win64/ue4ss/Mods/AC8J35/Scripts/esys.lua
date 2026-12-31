local ESYS = {}
local targetLists = { "TargetCandidates", "UnTargetableCandidates", "MainTargetObjects",
    "SubTargetObjects", "AllyGameObjects" }
local green = { R = 0.1, G = 1.0, B = 0.16, A = 1.0 }
local radius = 10

local function read(callback, ...)
    local ok, value = pcall(callback, ...)
    if ok then return value end
end

local function same(valid, first, second)
    return valid(first) and valid(second) and first:GetAddress() == second:GetAddress()
end

local function battlePlane(valid, controller)
    if not valid(controller) or not controller:IsLocalController() then return end
    local plane = controller:K2_GetPawn()
    if valid(plane) and plane:GetClass():GetFName():ToString() == "BP_PlayerPlane_J350001_j35_C"
        and plane:GetFullName():find("/Game/Maps/Ingame/", 1, true)
        and plane:IsAlive() and not plane:IsActorBeingDestroyed() then
        return plane
    end
end

local function isAirUnit(actor)
    return actor:IsAir()
end

local function collect(valid, plane)
    local targets, seen = {}, {}
    local level = plane:GetOuter()
    local function add(actor)
        if not valid(actor) or same(valid, actor, plane) then return end
        local address = actor:GetAddress()
        if seen[address] or actor:IsActorBeingDestroyed() or not actor:IsAlive()
            or not actor:IsActivated() or read(isAirUnit, actor) ~= true then return end
        seen[address] = true
        targets[#targets + 1] = actor
    end

    local selection = read(function() return plane.PlayerWeaponActivator.CachedTargetSelection end)
    if valid(selection) then
        for _, name in ipairs(targetLists) do
            local list = read(function() return selection[name] end)
            if list and list:IsValid() then
                for i = 1, list:GetArrayNum() do add(list[i]) end
            end
        end
    end

    -- Also observe active combat actors outside the current targeting cache.
    for _, actor in ipairs(FindAllOf("LiveGameObject") or {}) do
        if valid(actor) and (actor.bIsEnemy == true or actor.bIsAlly == true)
            and (same(valid, actor:GetOuter(), level)
                or actor:GetFullName():find("/Game/Maps/Ingame/", 1, true)) then
            local class = actor:GetClass():GetFName():ToString():lower()
            if not class:find("plwp_", 1, true) and not class:find("missile", 1, true) then
                add(actor)
            end
        end
    end
    return targets
end

-- Each side covers both corners, with a full stroke-width overlap.
local thickness = 2
-- Tiny bias keeps pixel centers off the outer rasterization boundary.
local length = radius * math.sqrt(2) + 0.01
local offset = (length - thickness) / (2 * math.sqrt(2))
local pivot = { X = 0.5, Y = 0.5 }
local sides = {
    { offset, -offset, 45 }, { offset, offset, -45 },
    { -offset, offset, 45 }, { -offset, -offset, -45 },
}

function ESYS.drawDiamond(hud, x, y, texture)
    x, y = math.floor(x + 0.5), math.floor(y + 0.5)
    for _, side in ipairs(sides) do
        hud:DrawTexture(texture, x + side[1] - length / 2, y + side[2] - thickness / 2,
            length, thickness, 0, 0, 1, 1, green, 2, 1, false, side[3], pivot)
    end
end

function ESYS.install(valid, load, currentEngine)
    local white = load("/Engine/EngineResources/WhiteSquareTexture", false)
    local plane, targets, refreshAt = nil, {}, 0
    local lastError, sessionLogged, startedAt, firstScan
    local function draw(hud, width, height)
        if width <= 0 or height <= 0 then return end
        local controller = hud:GetOwningPlayerController()
        local current = battlePlane(valid, controller)
        if not same(valid, current, plane) then
            startedAt,firstScan=nil,true
            plane, targets, refreshAt, sessionLogged = current, {}, 0, false
        end
        if not valid(plane) then return end

        local gameplay = StaticFindObject("/Script/Engine.Default__GameplayStatics")
        local now = gameplay:GetTimeSeconds(plane)
        if not startedAt or now<startedAt then
            startedAt,targets,firstScan,refreshAt=now,{},true,0
        end
        if now-startedAt<3 then return end
        if now >= refreshAt or now < refreshAt - 0.25 then
            if firstScan then print("[J35 ESYS] first scan begin\n") end
            targets = collect(valid, plane)
            if firstScan then print("[J35 ESYS] first scan complete\n");firstScan=false end
            refreshAt = now + 0.25
        end

        local camera = controller.PlayerCameraManager
        if not valid(camera) then return end
        local eye, rotation = camera:GetCameraLocation(), camera:GetCameraRotation()
        local pitch, yaw = math.rad(rotation.Pitch), math.rad(rotation.Yaw)
        local forwardX = math.cos(pitch) * math.cos(yaw)
        local forwardY = math.cos(pitch) * math.sin(yaw)
        local forwardZ = math.sin(pitch)
        local drawn = 0
        for _, actor in ipairs(targets) do
            if valid(actor) and actor:IsAlive() and actor:IsActivated() and not actor:IsActorBeingDestroyed()
                and read(isAirUnit, actor) == true then
                local point = read(function() return actor:GetLeadPoint() end) or actor:K2_GetActorLocation()
                local depth = (point.X - eye.X) * forwardX + (point.Y - eye.Y) * forwardY
                    + (point.Z - eye.Z) * forwardZ
                if depth > 0 then
                    local screen = hud:Project(point, false)
                    if screen.X >= radius and screen.X <= width - radius
                        and screen.Y >= radius and screen.Y <= height - radius then
                        ESYS.drawDiamond(hud, screen.X, screen.Y, white)
                        drawn = drawn + 1
                    end
                end
            end
        end
        if not sessionLogged and #targets > 0 then
            print(("[AC8J35 ESYS] observing %d actors, %d on screen\n"):format(#targets, drawn))
            sessionLogged = true
        end
    end

    local lastHud,hookSeen
    if currentEngine then
        local pool,owner,canvas,nextSearch={},nil,nil,0
        local adapter={used=0}
        function adapter:GetOwningPlayerController() return self.pc end
        function adapter:Project(point)
            local out={}
            if self.pc:ProjectWorldLocationToScreen(point,out,false) then return out end
            return {X=-100,Y=-100}
        end
        function adapter:DrawTexture(tex,x,y,w,h,u,v,uw,vh,color,blend,scale,scaled,angle)
            if self.used>=256 then return end
            local i=self.used+1
            local item=pool[i]
            if not item then
                local img=StaticConstructObject(StaticFindObject("/Script/UMG.Image"),canvas:GetOuter(),FName("None"),0,0)
                assert(valid(img),"image")
                img:SetVisibility(1)
                img:SetBrushFromTexture(tex,false)
                img:SetColorAndOpacity(color)
                img:SetRenderTransformAngle(angle)
                local slot=canvas:AddChildToCanvas(img)
                assert(valid(slot),"slot")
                item={img=img,slot=slot}
                pool[i]=item
                if i==4 then print("[J35 ESYS] UMG diamond created\n") end
            end
            item.slot:SetSize({X=w*self.sx,Y=h*self.sy})
            item.slot:SetPosition({X=x*self.sx,Y=y*self.sy})
            item.img:SetVisibility(3)
            self.used=i
        end
        local function reset()
            for _,item in ipairs(pool) do
                if valid(item.img) then pcall(function() item.img:RemoveFromParent() end) end
            end
            pool,owner,canvas,nextSearch={},nil,nil,0
        end
        local function update()
            local engine=currentEngine()
            if not valid(engine) or not valid(engine.GameViewport) then reset();return end
            local gs=StaticFindObject("/Script/Engine.Default__GameplayStatics")
            local pc=gs:GetPlayerController(engine.GameViewport,0)
            local a=battlePlane(valid,pc)
            if not valid(a) then
                if owner then reset() end
                return
            end
            local now=gs:GetTimeSeconds(a)
            if lastHud and now>=lastHud and now-lastHud<0.25 and same(valid,a,plane) then return end
            if owner and (not same(valid,a,owner) or not valid(canvas) or not canvas:IsVisible()) then reset() end
            local layout=StaticFindObject("/Script/UMG.Default__WidgetLayoutLibrary")
            local size=layout:GetViewportSize(a)
            if size.X<=0 or size.Y<=0 then return end
            local slate=StaticFindObject("/Script/UMG.Default__SlateBlueprintLibrary")
            if not canvas then
                if now<nextSearch and nextSearch-now<=3 then return end
                nextSearch=now+3
                local best=0
                for _,c in ipairs(FindAllOf("CanvasPanel") or {}) do
                    if valid(c) and c:IsVisible() and same(valid,c:GetOwningPlayer(),pc) then
                        local n=c:GetFullName():lower()
                        local dim=slate:GetLocalSize(c:GetCachedGeometry())
                        if dim.X>500 and dim.Y>300 and math.abs(dim.X/dim.Y-size.X/size.Y)<0.05 then
                            local score=dim.X*dim.Y*((n:find("hud") or n:find("battle")) and 2 or 1)
                            if score>best then canvas,best=c,score end
                        end
                    end
                end
                if not canvas then print("[J35 ESYS] waiting for player canvas\n");return end
                owner=a
                print("[J35 ESYS] canvas "..canvas:GetFullName().."\n")
            end
            local dim=slate:GetLocalSize(canvas:GetCachedGeometry())
            adapter.pc,adapter.sx,adapter.sy=pc,dim.X/size.X,dim.Y/size.Y
            draw(adapter,size.X,size.Y)
        end
        LoopInGameThreadWithDelay(33,function()
            adapter.used=0
            local ok,err=pcall(update)
            if not ok then
                if err~=lastError then print("[J35 ESYS] UMG "..tostring(err).."\n");lastError=err end
                reset()
            end
            for i=adapter.used+1,#pool do
                if valid(pool[i].img) then pool[i].img:SetVisibility(1) end
            end
            return false
        end)
    end
    RegisterHook("/Script/Engine.HUD:ReceiveDrawHUD", function(context, sizeX, sizeY)
        local ok, err = pcall(function()
            if not hookSeen then print("[J35 ESYS] HUD callback\n");hookSeen=true end
            draw(context:get(), sizeX:get(), sizeY:get())
            if valid(plane) and not firstScan then
                lastHud=StaticFindObject("/Script/Engine.Default__GameplayStatics"):GetTimeSeconds(plane)
            end
        end)
        if not ok and err ~= lastError then
            lastError = err
            print("[AC8J35 ESYS] HUD: " .. tostring(err) .. "\n")
        end
    end)
    print("[AC8J35 ESYS] v1.1-esys.2 HUD hook registered\n")
end

return ESYS
