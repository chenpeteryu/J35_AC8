# r126F42 测试版
在 J35_AC8 根目录运行 PowerShell，先设 $env:TEMP=$env:TMP=(Resolve-Path cache).Path，再运行 python -B deliverables/latest_source/r126f42/build.py --test。去掉 --test 重建 ZIP 和 SHA256。使用随项目提供的 Python 3.10 环境、tools/lua_test、04_Mounts 测试和 archive/r126F41-E1 基包。Game 为完整发布树。仅用管理器单独加载 F42，清除上一版 XSWLBeam_P 覆盖。验证顺序见统一日志。
以下为历史 E1 资源构建说明，勿用旧脚本覆盖 F42 发布树。

# r126F41 E1 · J-35 Master
完整发布树 Game，从 F40a 增量生成。仅用专用安装工具加载本版 ZIP，勿叠加旧版。源资产为 ../DeepSeek's Workspace/wt_nuke/dist/NUKE_HANDOFF_2026-12-22_COMPLETE.zip 的 01_FINAL_UE_VOLUME/NukeBake/Content/NukeBaked/NukeGoldenE1.uasset。原包内含烘焙源码和 VDB。未使用调色版。
在 J35_AC8 根目录 PowerShell 执行。保留现有 E1Cook 可直接复用已生成内容，完整重建使用干净 E1Cook。
~~~
$p='deliverables/latest_source/r126f41'
New-Item -ItemType Directory -Force E1Cook/Content/NukeBaked,E1Cook/Config
$env:TEMP=$env:TMP="$PWD\E1Cook"
Copy-Item $p/Live.uproject E1Cook
Copy-Item $p/DefaultEngine.ini E1Cook/Config
tar -xf "../DeepSeek's Workspace/wt_nuke/dist/NUKE_HANDOFF_2026-12-22_COMPLETE.zip" -C E1Cook/Content/NukeBaked --strip-components 4 01_FINAL_UE_VOLUME/NukeBake/Content/NukeBaked/NukeGoldenE1.uasset
Copy-Item deliverables/latest_source/r126f40a/Game $p -Recurse -Force
python -B $p/prepare.py
& .\$p/ue.ps1 material
& .\$p/ue.ps1 cook
& .\$p/pack.ps1
~~~
UE 5.4，retoc 0.1.5，项目 tools/lua_test 的 lupa 和 parallel_development/F36-H1/04_Mounts 测试。用 python -B $p/build.py 可单独重测和封包。probe.py 在 UE Python commandlet 下测包围盒。preview.py 使用 wt_nuke 工作目录内 VDB 读取器输出的原始 _0.raw，NumPy/OpenCV 正交积分，未使用 _1.raw。
命中后观察 0–12 秒云柱是否朝上、固定在爆点、是否重叠旧烟；检查近远距离白闪、冲击波、滤镜淡出、伤害及连续命中。日志查 E1 volume started / E1 fallback。首次同步载入可能卡顿。组件创建成功但游戏关闭体积渲染时不能自动检测黑屏或缺云。
