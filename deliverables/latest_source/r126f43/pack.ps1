$ErrorActionPreference='Stop'
$env:TEMP=$env:TMP="$PWD\E1Cook"
$src='E1Cook/Saved/Cooked/Windows/Live/Content/NukeBaked'
$dst='E1Cook/stage/Live/Content/NukeBaked'
New-Item -ItemType Directory -Force $dst | Out-Null
Copy-Item "$src/*" $dst
$target="$PSScriptRoot/Game/Binaries/Win64/ue4ss/Mods/IoStoreLoaderMod/AC8J35/J35E1_P.utoc"
$tool='tools/retoc-v0.1.5/retoc.exe'
& $tool to-zen --version UE5_4 E1Cook/stage $target
if($LASTEXITCODE){throw 'to-zen'}
& $tool verify $target
if($LASTEXITCODE){throw 'verify'}
python -B "$PSScriptRoot/build.py"
if($LASTEXITCODE){throw 'build'}
