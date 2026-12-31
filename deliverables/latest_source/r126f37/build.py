from pathlib import Path
import zipfile, hashlib,sys,subprocess,shutil,difflib
S=Path(__file__).resolve().parent
D=S.parents[1]
R=D.parent
import tempfile
W=Path(tempfile.mkdtemp(dir=R/'cache',prefix='master37-'))
H=R/'parallel_development/F36-H1'
M=H/'04_Mounts'
G=H/'03_Gear/deliverables'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):
 assert sha(f)==Path(str(f)+'.sha256').read_text(encoding='utf-8-sig').split()[0].lower()
 z=zipfile.ZipFile(f)
 assert z.testzip() is None
 return z
def tool(*args):subprocess.run([R/'tools/retoc-v0.1.5/retoc.exe',*args],check=True,stdout=subprocess.DEVNULL)
base=read(D/'AC8J35-Loader-Test-r126F36.zip')
gear=read(G/'J35-F36-H1-G04-Candidate.zip')
pl=read(M/'deliverables/AC8J35-F36-H1-04-PL10-A6.zip')
sp=read(M/'SP/deliverables/AC8J35-F36-H1-04-SP-B4.zip')
prefix='Game/Binaries/Win64/ue4ss/Mods/'
reg=prefix+'IoStoreLoaderMod/AC8J35/AC8J35Registration_P'
scripts=prefix+'AC8J35/Scripts/'
def unpack(z,tag):
 folder=W/tag
 folder.mkdir(exist_ok=True,parents=True)
 for ext in ['.ucas','.utoc']:
  (folder/('AC8J35Registration_P'+ext)).write_bytes(z.read(reg+ext))
 tool('unpack-raw',folder/'AC8J35Registration_P.utoc',folder/'raw')
 return {f.name:sha(f) for f in (folder/'raw/chunks').iterdir()}
b=unpack(base,'base')
g=unpack(gear,'gear')
a=unpack(pl,'pl')
def changes(x):return {n for n in b if b[n]!=x[n]}
print(len(b),changes(g),changes(a))
assert b.keys()==g.keys()==a.keys() and not changes(g)&changes(a)
for name in changes(a):
 shutil.copyfile(W/'pl/raw/chunks'/name,W/'gear/raw/chunks'/name)
tool('pack-raw',W/'gear/raw',W/'AC8J35Registration_P.utoc')
tool('verify',W/'AC8J35Registration_P.utoc')
sys.path.insert(0,str(R/'tools/lua_test'))
from lupa import LuaRuntime
lua=LuaRuntime()
main=scripts+'main.lua'
def source(z):return z.read(main).decode().splitlines(True)
def norm(z):return z.read(main).decode().replace('\r\n','\n')
merged=norm(sp)
for before,after in [('local updatePl10Mount,rollPL10 =','local updatePl10Mount ='),('(load, valid, rollPL10)','(load, valid)')]:
 assert merged.count(before)==1 and after in norm(pl)
 merged=merged.replace(before,after)
lines=norm(gear).splitlines(True)
i=next(i for i,l in enumerate(lines) if l=='            watchGear(actor)\n' and i<300)
anchor=''.join(lines[i-2:i])
assert merged.count(anchor)==1
merged=merged.replace(anchor,anchor+lines[i])
patch=[]
out=D/'AC8J35-Loader-Test-r126F37.zip'
stage=W/out.name
with zipfile.ZipFile(stage,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
 for n in dict.fromkeys(base.namelist()+gear.namelist()+sp.namelist()):
  f=Path(n).name
  old=base.read(n) if n in base.namelist() else b''
  data=old
  if n==main:data=merged.encode()
  elif n.startswith(reg):data=(W/f).read_bytes()
  elif 'J35GearGraph_P' in f or f=='gear_motion.lua':data=gear.read(n)
  elif f in ['pl10_mount_visuals.lua','hangar_mount_visuals.lua']:data=pl.read(n)
  elif 'J35SPRack_P' in f or f in ['sp_rails.lua','sp_scene.lua','special_mount_visuals.lua']:data=sp.read(n)
  if n.endswith('.lua'):
   lua.compile(data)
   patch.extend(difflib.unified_diff(old.decode().replace('\r\n','\n').splitlines(True),data.decode().replace('\r\n','\n').splitlines(True),'a/'+n,'b/'+n))
  z.writestr(n,data)
with zipfile.ZipFile(stage) as z:
 assert z.testzip() is None and len(z.namelist())==50
 assert unpack(z,'final')=={n:a[n] if n in changes(a) else g[n] for n in b}
 def module(n):return lua.execute(z.read(scripts+n+'.lua'))
 lua.execute((M/'deliverables/test.lua').read_text())(module('pl10_mount_visuals'))
 lua.execute((M/'SP/deliverables/test.lua').read_text())(*(module(n) for n in ['sp_rails','sp_scene','special_mount_visuals']))
 z.extractall(S)
archive=D/'archive/r126F36'
archive.mkdir(exist_ok=True)
(archive/'F36-F37.diff').write_text(''.join(patch),encoding='utf8')
stage.replace(out)
Path(str(out)+'.sha256').write_text(sha(out)+'  '+out.name+'\n')
print('OK',sha(out))

