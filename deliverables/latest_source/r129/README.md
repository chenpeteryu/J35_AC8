# AC8J35 r129 · 2026-12-28
r128，基线快照在 ../../archive/r128/source。Game 为运行树，入口 Game/Binaries/Win64/ue4ss/Mods/AC8J35/Scripts/main.lua。由管理器替换旧包，勿混装。正式版 v2.0 保留。
从 J35_AC8 运行 python -B -X utf8 deliverables/latest_source/r129/build.py 测试，加 --build 封包。依赖 tools/lua_test。packrail.py 用 rail/cooked 和本项目 retoc 重新生成单轨容器。原生机体见 ../r126f44/README.md。
模型重建在 E 盘独立目录准备 temp、user、cache、ue/Content，把 rail 复制为 deliverables，把其中 Config 和 Live.uproject 复制到 ue 下，运行 deliverables/cook.ps1。快速烹制在 ue.py 的 -CookAll 后加 -SkipShaderCompile -NoShaderCodeLibrary。只取 ue/Saved/Cooked/Windows/Live/Content/Mods/AC8J35/SPRack 下模型文件至 rail/cooked。Blender 5.2 运行 preview.py 使用原 PL10 模拟工程。rail/loaded.png 为金色单轨与 PL10 接触预览，未验证特殊武器外形。
测试按 PL10 → XSWL → NUKE → PL10 发射 → XSWL → NUKE 重复。核对 J35SP NUKE bodyZ / relativeZ、rail deployed 和 J35TIRE Hangar PlayerPlane。观察滑跑、离地、落地和舱门接缝，日志查 J35TIRE。多次轮换 PL10、NUKE、XSWL、AESM，检查双侧轨道接触、发射后留架、补给无叠架。日志查 J35SP 和 AC8J35 mounts。游戏内待用户观察。

