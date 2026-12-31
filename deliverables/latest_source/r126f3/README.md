# r126F3 机库、弹仓和起落架测试

以 archive/r126F2 中的封包为基线。完整运行时 Lua 位于本目录 Game 树。使用项目 Python 运行 python deliverables/latest_source/r126f3/test_visuals.py 和 python deliverables/latest_source/r126f3/build_release.py（命令从 J35_AC8 根目录执行）。依赖 tools/lua_test。构建比较器限制改动范围为七个 Lua 文件，并回读 ZIP 及生成 SHA-256。

- 机库去除将特武展品移入弹仓的局内定位调用，继续使用游戏的展台定位。隐藏机尾中央范围内已识别的武器挂架网格。机旁原版 EML 展品缩至 80%，仅缩放网格。NUKE 已使用 LACM。当前工程、PW-Mk.I 和两份原版隐身机显示蓝图的本地引用中未定位到 ESM 独立展品，AESM 先沿用现有 SASM 展品。
- 局内按当前槽位控制匹配的外观组件，不修改碰撞或发射。自制 EML 显示要求 XSWL 已选中且发射器已离开收纳态。PL10 同时匹配私有及 r0 待机网格，分别执行方向与底色更新，避免其中一项失败阻止另一项。
- 起落架沿用原可正常放下的片段，回收按 GearDownRate 逆向采样。过渡中保持两套原生网格隐藏。替换轮只在完全放下时显示，回收和中间态由烘焙片段提供轮子。[回收参考帧](../../VisualAcceptance/Gear/J35-r126F3-retract-reference.png)取自现有独立预览的源姿态。

本地已通过 Lua 编译、机库网格筛选与缩放模拟、起落架回收采样与端点切换模拟及 ZIP 差异校验。游戏内待用户观察机尾、三个展品及小车位置、PL10 朝向和涂装、循环换武器以及收放起落架。AESM 的真实 ESM 展品仍需定位。

### 原版 ESM 展品溯源

从原版 IoStore 提取 195 个匹配 BP_PlayerPlane_ 的资产和 36 个 BP_DisplayPlane_ 资产。载有 BP_plwp_esm_a0 的玩家机为 PP0010_e18g 和 PP0031_e06b。其配套机库蓝图中的武器模型导入分别为 SM_w_4aam_a0 和 SM_w_lagm_a0，均对应各自的另一件武器。PP0038_adfx02_L001 引入了 SM_w_ecmp_x0，与 SM_WR_iews_x0 同属该机展示资产，不能据此视为 ESM 原版展品。该证据说明两架原版 ESM 机体没有可直接采用的独立 ESM 预览网格。

局内 UE4SS 记录最后写入时间早于 r126F3 封包。该记录只能用于基线排查，不能用于验证 r126F3。
补充切换模拟 testSelection 已通过，覆盖 PL10、XSWL、NUKE、AESM 槽位，组件换新、原生隐藏状态恢复及无关组件隔离。此模拟验证脚本筛选和切换，实际挂载模型身份、朝向和材质仍需局内验证。
补充 testPl10 模拟已通过。覆盖 r0 网格匹配、材质创建失败后仍能修正朝向、材质重试与原生重置旋转后恢复校正。这些检查不验证游戏中网格的实际朝向或材质渲染。
