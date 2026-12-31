from pathlib import Path
import zipfile,hashlib,random
S=Path(__file__).resolve().parent
D=S.parents[1];R=D.parent
for f in [*R.glob('pw_reference/**/BP_PlayerPlane_PW*.uasset'),*random.Random(39).sample(list(R.glob('ac8_reference/**/BP_PlayerPlane_PP*.uasset')),2)]:
 print(f.name,[k for k in (b'CustomTimeDilation',b'OnWeaponFireMissilePressed') if k in f.read_bytes()])
def read(f):
 assert hashlib.sha256(f.read_bytes()).hexdigest()==Path(str(f)+'.sha256').read_text(encoding='utf-8-sig').split()[0].lower()
 z=zipfile.ZipFile(f);assert z.testzip()==None
 return z
z,x,a,pl=[read(p) for p in [D/'archive/r126F37/AC8J35-Loader-Test-r126F37.zip',D/'AC8J35-Loader-Test-r126F38-XSWL.zip',D/'AC8J35-Loader-Test-r126F37-AESM.zip',R/'parallel_development/F36-H1/04_Mounts/deliverables/AC8J35-F36-H1-04-PL10-A6.zip']]
for n in set(z.namelist()+x.namelist()+a.namelist()):
 if n.endswith('/') or 'J35GearGraph_P' in n:continue
 f=S/n;f.parent.mkdir(parents=True,exist_ok=True)
 if 'AC8J35Registration_P' in n:data=pl.read(n)
 elif n.endswith('/gear_motion.lua'):data=(S.parent/'r126f36'/n).read_bytes()
 elif '/AESM/' in n:data=a.read(n)
 else:data=x.read(n)
 f.write_bytes(data)
print('merged')
