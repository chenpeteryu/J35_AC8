from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from hashlib import sha256
from difflib import unified_diff
import sys
p=Path(__file__).resolve().parent
d=p.parents[1]
sys.path.insert(0,str(d.parent/'tools/lua_test'))
from lupa import LuaRuntime
lua=LuaRuntime(encoding=None)
def version(n):
 f=d/f'archive/r126F{n}/AC8J35-Loader-Test-r126F{n}.zip'
 assert sha256(f.read_bytes()).hexdigest()==Path(str(f)+'.sha256').read_text().split()[0]
 return ZipFile(f)
a,b=version(34),version(34)
out=d/'AC8J35-Loader-Test-r126F35.zip'
stage=d.parent/'cache'/out.name
diff=[]
prefix='Game/Binaries/Win64/ue4ss/Mods/IoStoreLoaderMod/AC8J35/'
assets={prefix+f.name:f.read_bytes() for f in (p/'gear_container').iterdir() if f.is_file()}
assets.update({prefix+f.name:f.read_bytes() for f in (p/'lid_container').iterdir() if f.is_file()})
assert len(assets)==8
with version(13) as base:
 for n in assets:
  if 'Registration_P.' in n: assert assets[n]==base.read(n)
with ZipFile(stage,'w',ZIP_DEFLATED) as z:
 for n in a.namelist():
  data=a.read(n)
  if n.endswith('.lua'):
   f=(p/n).read_bytes()
   if f.splitlines()!=data.splitlines(): data=f
   lua.compile(data)
   diff.extend(unified_diff(b.read(n).decode().splitlines(True),data.decode().splitlines(True),'a/'+n,'b/'+n))
  z.writestr(n,assets.get(n,data))
 for n in sorted(assets.keys()-set(a.namelist())): z.writestr(n,assets[n])
with ZipFile(stage) as z:
 assert z.testzip() is None and set(z.namelist())==set(a.namelist())|assets.keys()
 assert all(z.read(n)==v for n,v in assets.items())
 assert {'/'.join(n.split('/')[-3:]) for n in a.namelist() if z.read(n)!=a.read(n) and n not in assets}=={'AC8J35/Scripts/main.lua', 'AC8J35/Scripts/gear_motion.lua', 'AESM/Scripts/aesm_field.lua', 'AC8J35/Scripts/xswl_launch_visuals.lua', 'AC8J35/Scripts/bay_visuals.lua', 'AESM/Scripts/main.lua'}
 for n in sorted(set(z.namelist())|set(b.namelist())):
  if not n.endswith('.lua'):
   def digest(t): return sha256(t.read(n)).hexdigest() if n in t.namelist() else '-'
   if digest(b)!=digest(z): diff.append(f'{n} {digest(b)} -> {digest(z)}\n')
 print(len(z.namelist()))
(d/'archive/r126F34/F34-F35.diff').write_text(''.join(diff),encoding='utf8')
stage.replace(out)
Path(str(out)+'.sha256').write_text(sha256(out.read_bytes()).hexdigest()+'  '+out.name+'\n',encoding='ascii')
