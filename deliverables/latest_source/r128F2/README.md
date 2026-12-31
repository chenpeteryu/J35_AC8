# r128F2 · 2026-12-28
基线为 ../../archive/r128F1/source（原包名 r129）。运行入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。用专用工具仅加载新 ZIP。
从 E:\AceCombat Programs\J35_AC8 执行，TEMP、TMP、DOTNET_CLI_HOME、NUGET_PACKAGES 均设为该目录下 cache。保留 Game 完整树时只需最后一步，去掉 --build 可单测。
1. dotnet run --project deliverables/latest_source/r128F2/Gear.csproj -p:UseSharedCompilation=false
2. python -B deliverables/latest_source/r128F2/packgear.py
3. python -B -X utf8 deliverables/latest_source/r128F2/build.py --build

重做网格依赖 .NET 9、Program.cs 列出的本地 UAssetAPI、AC8.usmap、PW、Su57 和 registration_staging，需保留 cache/r126f6/stage/scriptobjects.bin、tools/retoc-v0.1.5、tools/lua_test。程序只在 J35 私有网格添加四个 Socket。局部位置由 Su57 悬挂参考姿态逆变换得到，目标轮心前 (398.09,0,-205.77)，后 (-125.06,±176.3,-210.2)，轮底再减 28.4166/41.2577 cm。保留原动画与挂载。旧版资料见 G:\AceCombat8_Archive\archive。
实机检查滑跑首帧、翼面、抬轮和落地。UE4SS.log 搜 J35TIRE F2，sinkCm 正值表示陷入，负值表示悬空，? 表示无读数。socketLocalZ 为隐藏组件局部值，会受悬挂动画影响。比对同一机位与阶段。游戏内待用户观察。
