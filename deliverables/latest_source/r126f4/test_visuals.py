from pathlib import Path
import sys

source = Path(__file__).resolve().parent
sys.path.insert(0, str(source.parents[2] / "tools/lua_test"))
from lupa import LuaRuntime

scripts = next((source / "Game").rglob("AC8J35/Scripts"))
lua = LuaRuntime()
lua.execute(r"""
function testGear(create)
    local tick
    LoopInGameThreadWithDelay = function(_, f) tick = f end
    FName = function(s) return s end
    StaticFindObject = function() return true end
    local function mesh()
        local self = {visible=true, bHiddenInGame=false}
        function self:SetVisibility(flag) self.visible = flag end
        function self:SetHiddenInGame(flag) self.bHiddenInGame = flag end
        return self
    end
    local clip = mesh()
    for _, method in ipairs({"K2_AttachToComponent","SetCollisionEnabled","SetSkeletalMeshAsset",
        "SetAnimationMode","SetAnimation","Stop"}) do clip[method] = function() end end
    function clip:SetPosition(time) self.time = time end
    local actor = {LandingGearOnMesh=mesh(), LandingGearOffMesh=mesh(),rate=1}
    function actor:GetAddress() return 1 end
    function actor:GetGearDownRate() return self.rate end
    function actor:AddComponentByClass() return clip end
    local watch = create(function() return {GetPlayLength=function() return 4 end} end,
        function(o) return o ~= nil end)
    watch(actor)
    tick()
    assert(not actor.LandingGearOnMesh.bHiddenInGame)
    actor.rate=0.75
    tick()
    assert(clip.visible and clip.time==3 and actor.LandingGearOnMesh.bHiddenInGame)
    actor.LandingGearOnMesh.bHiddenInGame=false
    actor.rate=0.25
    tick()
    assert(clip.visible and clip.time==1 and actor.LandingGearOnMesh.bHiddenInGame)
    actor.rate=0
    tick()
    assert(not clip.visible and actor.LandingGearOnMesh.bHiddenInGame)
    actor.rate=1
    tick()
    assert(not actor.LandingGearOnMesh.bHiddenInGame)
end

function testHangar(create)
    StaticFindObject=function() return {InverseTransformLocation=function(_,_,p) return p end} end
    local function node(name,x,y)
        local component={RelativeScale3D={X=1,Y=1,Z=1},visible=true}
        component.StaticMesh={GetFName=function() return {ToString=function() return name end} end}
        function component:K2_GetComponentLocation() return {X=x,Y=y,Z=0} end
        function component:GetNumChildrenComponents() return 0 end
        function component:SetRelativeScale3D(scale) self.RelativeScale3D=scale end
        function component:SetVisibility(visible) self.visible=visible end
        function component:IsVisible() return self.visible end
        function component:GetFullName() return name end
        function component:SetStaticMesh(asset) self.StaticMesh=asset end
        return component
    end
    local tail=node("SM_WR_lacm_r0",-550,10)
    local cart=node("SM_WR_lacm_r0",-10,230)
    local eml=node("SM_w_eml_x0",0,230)
    local other=node("SM_w_eml_x0",0,0)
    local lacm=node("SM_w_lacm_a0_Closed",0,230)
    local aesm=node("SM_w_sasm_r0",0,230)
    local tailRound=node("SM_w_msl_r0",-500,0)
    local items={tail,cart,eml,other,lacm,aesm,tailRound}
    local actor={RootComponent={GetNumChildrenComponents=function() return #items end,
        GetChildComponent=function(_,i) return items[i+1] end},
        PlaneBodyMesh={K2_GetComponentToWorld=function() return {} end}}
    local update=create(function(path)
        return {GetFName=function() return {ToString=function() return path:match("[^/]+$") end} end}
    end,function(o) return o~=nil end)
    update(actor)
    update(actor)
    assert(not tail.visible and cart.visible and eml.RelativeScale3D.X==0.8)
    assert(other.RelativeScale3D.X==1)
    assert(lacm.StaticMesh:GetFName():ToString()=="SM_w_lacm_r0_Closed")
    assert(aesm.StaticMesh:GetFName():ToString()=="SM_w_iews_x0")
    assert(not tailRound.visible and cart.visible)
end

function testSelection(create)
    local serial = 0
    local function component(name)
        serial = serial + 1
        local id = serial
        local node = {bHiddenInGame=false,children={}}
        if name then
            node.StaticMesh={GetFName=function() return {ToString=function() return name end} end}
        end
        function node:GetAddress() return id end
        function node:GetAttachParent() return nil end
        function node:GetNumChildrenComponents() return #self.children end
        function node:GetChildComponent(index) return self.children[index+1] end
        function node:SetHiddenInGame(value, children)
            assert(children == false)
            self.bHiddenInGame = value
        end
        return node
    end
    local pl10, nuke, aesm, eml, neighbor = component("SM_PL10"), component("SM_w_lacm_a0_Closed"),
        component("SM_w_sasm_r0"), component("SM_w_eml_x0"), component("Unrelated")
    local root = component()
    root.children = {pl10,nuke,aesm,eml,neighbor}
    local configs = {}
    local classes = {"Gun", "BP_PL10_C", "BP_XSWL_C", "BP_NUKE_C"}
    for i,name in ipairs(classes) do
        configs[i] = {WeaponClassDefaultObject={GetClass=function()
            return {GetFName=function() return {ToString=function() return name end} end}
        end}}
    end
    function configs:GetArrayNum() return #self end
    local av = {XSWLSelectedWeaponSlotV1=0, EquippedWeapons={Configs=configs}}
    local actor = {RootComponent=root, PlaneBodyMesh={}, PlayerWeaponActivator=av}
    StaticFindObject = function() return nil end
    local update = create(function(object) return object ~= nil end, 0.75)
    local entry = {}
    update(actor, entry)
    assert(not pl10.bHiddenInGame and nuke.bHiddenInGame and eml.bHiddenInGame and not neighbor.bHiddenInGame)
    av.XSWLSelectedWeaponSlotV1=2
    update(actor, entry)
    assert(pl10.bHiddenInGame and not nuke.bHiddenInGame)
    local replacement = component("SM_w_msl_r0")
    replacement.bHiddenInGame=true
    root.children[1]=replacement
    update(actor, entry)
    assert(entry.hiddenMounts[pl10:GetAddress()] == nil)
    av.XSWLSelectedWeaponSlotV1=0
    update(actor, entry)
    assert(replacement.bHiddenInGame and nuke.bHiddenInGame)
    configs[4].WeaponClassDefaultObject.GetClass = function()
        return {GetFName=function() return {ToString=function() return "BP_AESM_C" end} end}
    end
    update(actor, entry)
    assert(aesm.bHiddenInGame)
    av.XSWLSelectedWeaponSlotV1=2
    update(actor, entry)
    assert(not aesm.bHiddenInGame and nuke.bHiddenInGame)
end

function testPl10(create)
    local function identity(_, _, value) return value end
    local km = {InverseTransformLocation=identity, TransformLocation=identity,
        InverseTransformRotation=identity, TransformRotation=identity}
    StaticFindObject=function() return km end
    FName=function(name) return name end
    local texture = {}
    local material = {GetAddress=function() return 200 end}
    function material:SetTextureParameterValue(parameter, asset)
        assert(parameter == "Basecolor" and asset == texture)
        self.texture=asset
    end
    local parent = {GetSocketTransform=function() return {} end}
    local mesh = {RelativeRotation={Pitch=0,Yaw=0,Roll=0}, location={X=0,Y=0,Z=-60}}
    mesh.StaticMesh = {GetFName=function() return {ToString=function() return "SM_w_msl_r0" end} end}
    function mesh:GetAddress() return 20 end
    function mesh:GetFullName() return "mounted PL10" end
    function mesh:GetMaterial() return self.material end
    function mesh:GetAttachParent() return parent end
    function mesh:GetAttachSocketName() return "Socket" end
    function mesh:K2_GetComponentRotation() return self.RelativeRotation end
    function mesh:K2_GetComponentLocation() return self.location end
    function mesh:K2_SetRelativeLocation(value) self.location=value end
    function mesh:K2_SetRelativeRotation(value) self.RelativeRotation=value end
    function mesh:GetNumChildrenComponents() return 0 end
    function mesh:IsVisible() return true end
    function mesh:CreateDynamicMaterialInstance()
        if not self.canCreateMaterial then error("simulated material failure") end
        self.material=material
        return material
    end
    local body={K2_GetComponentToWorld=function() return {} end}
    local actor={PlaneBodyMesh=body,RootComponent=mesh}
    local entry={}
    local update=create(function(path)
        if path:find("T_PL10_D",1,true) then return texture end
        return {}
    end,function(o) return o~=nil end)
    update(actor,entry)
    assert(mesh.RelativeRotation.Yaw==180 and mesh.location.Z==-50 and not mesh.material)
    mesh.canCreateMaterial=true
    update(actor,entry)
    assert(mesh.material==material and material.texture==texture)
    mesh.RelativeRotation={Pitch=0,Yaw=0,Roll=0}
    mesh.location={X=0,Y=0,Z=-60}
    update(actor,entry)
    assert(mesh.RelativeRotation.Yaw==180 and mesh.location.Z==-50)
end
""")
for test, module in (("testHangar", "hangar_mount_visuals.lua"),
                     ("testSelection", "special_mount_visuals.lua"),
                     ("testPl10", "pl10_mount_visuals.lua")):
    lua.globals()[test](lua.execute((scripts / module).read_text(encoding="utf8")))
    print(test, "passed")
