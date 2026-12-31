# J-35 r129F2 · 2026-12-29
完整入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。直接使用随附 Game，与 ../../archive/r129F1/source 比较。历史 native.py、description.py、pack*.py 无需执行。
在 J35_AC8 下使用 PowerShell 和工程 tools/lua_test 中的 lupa
    $env:TEMP=$env:TMP=(Resolve-Path cache).Path
    python -B -X utf8 deliverables/latest_source/r129F2/build.py --build
去掉 --build 仅测试。用专用工具一次装一个包并重启游戏。先测 NoEODAS，滑跑看三轮滚转与收起，PL10 快速连续单发四次记录第几发开始等待，切至 NUKE 检查单枚居中、投放留架与重装。再用标准版同关卡飞行，进入操控 10 秒后找正前方空中单位，观察绿色菱形。记录 UE4SS.log 的 J35 gear、J35 PL10、J35 ESYS。原生包沿用 F1，接地高度未改。挂点是否被标准导弹槽采纳、HUD、动态骨骼和挂载均待实机。
