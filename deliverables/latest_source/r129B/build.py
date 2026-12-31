from pathlib import Path
import sys,hashlib,zipfile,difflib
S=Path(__file__).resolve().parent; D=S.parents[1];R=D.parent;A=D/'archive/r129B'
sys.path.insert(0,str(R/'tools/lua_test'))
from lupa import LuaRuntime
lua=LuaRuntime()
P=S/'Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts'
files={p.relative_to(S).as_posix():p for p in (S/'Game').rglob('*') if p.is_file()}
for n,p in files.items():
 if n.endswith('.lua'):lua.compile(p.read_bytes())
def module(n):return lua.execute((P/(n+'.lua')).read_bytes())
m=(P/'main.lua').read_text(encoding='utf8')
r=lua.execute('local function flightVisible(a)return a:IsVisible() end\nlocal function primeHud()end\n'+m[m.index('local function rearm'):m.index('LoopInGameThreadWithDelay(25, function()',m.index('local function rearm'))]+'return rearm')
lua.execute((S/'test.lua').read_text(encoding='utf-8-sig'))(module('bay_visuals'),module('canopy_motion'),r,module('gear_motion'))
M=R/'parallel_development/F36-H1/04_Mounts'
lua=LuaRuntime()
lua.execute((S/'pl.lua').read_text())(module('pl10_mount_visuals'))
lua.execute((S/'sp.lua').read_text())(*(module(n) for n in ['sp_rails','sp_scene','special_mount_visuals']))
lua.execute((S/'xswl_test.lua').read_text())(module('xswl_launcher'),module('xswl_config'))
import json
old=D/'archive/r128F2/source'
meta=json.loads((old/'manifest.json').read_text())
def sha(data):return hashlib.sha256(data).hexdigest()
lua=LuaRuntime()
lua.globals().esys=module('esys')
lua.execute((S/'esys_test.lua').read_text(encoding='utf-8-sig'))
lua.execute(m[m.index('local readyCounts'):m.index('local xswlHudPropertyReady')]+"""
for name,wanted in pairs({BP_PL10_C=4,BP_XSWL_C=1,BP_NUKE_C=1,BP_AESM_C=2}) do
 local c={MaxLoadedCount=2,GetClass=function(self)return self end, GetFName=function(self)return self end,ToString=function()return name end}
 readyPolicy(c);readyPolicy(c);assert(c.MaxLoadedCount==wanted)
end
""")
reg=(P/'registration.lua').read_text(encoding='utf8')
block=reg[reg.index('            if entry.name=="DT_LiveAircraft"'):reg.index('            local directory = "/Game/Datatables/" .. entry.dir')]
lua.execute('local entry,row={name="DT_LiveAircraft"},{} '+block+' assert(row.bIsCarrierBasedPlane); entry.name="DT_Skin";row={}; '+block+' assert(row.bIsCarrierBasedPlane==nil)')
extra=next(n for n in files if n.endswith('/esys.lua'))
meta['files'].append(dict(meta['files'][0],name=extra,sha256=None))
assert set(files)=={r['name'] for r in meta['files']}
changes=[]
for r in meta['files']:
 n=r['name']
 if n!=extra:assert sha((old/n).read_bytes())==r['sha256']
 h=sha(files[n].read_bytes())
 if h!=r['sha256']: changes.append(n)
 r['sha256']=h
assert sorted(Path(n).name for n in changes)==['AC8J35Registration_P.ucas','AC8J35Registration_P.utoc','esys.lua','gear_motion.lua','main.lua','registration.lua']
if '--build' in sys.argv:
 out=D/'AC8J35-r129B.zip'
 with zipfile.ZipFile(out,'w') as z:
  for r in meta['files']:
   n=r['name']; info=zipfile.ZipInfo(n,tuple(r['date']))
   info.create_system=r['system'];info.external_attr=r['attr']
   z.writestr(info,files[n].read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=2)
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None and len(z.namelist())==len(files)
  for n in files:assert z.read(n)==files[n].read_bytes()
 h=sha(out.read_bytes())
 Path(str(out)+'.sha256').write_text(h+'  '+out.name+'\n')
 (S/'manifest.json').write_text(json.dumps(dict(version='r129B',sha256=h,files=meta['files']),indent=2))
 (A/'release.diff').write_text(''.join(''.join(difflib.unified_diff((old/n).read_text(encoding='utf8').splitlines(True) if n!=extra else [],files[n].read_text(encoding='utf8').splitlines(True),'r128F2/'+n,'r129B/'+n)) for n in changes if n.endswith(".lua")))
 with (A/'release.diff').open('a',encoding='utf8') as f:
  for n in ['native.py','esys_test.lua','test.lua','build.py','README.md']:
   prev=(old/n).read_text(encoding='utf-8-sig') if (old/n).exists() else ''
   f.writelines(difflib.unified_diff(prev.splitlines(True),(S/n).read_text(encoding='utf-8-sig').splitlines(True),'r128F2/'+n,'r129B/'+n))
 print(h,out.stat().st_size)
print('tests passed')
