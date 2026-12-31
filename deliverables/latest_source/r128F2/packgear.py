from pathlib import Path
import subprocess,shutil,hashlib
S=Path(__file__).resolve().parent
R=S.parents[2]
import tempfile
work=tempfile.TemporaryDirectory(dir=R/'cache')
W=Path(work.name)
shutil.copytree(R/'cache/F2native/stage',W/'stage')
def run(*args):
 subprocess.run([R/'tools/retoc-v0.1.5/retoc.exe',*args],cwd=R,check=True)
def reg(d):return next((d/'Game').rglob('AC8J35Registration_P.utoc'))
old=reg(S.parents[1]/'archive/r128F1/source')
for n in ['base','stage']:
 folder=W/n
 folder.mkdir(exist_ok=True,parents=True)
 shutil.copyfile(R/'cache/r126f6/stage/scriptobjects.bin',folder/'scriptobjects.bin')
 if n=='base':
  for p in (R/'registration_staging/Live/Content/Mods/AC8J35/Meshes').glob('SK_J35_Gear.*'):
   dest=folder/p.relative_to(R/'registration_staging')
   dest.parent.mkdir(parents=True,exist_ok=True)
   shutil.copyfile(p,dest)
 run('to-zen','--version','UE5_4','--no-parallel',folder,W/(n+'.utoc'))
 run('unpack-raw',W/(n+'.utoc'),W/(n+'-raw'))
key='90f16f43593eee5900000001'
def chunks(n):return W/n/'chunks'
run('unpack-raw',old,W/'registration')
def hashes(n):return {p.name:hashlib.sha256(p.read_bytes()).digest() for p in chunks(n).iterdir()}
before=hashes('registration')
assert before[key]==hashes('base-raw')[key]!=hashes('stage-raw')[key]
shutil.copyfile(chunks('stage-raw')/key,chunks('registration')/key)
run('pack-raw',W/'registration',reg(S))
run('verify',reg(S))
run('unpack-raw',reg(S),W/'check')
after=hashes('check')
assert after==hashes('registration') and after==dict(before,**{key:hashes('stage-raw')[key]})
print(len(after),'chunks checked')

