-- Per-aircraft fixed rail pair. Native SWP components keep their skeletons,
-- animation graph, sockets, visibility, tick and attached weapon hierarchy.
return function(load,valid)
 local identity={Translation={X=23.14,Y=0,Z=-39},Rotation={X=0,Y=0,Z=0,W=1},Scale3D={X=1,Y=1,Z=0.4}}
 local function mask(node)
    node:SetRenderInMainPass(false)
    node:SetRenderInDepthPass(false)
    node:SetCastShadow(false)
    node:SetCastHiddenShadow(false)
    node:SetVisibleInRayTracing(false)
    node:SetAffectDistanceFieldLighting(false)
 end
 local function attach(actor,body)
    local mesh=load("/Game/Mods/AC8J35/SPRack/SM_J35_SP_Rails",false)
    local mat=load("/Game/Mods/AC8J35/Materials/MI_J35_Default",false)
    local class=StaticFindObject("/Script/Engine.StaticMeshComponent")
    assert(valid(mesh) and valid(class) and valid(mat),"rail assets")
    local rail
    if not valid(rail) then
        rail=actor:AddComponentByClass(class,true,identity,false)
        assert(valid(rail),"rail component")
    end
    rail:SetCollisionEnabled(0)
    assert(rail:K2_AttachToComponent(body,FName("None"),0,0,0,false)~=false)
    rail:SetRelativeScale3D(identity.Scale3D)
    rail:K2_SetRelativeLocation(identity.Translation,false,{},true)
    assert(rail:SetStaticMesh(mesh)~=false or valid(rail.StaticMesh))
    rail:SetMaterial(0,mat)
    print("[J35SP] attached "..actor:GetFullName().."\n")
 end
 local retry,nextSweep={},0
 local function update(actor,kind)
    local body=actor.PlaneBodyMesh
    if not valid(body) then return end
    local found=false
    for i=0,body:GetNumChildrenComponents()-1 do
        local child=body:GetChildComponent(i)
        if valid(child) and child:GetClass():GetFName():ToString()=="StaticMeshComponent" then
            local mesh=child.StaticMesh
            if valid(mesh) and mesh:GetFName():ToString()=="SM_J35_SP_Rails" then found=true break end
        end
    end
    if not found then
        local now=os.clock()
        if now>=nextSweep then
            for key,deadline in pairs(retry) do if deadline<=now then retry[key]=nil end end
            nextSweep=now+5
        end
        local key=actor:GetFullName().."@"..actor:GetAddress()
        if now>=(retry[key] or 0) then
            retry[key]=now+2
            local ok,err=pcall(attach,actor,body)
            if ok then retry[key]=nil
            else print("[J35SP] rail retry delayed "..tostring(err).."\n") end
        end
    end
    if kind=="Display" then return end
    for i=1,6 do
        local n=actor["SWP"..i]
        if valid(n) and valid(n.SkeletalMesh) and n.SkeletalMesh:GetFName():ToString()=="SK_PP0021_su57_SWP"..i then
            if n.bRenderInMainPass~=false or n.bRenderInDepthPass or n.CastShadow or n.bCastHiddenShadow then
                mask(n)
            end
        end
    end
 end
 local previous
 return function(actor,kind)
    local ok,err=pcall(update,actor,kind)
    if not ok and previous~=err then print("[J35SP] "..tostring(err).."\n") end
    previous=err
 end,mask
end
