$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$root=$pwd.Path.Replace("\","/")
$env:TEMP=$env:TMP=$env:BLENDER_USER_RESOURCES="$root/temp"
${env:UE-LocalDataCachePath}="$root/cache"
$exe='E:/Epic Games/UE_5.4/Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b -t 3 --python-exit-code 1 -P deliverables/rails.py
python -B deliverables/ue.py
