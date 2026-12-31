from pathlib import Path
import subprocess,os
r=Path(__file__).resolve().parents[1].as_posix()
os.environ.update(TEMP=r+'/temp',TMP=r+'/temp',**{'UE-LocalDataCachePath':r+'/cache'})
for mode,opt in [('pythonscript',f'-script="{r}/deliverables/import_rail.py"'),('cook','-targetplatform=Windows -CookAll')]:
 cmd=f'"E:/Epic Games/UE_5.4/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "{r}/ue/Live.uproject" -run={mode} {opt} -abslog="{r}/{mode}.log" -ddc=AC8J35DDC -unattended -nop4 -nullrhi -nosplash -stdout -UserDir="{r}/user"'
 with open(r+'/'+mode+'.stdout','wb') as out:
    result=subprocess.run(cmd,stdout=out,stderr=subprocess.STDOUT)
 print(mode,result.returncode)
 assert result.returncode==0 and Path(r+'/'+mode+'.log').exists()
