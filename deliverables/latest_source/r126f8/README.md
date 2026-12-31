# r126F8 · PL-10 待发对齐

从 J35_AC8 根目录运行 python deliverables/latest_source/r126f8/test_alignment.py 和 python deliverables/latest_source/r126f8/build_release.py。构建依赖 tools/lua_test 和 archive/r126F7 中的基线包。

仅更新 pl10_mount_visuals.lua 的机内静态待发网格姿态。按机身朝向校正两枚弹体，保持现有挂点位置、发射控制和涂装。模拟通过非水平姿态下左右网格偏斜、原生重置后重新校正及原有垂直偏移只执行一次。游戏内验收需对照弹舱开门、补弹及发射后画面。
