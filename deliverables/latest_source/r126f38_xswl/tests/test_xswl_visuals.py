"""Offline Lua regression for the F38 XSWL runtime material/fade/destroy changes."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "xswl_launch_visuals.lua"
LUA_TEST = Path(r"E:\AceCombat Programs\J35_AC8\tools\lua_test")
sys.path.insert(0, str(LUA_TEST))
from lupa import LuaRuntime  # noqa: E402

source = SRC.read_text(encoding="utf-8")
LuaRuntime().eval("function(c) assert(load(c)) end")(source)
for forbidden in (
    "MI_XSWL_CoreBlueStock", "MI_XSWL_CoreRed_Stock", "MI_TLS_01_Beam4",
    "M_Hidden", "placement.blue", "placement.red", "placement.white", "hideSegments",
):
    assert forbidden not in source, forbidden
assert 'SetScalarParameterValue(FName("Fade")' in source
assert "K2_DestroyComponent" in source
assert "state.beamMaterials" in source
detach = source[source.index("    function api.detach(id,suspend)"):source.index("    return api", source.index("    function api.detach(id,suspend)"))]
assert 'destroySegments(state,"detach")' in detach and "states[id]=nil" in detach
timer = source[source.index("    LoopInGameThreadWithDelay(100"):source.index("    function api.update")]
assert "applyFade(state,now)" in timer

start = source.index("    local segmentLength=16000")
end = source.index("    local function sampleFuze(", start)
chunk = source[start:end]
assert "destroySegments" in chunk and "applyFade" in chunk and "drawImpact" in chunk

PREAMBLE = r"""
local clock = 0
os.clock = function() return clock end
local function setClock(v) clock = v end
local function valid(v) return v ~= nil end
local logs = {}
local function log(s) table.insert(logs, tostring(s)) end
local counts = {created=0, destroyed=0, dmi=0, setMaterial=0, setFade=0}
local beamMesh = '/mock/beammesh'
local maxLength = math.huge
local FName = function(s) return s end
local Kismet = {MakeRotFromX=function(self, delta) return {X=delta.X, Y=delta.Y, Z=delta.Z} end,
                PlaySound2D=function() end}
local function StaticFindObject(path) return Kismet end
local function load(path) return {path=path} end
local function dot(a,b) return a.X*b.X+a.Y*b.Y+a.Z*b.Z end
local function difference(a,b) return {X=a.X-b.X,Y=a.Y-b.Y,Z=a.Z-b.Z} end
local function newDMI(slot, parent, name)
    counts.dmi = counts.dmi + 1
    local d = {slot=slot, parent=parent, name=name, params={}, calls=0}
    function d:SetScalarParameterValue(k, v)
        self.params[k] = v
        self.calls = self.calls + 1
        counts.setFade = counts.setFade + 1
    end
    return d
end
local actor = {address=42}
function actor:GetAddress() return self.address end
function actor:AddComponentByClass(class, manual, transform, deferred)
    counts.created = counts.created + 1
    local c = {owner=self, visible=false, hidden=true, scale=1, mesh=nil,
               parent={[0]='p0',[1]='p1',[2]='p2',[3]='p3'}, materials={}, destroyed=false}
    function c:GetOwner() return self.owner end
    function c:SetVisibility(v) self.visible=v end
    function c:SetHiddenInGame(h) self.hidden=h end
    function c:SetCollisionEnabled() end
    function c:SetCastShadow() end
    function c:SetAbsolute() end
    function c:SetStaticMesh(m) self.mesh=m end
    function c:GetMaterial(i) return self.parent[i] end
    function c:CreateDynamicMaterialInstance(slot, parent, name) return newDMI(slot, parent, name) end
    function c:SetMaterial(slot, mat) self.materials[slot]=mat; counts.setMaterial=counts.setMaterial+1 end
    function c:K2_SetWorldLocationAndRotation(point, aim) self.point=point; self.aim=aim end
    function c:SetWorldScale3D(s) self.scale=s.X end
    function c:K2_DestroyComponent(owner)
        assert(owner==self.owner); assert(not self.destroyed)
        self.destroyed=true; counts.destroyed=counts.destroyed+1
    end
    return c
end
"""

TEST = r"""
local state = {}
local origin = {X=0, Y=0, Z=0}
local endpoint = {X=320000, Y=0, Z=0} -- 20 x 160 m segments
clock = 0
drawImpact(actor, state, {id=77}, origin, endpoint, 0, false)
assert(state.startTime == 0 and state.alpha == 1.0 and state.pendingSegments ~= nil)
assert(state.pendingSegments.count == 20)
assert(counts.dmi == 0 and counts.setMaterial == 0)

