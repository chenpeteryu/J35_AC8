from pathlib import Path
import shutil,subprocess
S=Path(__file__).resolve().parent
R=S.parents[2]
stage=R/'cache/r128/stage'
folder=stage/'Live/Content/Mods/AC8J35/SPRack'
folder.mkdir(exist_ok=True,parents=True)
for f in (S/'rail/cooked').glob('SM_J35_SP_Rails.*'):shutil.copy2(f,folder/f.name)
shutil.copy2(R/'cache/r126f6/stage/scriptobjects.bin',stage)
exe=R/'tools/retoc-v0.1.5/retoc.exe'
out=next((S/'Game').rglob('J35SPRack_P.utoc'))
subprocess.run([exe,'to-zen','--version','UE5_4','--no-parallel',stage,out],check=True)
rows=subprocess.check_output([exe,'list','--path',out])
assert rows.count(b'.uasset')==1 and b'SM_J35_SP_Rails.uasset' in rows
print(rows[:240])
