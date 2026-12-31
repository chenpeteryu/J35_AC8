from pathlib import Path
P=Path(__file__).parent/'Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts'
def edit(n,*pairs):
 f=P/n;t=f.read_text(encoding='utf8')
 for a,b in pairs:
  assert a in t,a
  t=t.replace(a,b)
 f.write_text(t,encoding='utf8')
edit('main.lua',('local dy = xr*slope','local dy = -xr*slope'),('if entry.time then entry.hudId=nil end','if entry.time then entry.hudId=nil end'),('if not hidden then','if not hidden then'),('entry.origin=nil','if entry.origin then entry.hudId=nil entry.lastGround=nil end\n        entry.origin=nil'))
edit('canopy_motion.lua',('if open < 0.01 then return end','if open < 0.01 and not state.display then return end'),('states[id] = {actor=actor, body=actor.PlaneBodyMesh}','states[id] = {actor=actor, body=actor.PlaneBodyMesh, display=actor:GetFullName():find("BP_DisplayPlane_",1,true)~=nil}'))
edit('gear_motion.lua',('if s.transition=="landing" then rate=1\n        elseif ground then rate=1 s.phase=1 end','if ground then rate=1 s.phase=1\n        elseif s.transition=="landing" then rate=1 end'))
