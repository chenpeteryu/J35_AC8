$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$cache = Join-Path (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent) 'work\cache'
New-Item -ItemType Directory -Force -Path $cache | Out-Null
$env:TMP = $env:TEMP = $cache
$env:PYTHONDONTWRITEBYTECODE = '1'

python -B make_textures.py
if ($LASTEXITCODE) { throw 'make_textures failed' }
python -B make_meshes.py
if ($LASTEXITCODE) { throw 'make_meshes failed' }
python -B make_params.py
if ($LASTEXITCODE) { throw 'make_params failed' }
python -B render_previews.py
if ($LASTEXITCODE) { throw 'render_previews failed' }
python -B verify_output.py
if ($LASTEXITCODE) { throw 'verify_output failed' }
python -B (Join-Path $PSScriptRoot '..\..\check.py') --return
if ($LASTEXITCODE) { throw 'check.py --return failed' }
Write-Host 'Reproduce OK'
