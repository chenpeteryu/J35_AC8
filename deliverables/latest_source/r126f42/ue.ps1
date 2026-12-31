param([string]$mode='material')
$env:TEMP=$env:TMP="$PWD\E1Cook"
$ue='E:\Epic Games\UE_5.4\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$opts=@("$PWD\E1Cook\Live.uproject",'-ddc=AC8J35DDC','-nullrhi','-unattended','-nop4','-nosound','-stdout')
if($mode -eq 'material'){& $ue @opts -run=pythonscript "-script=$($PSScriptRoot.Replace('\','/'))/material.py" *> E1Cook/material.log}
else {& $ue @opts -run=cook -targetplatform=Windows -CookDir="$PWD\E1Cook\Content\NukeBaked" -NoDefaultMaps -NoAlwaysCook -NoGameAlwaysCook -unversioned -NoShaderCodeLibrary *> E1Cook/cook.log}
