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
a,b=version(17),version(19)
out=d/'AC8J35-Loader-Test-r126F20.zip'
stage=d.parent/'cache'/out.name
diff=[]
with ZipFile(stage,'w',ZIP_DEFLATED) as z:
 for n in a.namelist():
  data=a.read(n)
  if n.endswith('.lua'):
   f=(p/n).read_bytes()
   if f.splitlines()!=data.splitlines(): data=f
   lua.compile(data)
   diff.extend(unified_diff(b.read(n).decode().splitlines(True),data.decode().splitlines(True),'a/'+n,'b/'+n))
  z.writestr(n,data)
with ZipFile(stage) as z:
 assert z.testzip() is None and z.namelist()==a.namelist()
 assert {Path(n).name for n in z.namelist() if z.read(n)!=a.read(n)}=={'main.lua','hangar_mount_visuals.lua'}
 assert not any('J35GearNative' in n for n in z.namelist())
 for n in sorted(set(z.namelist())|set(b.namelist())):
  if not n.endswith('.lua'):
   def digest(t): return sha256(t.read(n)).hexdigest() if n in t.namelist() else '-'
   if digest(b)!=digest(z): diff.append(f'{n} {digest(b)} -> {digest(z)}\n')
 print(len(z.namelist()))
(d/'archive/r126F19/F19-F20.diff').write_text(''.join(diff),encoding='utf8')
stage.replace(out)
Path(str(out)+'.sha256').write_text(sha256(out.read_bytes()).hexdigest()+'  '+out.name+'\n',encoding='ascii')
