-- One rail per station, attached to the same native socket as the store.
return function(load,valid)
 local function mask(node)
    node:SetRenderInMainPass(false)
    node:SetRenderInDepthPass(false)
    node:SetCastShadow(false)
    node:SetCastHiddenShadow(false)
    node:SetVisibleInRayTracing(false)
    node:SetAffectDistanceFieldLighting(false)
 end

 local function mount(actor,parent,socket,pos,scale)
    local mesh=load("/Game/Mods/AC8J35/SPRack/SM_J35_SP_Rails",false)
    local mat=load("/Game/Mods/AC8J35/Materials/MI_J35_Default",false)
    local class=StaticFindObject("/Script/Engine.StaticMeshComponent")
    assert(valid(mesh) and valid(class) and valid(mat),"rail assets")
    local t={Translation=pos,Rotation={X=0,Y=0,Z=0,W=1},Scale3D={X=scale,Y=scale,Z=scale}}
    local rail=actor:AddComponentByClass(class,true,t,false)
    assert(valid(rail),"rail creation")
    local ok,err=pcall(function()
        rail:SetCollisionEnabled(0)
        assert(rail:K2_AttachToComponent(parent,socket,0,0,0,false)~=false)
        rail:K2_SetRelativeTransform(t,false,{},true)
        assert(rail:SetStaticMesh(mesh)~=false or valid(rail.StaticMesh))
        rail:SetMaterial(0,mat)
    end)
    if not ok then pcall(function() rail:K2_DestroyComponent(actor) end) error(err) end
    return rail
 end
 local function update(actor,kind)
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
 end,mask,mount
end
