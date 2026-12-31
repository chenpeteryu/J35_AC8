$ErrorActionPreference='Stop'
$SourceDir = $PSScriptRoot
$OutDir = Split-Path -Parent $SourceDir
$Package = Split-Path -Parent $OutDir
Set-Location -LiteralPath $Package
$Blender = 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'
$Tmp = Join-Path $Package 'work/cache'
New-Item -ItemType Directory -Force -Path $Tmp | Out-Null
$env:TMP = $env:TEMP = $env:BLENDER_USER_RESOURCES = $Tmp

& $Blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P (Join-Path $SourceDir 'make_materials.py')
if ($LASTEXITCODE) { throw 'make_materials.py failed' }
& $Blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P (Join-Path $SourceDir 'render_preview.py')
if ($LASTEXITCODE) { throw 'render_preview.py failed' }
python -B (Join-Path $SourceDir 'build_sheets.py')
if ($LASTEXITCODE) { throw 'build_sheets.py failed' }
Write-Host 'Candidate materials and previews rebuilt.'
