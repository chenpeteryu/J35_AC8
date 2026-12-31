# r129F3 · 2026-12-29
仅将 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/xswl_launch_visuals.lua 的槽 0 设为 M_Hidden。保留原资源和 main.lua 内 F2 日志标签。完整 Game 入口为同目录 main.lua。基线 ../../archive/r129F2/source。
在 J35_AC8 下使用工程 tools/lua_test 和 Python
    $env:TEMP=$env:TMP=(Resolve-Path cache).Path
    python -B -X utf8 deliverables/latest_source/r129F3/build.py --build
去掉 --build 仅测试。专用工具任选一个 ZIP 安装。任务中发射 XSWL，检查蓝柱消失、红白交替螺旋与白色电弧保留。F2 其他待验项不变。
