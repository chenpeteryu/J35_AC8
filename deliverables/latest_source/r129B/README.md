# AC8J35 r129B · 2026-12-29
基线 ../../archive/r128F2/source。旧名 r129 已被 r128F1 用过。只装 AC8J35-r129B.zip，不混装旧版或 esys 分支。
入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。沿用 r128F2 挂架和动画。esys.lua 直接取自 AC8J35-v1.1-esys.2.zip，保留空中目标标识与 250 ms 刷新。
在 E:\AceCombat Programs\J35_AC8 运行 PowerShell
    $env:TEMP=$env:TMP=(Resolve-Path cache).Path
    python -B -X utf8 deliverables/latest_source/r129B/native.py
    python -B -X utf8 deliverables/latest_source/r129B/build.py --build
原生注册容器已生成，可跳过第一步。第二步去掉 --build 仅单测。依赖 tools/lua_test、tools/retoc-v0.1.5、numpy、scipy。旧 packgear.py、Program.cs、packrail.py 仅供查阅前代，不用于当前版。
native.py 从基线替换两个数据块。offsets.txt 是本地 dt_dump 输出附 PropertyData.Offset，使用 881 字节旧表头及 368 字节 Zen 头定位，每次先断言原值。suspension.json 来自 donor_reference_poses.json 中 S_PP0021_su57_GearOn。原生差异详见 ../../archive/r129B/native.json。
实测滑跑看 J35TIRE r129B，正值陷地，负值离地。前定位点含轮心上调 6.3 cm，左右各 8.4 cm。对比收轮后白天和橙光同视角同弹仓，查看 J35 paint。测试舰载任务筛选、弹射和着舰，测三轴、Kulbit 和受损。记录 J35 ready 与满载连续发射 PL10 四次、XSWL 和 NUKE 各一次后装填行为，确认总弹药及换装。确认 AC8J35 ESYS 仅在 J35 任务显示空中单位，比较帧率。待用户观察。
