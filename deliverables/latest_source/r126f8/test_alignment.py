from pathlib import Path
import sys

source = Path(__file__).resolve().parent
sys.path.insert(0, str(source.parents[2] / "tools/lua_test"))
from lupa import LuaRuntime

lua = LuaRuntime()
module = next(source.rglob("pl10_mount_visuals.lua"))
create = lua.execute(module.read_text(encoding="utf8"))
lua.execute("""
return function(create)
    local aircraftForward = {X=0,Y=0.8,Z=0.6}
    local aircraftRotation = {Pitch=36.87,Yaw=90,Roll=22}
    local skin = {GetAddress=function() return 12 end, SetTextureParameterValue=function() end}
    local body = {
        GetForwardVector=function() return aircraftForward end,
        K2_GetComponentRotation=function() return aircraftRotation end,
        GetUpVector=function() return {X=0,Y=-0.6,Z=0.8} end,
    }
    local parent = {GetSocketTransform=function() return {} end}
    StaticFindObject=function()
        return {InverseTransformLocation=function(_,_,v) return v end}
    end
    FName=function(s) return s end
    FindAllOf=function() return {} end
    local function round(id, direction)
        return {
            StaticMesh={GetFName=function() return {ToString=function() return "SM_PL10" end} end},
            direction=direction, moves=0,
            GetAddress=function() return id end,
            GetFullName=function() return tostring(id) end,
            GetForwardVector=function(self) return self.direction end,
            K2_SetWorldRotation=function(self, r)
                assert(r == aircraftRotation)
                self.direction=aircraftForward
            end,
            GetAttachParent=function() return parent end,
            GetAttachSocketName=function() return "Socket" end,
            K2_GetComponentLocation=function() return {X=0,Y=0,Z=0} end,
            K2_SetRelativeLocation=function(self) self.moves=self.moves+1 end,
            GetMaterial=function(self) return self.material end,
            CreateDynamicMaterialInstance=function(self) self.material=skin return skin end,
            IsVisible=function() return true end,
            GetNumChildrenComponents=function() return 0 end,
        }
    end
    local left, right = round(1,{X=0.12,Y=0.79,Z=0.6}), round(2,{X=-0.12,Y=0.79,Z=0.6})
    local children={left,right}
    local actor={
        PlaneBodyMesh=body, GetGameTimeSinceCreation=function() return 0 end,
        RootComponent={GetNumChildrenComponents=function() return 2 end,
            GetChildComponent=function(_, i) return children[i+1] end},
    }
    local update=create(function() return {} end,function(o) return o~=nil end)
    local entry={}
    update(actor,entry)
    assert(left.direction==aircraftForward and right.direction==aircraftForward)
    right.direction={X=0.25,Y=0.7,Z=0.6}
    update(actor,entry)
    assert(right.direction==aircraftForward and left.moves==1 and right.moves==1)
end
""")(create)
print("PL10 alignment passed")
