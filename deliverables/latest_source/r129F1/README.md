# r129F1 · 2026-12-29
基线 ../../archive/r129C/source。运行入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。两个包任选一个，重启游戏切换。先测 NoEODAS 再测标准版，同一 Mission008、同挂载、同过场，进入操控后观察 30 秒。标准版玩家受控、装备就绪且机体存在满 5 秒才安装，HUD 取得任务机后再等 3 秒扫描。检查 J35 ESYS、J35TIRE（继承 r129B 标签）。本版调整隐藏接地点，需在实机观察滑跑和落地。
在 J35_AC8 执行 PowerShell
    $env:TEMP=$env:TMP=(Resolve-Path cache).Path
    python -B -X utf8 deliverables/latest_source/r129F1/native.py
    python -B -X utf8 deliverables/latest_source/r129F1/build.py --build
含完整 Game，第一步仅供重建。使用 numpy、scipy、tools/retoc-v0.1.5 和 tools/lua_test。去掉 --build 只跑测试。description.py、packgear.py 等仅为历史资料。对照包仅由 build.py 将 enableEodas 改为 false。