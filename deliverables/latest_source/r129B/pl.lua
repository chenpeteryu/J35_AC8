return function(create)
 local function valid(o) return o~=nil end
 FName=function(s) return s end
 local active={}
 FindAllOf=function() return active end
 local function node(id,name)
  local n={children={},calls=0}
  n.StaticMesh={GetFName=function() return {ToString=function() return name end} end}
  function n:GetAddress() return id end
  function n:GetFullName() return name end
  function n:GetNumChildrenComponents() return #self.children end
  function n:GetChildComponent(i) return self.children[i+1] end
  function n:IsVisible() return true end
  function n:GetMaterial() return self.mat end
  function n:CreateDynamicMaterialInstance()
   self.calls=self.calls+1
   self.mat={GetAddress=function() return id+100 end,SetTextureParameterValue=function(_,p,t) assert(p=="Basecolor" and t:find("T_PL10_D")) end}
   return self.mat
  end
  return n
 end
 local update=create(function(s) return s end,valid)
 local a=node(1,"plane")
 a.RootComponent=a
 a.PlaneBodyMesh=a
 local clock=0
 function a:GetGameTimeSinceCreation() clock=clock+.1 return clock end
 local left,right=node(2,"SM_PL10"),node(3,"SM_PL10")
 a.children={left,right}
 local e={}
 update(a,e) update(a,e)
 assert(left.calls==1 and right.calls==1)
 local p=node(4,"projectile")
 p.RootComponent=p
 p.children={left}
 function p:GetOwner() return a end
 function p:GetInstigator() return nil end
 left.mat=nil
 a.children={right}
 active={p}
 update(a,e)
 assert(left.calls==2 and not e.pl10Mounts[2] and p.calls==0)
 active={}
 local reload=node(2,"SM_PL10")
 a.children={reload,right}
 update(a,e)
 assert(reload.calls==1 and right.calls==1)
 print("mount, release, reload PASS")
end
