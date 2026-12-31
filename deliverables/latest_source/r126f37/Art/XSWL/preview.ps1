$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if((Get-Location).Drive.Name -ne 'E'){throw 'Extract to E: first'}
$env:TMP=$env:TEMP=$env:BLENDER_USER_RESOURCES=(New-Item -ItemType Directory -Force -Path work/cache).FullName
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P preview.py
if($LASTEXITCODE){throw 'Preview failed'}
