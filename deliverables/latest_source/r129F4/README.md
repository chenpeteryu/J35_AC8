# J-35 r129F4 · 2026-12-29
基线 ../../archive/r129F3/source。完整 Game 入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。用专用工具二选一安装。任务中检查 PL10 选中机背、开舱四枚单层横排、四发循环、重装、切至 NUKE 和 XSWL。外侧两枚前移 22 cm 避开弹翼。
在 J35_AC8 下运行
    $env:TEMP=$env:TMP=(Resolve-Path cache).Path
    python -B -X utf8 deliverables/latest_source/r129F4/build.py --build
去掉 --build 仅跑测试。用工程 tools/lua_test。Blender 5.2 后台 -b --factory-startup --disable-autoexec -P deliverables/latest_source/r129F4/checkbay.py 可复查两端姿态并生成腹视图，依赖 parallel_development/F36-H1/04_Mounts/deliverables 下的 SM_PL10.fbx、poses.json、input。预览不包含运行时支柱。原生资产已在 Game 内，不运行历史打包脚本。
