from pathlib import Path
import shutil
S=Path(__file__).resolve().parent
A=S.parents[1]/'archive/r126F40/source'
def target(n):
 return n.replace('/IoStoreLoaderMod/AESM/','/IoStoreLoaderMod/AC8J35/').replace('/IoStoreLoaderMod/XSWLBeam/','/IoStoreLoaderMod/AC8J35/')
for f in (A/'Game').rglob('*'):
 if f.is_file():
  dest=S/target(f.relative_to(A).as_posix())
  dest.parent.mkdir(exist_ok=True,parents=True)
  shutil.copy2(f,dest)
t=(A/'build.py').read_text(encoding='utf-8-sig').replace('r126F39','r126F40')
i=t.index('assert set(files)');j=t.index('with zipfile.ZipFile(out',i)
t=t[:i]+Path(__file__).read_text(encoding='utf-8-sig').split('def target(n):')[1].split('for f in (A/')[0].join(['def target(n):',''])+"""
assert sha(Path(z.filename).read_bytes())=='8fc2bee03fef4772e91a14bdf86dbd9cc21544d6a3543c99f8b1d93bd8ec80da'
assert len(files)==len(z.namelist())==44
assert all(files[target(n)].read_bytes()==z.read(n) for n in z.namelist())
assets=[p for p in files.values() if p.suffix in ('.pak','.utoc','.ucas')]
assert len(assets)==15 and len({p.parent for p in assets})==1
assert len([p for p in assets if p.suffix=='.utoc' and p.with_suffix('.ucas').is_file()])==6
import difflib
def diff(x,y,n):
 return ''.join(difflib.unified_diff(x.splitlines(True),y.splitlines(True),'F40/'+n,'F40a/'+n))
(A/'F40-F40a.diff').write_text(diff(''.join(n+'\\n' for n in sorted(z.namelist())),''.join(n+'\\n' for n in sorted(files)),'paths')+diff((A/'source/build.py').read_text(encoding='utf-8-sig'),Path(__file__).read_text(encoding='utf-8-sig'),'build.py'),encoding='utf8')
out=D/'AC8J35-Loader-Test-r126F40a.zip'
"""+t[j:]
(S/'build.py').write_text(t,encoding='utf8')
