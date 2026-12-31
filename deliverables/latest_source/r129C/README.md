# r129C · 2026-12-29
基线 ../../archive/r129B/source。仅替换 DT_LiveAircraft 两个描述及昵称。运行入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。
从 J35_AC8 运行 PowerShell
    $env:TEMP=$env:TMP=(Resolve-Path cache).Path
    python -B -X utf8 deliverables/latest_source/r129C/description.py
    python -B -X utf8 deliverables/latest_source/r129C/build.py --build
已有完整 Game 时可直接运行第二步，去掉 --build 只测试。依赖 tools/retoc-v0.1.5、tools/lua_test、registration_staging、相邻 DeepSeek's Workspace/ac8_dt_tools。native.py 和旧打包脚本仅供历史参考，不要用于本版。
专用工具仅装 r129C，核对机体选择和资料查看器中文换行、昵称。保留 r129B 全部待验项，见 ../../archive/r129B/source/README.md。
