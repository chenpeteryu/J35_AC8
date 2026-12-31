return function(valid,mask)
 local snapshots={}
 local function cleanup(live)
    for key in pairs(snapshots) do if not live[key] then snapshots[key]=nil end end
 end
 local known={sm_w_lacm_a0_closed=true,sm_w_lacm_r0_closed=true,sm_wr_lacm_r0=true,sm_wr_lacm_a1=true,sk_wr_lacm_r0=true,sk_wr_lacm_a1=true}
 local function inspect(n,key,states,restore)
    local kind=n:GetClass():GetFName():ToString()
    local mesh
    if kind=="StaticMeshComponent" then mesh=n.StaticMesh
    elseif kind=="SkeletalMeshComponent" then mesh=n.SkeletalMesh end
    if not valid(mesh) then return end
    local name=mesh:GetFName():ToString():lower()
    local id=n:GetFullName()
    local old=states[id]
    if restore or not known[name] then
        if old and old.addr==n:GetAddress() then
            n:SetRenderInMainPass(old.main)
            n:SetRenderInDepthPass(old.depth)
            n:SetCastShadow(old.shadow)
            n:SetCastHiddenShadow(old.hidden)
            n:SetVisibleInRayTracing(old.ray)
            n:SetAffectDistanceFieldLighting(old.field)
            states[id]=nil
        end
        return
    end
    if not old or old.addr~=n:GetAddress() or old.name~=name then
        states[id]={addr=n:GetAddress(),name=name,main=n.bRenderInMainPass~=false,depth=n.bRenderInDepthPass~=false,
            shadow=n.CastShadow==true,hidden=n.bCastHiddenShadow==true,ray=n.bVisibleInRayTracing~=false,field=n.bAffectDistanceFieldLighting~=false}
        print("[J35TAIL] cinematic "..key.." "..name.." "..id.."\n")
    end
    if n.bRenderInMainPass~=false or n.bRenderInDepthPass or n.CastShadow or n.bCastHiddenShadow or n.bVisibleInRayTracing or n.bAffectDistanceFieldLighting then mask(n) end
 end
 return function(actor,restore)
    local key=actor:GetFullName()
    if restore and not snapshots[key] then return end
    local states=snapshots[key] or {}
    snapshots[key]=states
    for _,k in ipairs({"SWP1","SWP2","SWP3","SWP4","SWP5","SWP6","WeaponMeshBase"}) do
        local parent=actor[k]
        if valid(parent) then
            for i=0,parent:GetNumChildrenComponents()-1 do
                local n=parent:GetChildComponent(i)
                if valid(n) then
                    inspect(n,k,states,restore)
                    if k~="WeaponMeshBase" and n:GetNumChildrenComponents()>0 then
                        for j=0,n:GetNumChildrenComponents()-1 do
                            local child=n:GetChildComponent(j)
                            if valid(child) then inspect(child,k,states,restore) end
                        end
                    end
                end
            end
        end
    end
    if not next(states) then snapshots[key]=nil end
 end,cleanup
end
