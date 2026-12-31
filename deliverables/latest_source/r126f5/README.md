# r126F5 · PL10、机尾挂件与接地轮模

- PL10 v0.3.0 的旧资源来自 PL-12。此次用 PL10_handoff.zip 的原生 PL-10 LOD0 和 4K Endfield 颜色贴图重建同名资产。待发和 BP_PL10 同时引用新资源。飞行弹体的材质只施加到本机玩家拥有或发射的 BP_PL10，弹体姿态沿用原生发射，模型烘焙朝 UE +X。待发组件用机头方向判别反向，避开上版日志里的 Rotator 回读错误。
- 机库和局内增加骨骼型挂架识别，局内识别的 LACM 挂架仍尝试移到机腹，尾部的非对应挂架隐藏。抓取实际失败对象时，在异常仍可见的场景按 F8，会增加挂架和武器组件路径及变换日志。
- 滑跑时恢复悬挂轮模对位，离地后销毁替换轮并还原原生轮骨，以避免替换轮留在空中。回收过渡仍由原生动画控制。
- 原始动画在 J35_Asset_Handoff/packed_reference/j_35_anim.bin，解码的 TRS 在 Supplement/Native_A2D_TRS.npz。工程已将起落架段导入 Supplement/J35_rebind_review.blend，并导出 SK_J35_GearMotion.fbx。原始动作与 AC8 运行时的收放控制是两个环节。

构建从 J35_AC8 的父目录运行 prepare.py，经 Blender 执行 export_pl10.py，再用 J35_AC8/cache/r126f5/ue/PL10.uproject 执行 UE 5.4 Python commandlet 的 import_pl10.py，随后 Cook Windows。将 Cook 的 PL10 网格、材质和贴图置于 cache/r126f5/stage/Live/Content/Mods/PL10，搭配已有 scriptobjects.bin，用 retoc to-zen 生成 cache/r126f5/cooked/PL10_P.utoc，再运行 build_release.py。

验证：交接清单 SHA-256、Blender 源模型渲染、UE 导入 17,954 三角形及 4096×4096 贴图、简单碰撞、UE Cook、Lua 编译，以及两层封包差异均通过。游戏内待用户观察挂架位置、滑跑与收轮，以及新 PL10 离架后朝向及涂装。