continueSegments(actor, state)
assert(#state.segments == 8, 'creation budget should be 8 per call')
assert(counts.dmi == 4, 'one shared DMI per slot')
assert(counts.setMaterial == 32, '8 segments x 4 slots')
local shared = state.beamMaterials
assert(#shared == 4)
for slot=0,3 do
    assert(shared[slot+1].slot == slot)
    assert(shared[slot+1].params.Fade == 1.0)
    for i=1,8 do assert(state.segments[i].materials[slot] == shared[slot+1]) end
end

clock = 1.5
assert(applyFade(state, clock) == true)
assert(state.alpha == 0.5, state.alpha)
for slot=1,4 do assert(shared[slot].params.Fade == 0.5) end

continueSegments(actor, state)
assert(#state.segments == 16)
continueSegments(actor, state)
assert(#state.segments == 20)
assert(counts.dmi == 4, 'later segments must reuse the shared DMIs')
for i=1,20 do
    for slot=0,3 do assert(state.segments[i].materials[slot] == shared[slot+1]) end
end
for slot=1,4 do assert(shared[slot].params.Fade == 0.5) end
assert(not state.pendingSegments)

clock = 2.25
applyFade(state, clock)
local expected = 1 - (0.75*0.75*(3-2*0.75))
assert(math.abs(state.alpha - expected) < 1e-9, state.alpha)
for slot=1,4 do assert(math.abs(shared[slot].params.Fade - expected) < 1e-9) end

local beforeDestroyed = counts.destroyed
clock = 3.0
assert(applyFade(state, clock) == false)
assert(counts.destroyed == beforeDestroyed + 20)
assert(#state.segments == 0 and state.startTime == nil and state.alpha == nil)
assert(#state.beamMaterials == 4, 'DMIs may be reused for the next shot')
local foundExpired = false
for _,line in ipairs(logs) do if line:find('reason=expired',1,true) then foundExpired = true end end
assert(foundExpired)

-- Next shot reuses the same four DMIs but resets Fade to 1.0.
clock = 4.0
drawImpact(actor, state, {id=78}, origin, {X=80000,Y=0,Z=0}, 4.0, false)
assert(counts.dmi == 4)
assert(state.startTime == 4.0 and state.alpha == 1.0)
for slot=1,4 do assert(shared[slot].params.Fade == 1.0) end
continueSegments(actor, state)
assert(#state.segments == 5)
assert(counts.created == 25)

-- A new impact while the old beam is alive destroys the old components first.
clock = 4.5
local oldSegments = state.segments
drawImpact(actor, state, {id=79}, origin, {X=160000,Y=0,Z=0}, 4.5, false)
for i=1,5 do assert(oldSegments[i].destroyed) end
assert(#state.segments == 0 and state.pendingSegments.count == 10)
local replacedLogged = false
for _,line in ipairs(logs) do if line:find('reason=replaced',1,true) then replacedLogged = true end end
assert(replacedLogged)
continueSegments(actor, state)
continueSegments(actor, state)
assert(#state.segments == 10)

-- Detach-style destroy also removes live components.
local beforeDetach = counts.destroyed
destroySegments(state, 'detach')
assert(counts.destroyed == beforeDetach + 10)
assert(#state.segments == 0 and state.startTime == nil)

return {counts=counts, logs=logs, state=state}
"""

# Run the preamble, extracted local functions and assertions in one shared Lua chunk.
lua = LuaRuntime(unpack_returned_tuples=True)
result = lua.eval("(function()\n" + PREAMBLE + chunk + TEST + "\nend)()")
counts, logs, state = result['counts'], result['logs'], result['state']
log_lines = [logs[i] for i in range(1, len(logs) + 1)]
assert counts['dmi'] == 4 and counts['destroyed'] == 20 + 5 + 10
assert counts['created'] == 25 + 10
assert counts['setMaterial'] == (20 + 5 + 10) * 4
assert counts['setFade'] > 0
assert counts['dmi'] == 4
assert any('reason=expired' in s for s in log_lines)
assert any('reason=replaced' in s for s in log_lines)
assert any('reason=detach' in s for s in log_lines)
print('XSWL_LUA_VISUALS_TEST_OK', dict(counts))
print('XSWL_LUA_VISUALS_TEST_NOTES', len(log_lines), 'log lines')
