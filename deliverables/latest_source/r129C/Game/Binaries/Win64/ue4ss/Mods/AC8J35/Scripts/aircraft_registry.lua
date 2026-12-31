-- F43: game-thread discovery. Never keep a UObject obtained in a creation callback.
return function(valid,live,getEngine,onPlayer)
    local registry={Player={},Display={},scans=0,probes=0}
    local statics,owner,lastMode,nextSweep,dirty=nil,nil,nil,0,true
    local playerClass="BP_PlayerPlane_J350001_j35_C"
    local function pawn()
        local engine=getEngine()
        if not valid(engine) or not valid(engine.GameViewport) then return end
        if not valid(statics) then statics=StaticFindObject("/Script/Engine.Default__GameplayStatics") end
        if not valid(statics) then return end
        local pc=statics:GetPlayerController(engine.GameViewport,0)
        if not valid(pc) then return end
        local p=pc:K2_GetPawn()
        if live(p) then
            local name=p:GetClass():GetFName():ToString()
            if name:find("BP_PlayerPlane_",1,true)==1 then return p,name end
        end
    end
    local function controlled(p)
        return p~=nil and live(p) and p:IsPlayerControlled() and p:IsLocallyControlled()
    end
    function registry.player()
        if controlled(owner) then return owner end
    end
    function registry.invalidate() dirty=true end
    local function collect(kind)
        registry.scans=registry.scans+1
        local out={}
        for _,a in ipairs(FindAllOf("BP_"..kind.."Plane_J350001_j35_C") or {}) do
            if live(a) then out[#out+1]=a end
        end
        return out
    end
    function registry.poll(now)
        registry.probes=registry.probes+1
        local ok,p,c=pcall(pawn)
        if not ok then p,c=nil,nil end
        local mode=c==playerClass and "J35" or (c and "other" or "unpossessed")
        local selected=mode=="J35" and p or nil
        if dirty or mode~=lastMode or now>=nextSweep or (owner and not live(owner)) then
            local players,display=collect("Player"),collect("Display")
            registry.Player,registry.Display=players,display
            dirty=false
            nextSweep=now+(mode=="other" and 5 or 1)
        end
        if selected then
            local found=false
            for _,a in ipairs(registry.Player) do
                if live(a) and a:GetAddress()==selected:GetAddress() then found=true break end
            end
            if not found then table.insert(registry.Player,selected) end
        elseif not c then
            for _,a in ipairs(registry.Player) do
                if controlled(a) then selected=a break end
            end
        end
        if owner and (not live(owner) or (selected and owner:GetAddress()~=selected:GetAddress()) or mode=="other") then
            owner=nil
            if registry.release then registry.release() end
        end
        if selected and controlled(selected) then owner=selected end
        registry.mode=mode
        if lastMode~=mode then
            print("[F43 fleet] "..mode.." probes="..registry.probes.." scans="..registry.scans.."\n")
            lastMode=mode
        end
        for _,a in ipairs(registry.Player) do
            if live(a) then
                local success,err=pcall(onPlayer,a)
                if not success and err~=registry.error then print("[F43 discover] "..tostring(err).."\n") end
                registry.error=not success and err or nil
            end
        end
    end
    return registry
end
