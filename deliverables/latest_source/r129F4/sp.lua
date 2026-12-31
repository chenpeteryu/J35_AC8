return function(createRails,createScene,createSpecial)
 local function valid(x) return x~=nil end
 local function name(s) return {GetFName=function()return {ToString=function()return s end} end} end
 local serial=0
 local function node(mesh,sk)
    serial=serial+1
    local id=serial
    local n={children={},CastShadow=true,bCastHiddenShadow=false,bRenderInMainPass=true,bRenderInDepthPass=true,bVisibleInRayTracing=true,bAffectDistanceFieldLighting=true,bHiddenInGame=false,RelativeScale3D={X=1,Y=1,Z=1}}
    if sk then n.SkeletalMesh=name(mesh) elseif mesh then n.StaticMesh=name(mesh) end
    function n:GetFullName()return "J35."..id end
    function n:GetAddress()return id end
    function n:GetClass()return name(sk and "SkeletalMeshComponent" or "StaticMeshComponent") end
    function n:GetChildComponent(i)return self.children[i+1] end
    function n:GetNumChildrenComponents()return #self.children end
    function n:SetHiddenInGame(x,prop)assert(not prop) self.bHiddenInGame=x end
    function n:GetAttachParent()return self.parent end
    function n:IsVisible()return self.visible~=false end
    function n:K2_SetWorldLocation(w)assert(w.Y==0);self.centered=w end
    function n:K2_GetComponentLocation()return self.centered or {X=23,Y=26,Z=-62} end
    function n:GetAttachSocketName()return {ToString=function()return self.parent==actor and "None" or (mesh=="SM_w_sasm_r0" and "SOC_Swp_2001" or "SOC_Swp_3001") end}end
    function n:K2_SetRelativeTransform(t)self.t=t end
    function n:K2_SetWorldLocationAndRotation(w,r)self.world=w end
    function n:K2_GetComponentRotation()return {} end
    function n:SetVisibility(x)self.visible=x end
    function n:K2_GetComponentToWorld()return {} end
    function n:SetCollisionEnabled(x)self.collision=x end
    function n:K2_AttachToComponent(p)self.parent=p table.insert(p.children,self) return true end
    function n:K2_SetRelativeLocation(v)self.pos=v end
    function n:SetStaticMesh(m)self.StaticMesh=m return true end
    function n:SetMaterial(i,m)self.material=m end
    function n:SetRelativeScale3D(v)self.RelativeScale3D=v end
    for method,k in pairs({SetRenderInMainPass="bRenderInMainPass",SetRenderInDepthPass="bRenderInDepthPass",SetCastShadow="CastShadow",SetCastHiddenShadow="bCastHiddenShadow",SetVisibleInRayTracing="bVisibleInRayTracing",SetAffectDistanceFieldLighting="bAffectDistanceFieldLighting"}) do
        n[method]=function(self,v)self[k]=v end
    end
    return n
 end
 FName=function(s)return s end
 StaticFindObject=function()return {TransformLocation=function(_,_,v)return v end,InverseTransformLocation=function(_,_,p)return p end} end
 local rails,mask,mount=createRails(function(path)return name(path:match("[^/]+$"))end,valid)
 local scene,cleanup=createScene(valid,mask)
 local special=createSpecial(valid,.5,mount)
 local actor=node()
 actor.RootComponent=actor
 actor.PlaneBodyMesh=node()
 actor.WeaponMeshBase=node()
 actor.children={actor.PlaneBodyMesh,actor.WeaponMeshBase}
 function actor:AddComponentByClass()return node()end
 local configs={GetArrayNum=function()return 4 end}
 for i,k in ipairs({"BP_PL10_C","BP_XSWL_C","BP_AESM_C","BP_NUKE_C"})do
    configs[i]={WeaponClassDefaultObject={GetClass=function()return name(k)end}}
 end
 actor.PlayerWeaponActivator={EquippedWeapons={Configs=configs}}
 for i=1,6 do
    local r=node("SK_PP0021_su57_SWP"..i,true)
    actor["SWP"..i]=r
    r:K2_AttachToComponent(actor.WeaponMeshBase)
 end
 local a=node("SM_w_sasm_r0")
 local x=node("SM_w_eml_x0")
 local unrelated=node("SM_other")
 a:K2_AttachToComponent(actor.SWP4)
 x:K2_AttachToComponent(actor.PlaneBodyMesh)
 unrelated:K2_AttachToComponent(actor.SWP5)
 local entry={}
 actor.GetGameTimeSinceCreation=function()return 0 end
 for round=1,3 do
    local bomb=node("SM_w_lacm_a0_Closed")
    bomb:K2_AttachToComponent(actor.SWP5)
    local second=node("SM_w_lacm_a0_Closed");second:K2_AttachToComponent(actor.SWP6)
    for slot=0,2 do
        actor.PlayerWeaponActivator.XSWLSelectedWeaponSlotV1=slot
        rails(actor,"Player")
        special(actor,entry,slot==0)
        assert(entry.visualSelectedClass==({"BP_XSWL_C","BP_AESM_C","BP_NUKE_C"})[slot+1])
        assert(a.bHiddenInGame==(slot~=1) and bomb.bHiddenInGame==(slot~=2))
        for i=1,6 do
            local r=actor["SWP"..i]
            assert(not r.bRenderInMainPass and not r.bRenderInDepthPass and not r.CastShadow and not r.bHiddenInGame)
        end
        assert(#actor.PlaneBodyMesh.children==1)
        if slot==2 then
            local st=entry.stations[actor.SWP5:GetAddress().."/SOC_Swp_3001"]
            assert(st.rail.parent==actor.SWP5 and st.rail.world.Z==-43 and st.visible)
        end
    end
    assert(second.bHiddenInGame and bomb.centered.Y==0)
    actor.SWP6.children={}
    local z=-62
    bomb.K2_GetComponentLocation=function()return {X=23,Y=0,Z=z} end
    for _,depth in ipairs({-62,-65,-90,-120,-120,-90,-62}) do
        z=depth
        special(actor,entry,false) -- no setter available, any teleport fails
    end
    z=-118
    actor.PlayerWeaponActivator.XSWLSelectedWeaponSlotV1=0
    special(actor,entry,false)
    z=-86
    actor.PlayerWeaponActivator.XSWLSelectedWeaponSlotV1=1
    special(actor,entry,true)
    z=-117
    actor.PlayerWeaponActivator.XSWLSelectedWeaponSlotV1=2
    special(actor,entry,false)
    assert(entry.stations[actor.SWP5:GetAddress().."/SOC_Swp_3001"].visible)
    local nested=node("SM_WR_lacm_a1")
    nested:K2_AttachToComponent(bomb)
    scene(actor) scene(actor)
    assert(not nested.bRenderInDepthPass and not nested.CastShadow)
    assert(not bomb.bRenderInMainPass and not bomb.bRenderInDepthPass and not bomb.CastShadow)
    assert(unrelated.bRenderInMainPass and a.bRenderInMainPass and x.bRenderInMainPass)
    scene(actor,true)
    assert(bomb.bRenderInMainPass and bomb.bRenderInDepthPass and bomb.CastShadow)
    assert(nested.bRenderInDepthPass and nested.CastShadow)
    cleanup({})
    for i,c in ipairs(actor.SWP5.children) do if c==bomb then table.remove(actor.SWP5.children,i) break end end
    special(actor,entry,false)
    assert(#actor.SWP5.children==2 and actor.SWP5.children[1]==unrelated and actor.SWP5.children[2].world.Z==-43 and entry.stations[actor.SWP5:GetAddress().."/SOC_Swp_3001"].visible)
    actor.SWP4.bRenderInMainPass=true
 end
 local active="BP_PL10_C"
 configs[2]={WeaponClassDefaultObject={GetClass=function()return name(active)end}}
 actor.PlayerWeaponActivator.XSWLSelectedWeaponSlotV1=0
 for i=1,4 do
    local m=node("SM_PL10")
    m:K2_AttachToComponent(actor.PlaneBodyMesh)
    function m:GetAttachSocketName()return {ToString=function()return "SOC_Msl_0"..i end}end
 end
 special(actor,entry,false)
 for i=1,4 do
    local r=entry.stations[actor.PlaneBodyMesh:GetAddress().."/SOC_Msl_0"..i].rail
    assert(r.world.Z==-52 and r.RelativeScale3D.Z==0.65)
 end
 print("PASS four PL10 rails")
 print("PASS swaps, reload, 3 cinematic cycles")
end

