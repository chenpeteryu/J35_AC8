$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
if((Get-Location).Drive.Name -ne 'E'){throw 'Extract to E: first'}
$env:TMP=$env:TEMP=$env:BLENDER_USER_RESOURCES=(New-Item -ItemType Directory -Force -Path work/cache).FullName
python -B preview.py
if($LASTEXITCODE){throw 'Preview failed'}
