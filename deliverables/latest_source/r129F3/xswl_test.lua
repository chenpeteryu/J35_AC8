return function(mod,cfg)
 local show=false
 local function noop()end
 local rail={SetHiddenInGame=function(self,v)self.hidden=v end,SetVisibility=function(self,v)self.visible=v end}
 local comp={SetMobility=noop,SetCollisionEnabled=noop,SetCastShadow=noop,SetVisibility=noop,SetStaticMesh=noop,
 K2_AttachToComponent=function()return true end,K2_SetRelativeLocation=noop,K2_SetRelativeRotation=noop,
 SetRelativeScale3D=function(self,s)self.scale=s.X end}
 local a={PlaneBodyMesh={},GetAddress=function()return 71 end,GetFullName=function()return 'test' end,AddComponentByClass=function()return comp end}
 local count=0
 cfg.externalFireFx=true
 StaticFindObject=function()return {} end
 FName=function(n)return n end
 local api=mod.create({config=cfg,deps={valid=function(v)return v~=nil end,load=function()return {} end,
 readSelected=function()return show end,readBayFraction=function()return 1 end,
 mountRail=function(actor,parent)assert(parent==comp and parent.scale==0.5);count=count+1;return rail end}})
 for cycle=1,3 do
  show=false;for i=1,10 do api.update(a,.1) end
  if cycle>1 then assert(not rail.visible) end
  show='BP_XSWL_C'
  api.update(a,.05);assert(rail.visible and not rail.hidden)
  rail.hidden=true
  for i=1,10 do api.update(a,.1) end
  assert(rail.visible and not rail.hidden and count==1)
 end
 print("PASS XSWL first-show, deployment and reuse")
end
