$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$j=(Resolve-Path "$PSScriptRoot/../../..").Path
$w="$j/cache/r126"
$src="$j/cache/r125a1_2_9/stage"
$beam='Live/Content/Mods/AC8XSWL/FX/ElectricBeam'
$controls='Live/Content/Mods/AC8J35/XSWL/MaterialControls'
New-Item -ItemType Directory -Force "$w/container","$w/stage" | Out-Null
Copy-Item "$j/cache/r125cf_plus25/stage/*" "$w/stage" -Recurse -Force
New-Item -ItemType Directory -Force "$w/stage/$beam","$w/stage/$controls" | Out-Null
Copy-Item "$src/$beam/*" "$w/stage/$beam"
foreach($name in 'MI_XSWL_CoreBlueStock','MI_XSWL_CoreRed_Stock'){
    Copy-Item "$src/$controls/$name.*" "$w/stage/$controls"
}
$r="$j/tools/retoc-v0.1.5/retoc.exe"
$u="$w/container/AC8J35Registration_P.utoc"
& $r to-zen --no-parallel --version UE5_4 "$w/stage" $u
& $r verify $u
& $r unpack-raw $u "$w/raw"
python "$PSScriptRoot/build_release.py"
