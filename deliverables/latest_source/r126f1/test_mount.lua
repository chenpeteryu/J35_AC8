local create = ...
local function transform(_, _, v) return {X=v.X,Y=v.Y,Z=v.Z} end
StaticFindObject = function()
    return {InverseTransformLocation=transform, TransformLocation=transform}
end
local function valid(o) return o ~= nil end
local nextId = 0
local function node(name, x, y, z, children)
    nextId = nextId + 1
    local id = nextId
    local o = {location={X=x,Y=y,Z=z}, RelativeScale3D={X=1,Y=1,Z=1}, writes=0}
    if name then o.StaticMesh={GetFName=function() return {ToString=function() return name end} end} end
    function o:GetNumChildrenComponents() return #children end
    function o:GetChildComponent(i) return children[i+1] end
    function o:GetAttachParent() return self.parent end
    function o:GetAddress() return id end
    function o:K2_GetComponentLocation() return self.location end
    function o:SetRelativeScale3D(v) self.RelativeScale3D=v end
    local function translate(target, dx, dy, dz)
        local p = target.location
        target.location = {X=p.X+dx,Y=p.Y+dy,Z=p.Z+dz}
        for i=0,target:GetNumChildrenComponents()-1 do translate(target:GetChildComponent(i), dx, dy, dz) end
    end
    function o:K2_SetWorldLocation(v)
        self.writes = self.writes + 1
        local p = self.location
        translate(self, v.X-p.X, v.Y-p.Y, v.Z-p.Z)
    end
    for _, child in ipairs(children) do child.parent=o end
    return o
end
local function actor(root)
    return {RootComponent=root, WeaponMeshBase=root, PlaneBodyMesh={K2_GetComponentToWorld=function() return {} end}}
end
local update = create(valid, .75)
local right = node("SM_w_lacm_a0_Closed", -600, 30, 0, {})
local rightRack = node("SM_WR_lacm_r0", -605, 30, 12, {right})
local left = node("SM_w_lacm_r0_Closed", -600, -30, 0, {})
local foreign = node("SM_WR_eml_x0", 23, 0, -62, {})
local mixed = node("SM_WR_lacm_r0", -605, -30, 12, {left, foreign})
local root = node(nil, 0, 0, 0, {mixed, rightRack})
local player = actor(root)
update(player, false)
assert(left.location.X > 23 and left.location.Y == -26 and left.RelativeScale3D.X == .75)
assert(right.location.X > 23 and right.location.Y > 26 and right.RelativeScale3D.X == .75)
assert(rightRack.writes == 1 and right.writes == 0 and mixed.writes == 0)
assert(foreign.location.X == 23 and foreign.writes == 0 and root.writes == 0)
update(player, false)
assert(rightRack.writes == 1 and left.writes == 1)
local rack = node("SM_WR_sasm_a0", -610, -30, 10, {})
local aesm = node("SM_w_sasm_r0", -600, -30, 0, {})
local display = actor(node(nil, 0, 0, 0, {rack, aesm}))
update(display, false)
assert(aesm.writes == 0 and rack.writes == 0)
update(display, true)
assert(aesm.location.X > 23 and rack.location.X > 13 and rack.location.X < 14 and aesm.RelativeScale3D.X == 1)
