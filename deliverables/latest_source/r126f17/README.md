# r126F17 · J-35 座舱罩闭合接管候选

从 J35_AC8 运行 python deliverables/latest_source/r126f17/build_release.py。需要 archive/r126F16 封包、Lua 测试库及本目录 canopy_container。Cook 资产和源 FBX 来自 VisualAcceptance/Canopy/r126F14-1，按 import_canopy_lid.py 导入后 Cook，取活动罩盖网格、骨架、动画、自建玻璃材质另打 IoStore 包。Game 目录为完整运行时 Lua。

只观察机库出发的 J-35 玩家机体。原罩盖骨骼相对参考姿态的角度连续下降时，播放自有 3.333 秒片段，同时隐藏原活动罩盖骨。片段结束后恢复原罩盖显示。假定供体参考姿态可用于识别闭合趋势，使用自有片段的时长，实际过场时序、资产装载和显示切换待实测。

验收时在机库出发过场观察全开停留、连续闭合、末端接缝与玻璃观感。日志出现 closure clip started 和 completed 表示候选路径触发并结束。
