# F37 工程整合候选 · 2026-12-18
在 E:/AceCombat Programs/J35_AC8 下将 TEMP 和 TMP 设为项目 cache，运行 python -B deliverables/latest_source/r126f37/build.py。依赖 tools/retoc-v0.1.5、tools/lua_test、deliverables 的 F36 原包及 parallel_development/F36-H1 的 G04、PL10 A6、SP B4 分支原包及各自校验和测试。Game 是完整发布树。复建会刷新 Game 和候选 ZIP。分支源码入口分别为 03_Gear/deliverables/G04.1、04_Mounts/deliverables、04_Mounts/SP/deliverables。起落架模拟在 Game 下 AC8J35/Scripts 工作目录用项目 Lupa 执行 test_native.py 的 Lua 模拟段。
专用工具整包切换。机库检查两翼 PL10 角度和双轨、轮胎接地。任务首次滑跑、收放、三次补给与复飞，观察 G04CSV、G04ERR、J35SP 和 J35TAIL。检查开舱换装、发射、尾挂阴影、长停及 SP 实体穿插。回退时用专用工具清除候选的独立图和轨道容器后恢复 F36。
Art 下两个 OUTPUT 为合入的美术源码与预览，分别从对应目录运行 python -B check.py 和 python -B check.py --return。候选 ZIP 仍使用基线特效。AESM 需要制作运行时领域与涟漪蓝图、网格导入、朝向、尺寸、销毁与 Cook，XSWL 需要把 Blender 节点转换为 UE 材质并接入四槽与衰减。详见各 OUTPUT/NOTES.md。
