# J-35 r126F10

从 J35_AC8 根目录运行 `python deliverables/latest_source/r126f10/build_release.py`。使用已还原依赖的 .NET 9 注册构建器、项目内 retoc、Lua 测试库和 archive/r126F9 的封包。RegistrationBuilder.Program.cs 是本轮构建器的源码快照，工程构建入口是 registration_builder/RegistrationBuilder.csproj。完整运行时 Lua 位于本目录 Game 下。构建只替换机库蓝图资源和三份 Lua，回读 ZIP 和 IoStore 并生成校验文件。

机库 NUKE 展品由 BP_DisplayPlane_J350001_j35 直接绑定 Su-57 的 SM_w_lacm_r0_Closed。Lua 不再替换该展品。局内现有待发挂载位置和缩放沿用原逻辑。轮子逻辑恢复到 v1.1-VisualTest 包中的实现，轮子数据原先已经一致。F8 增加按键时采样及动态网格父组件和替换轮的记录。

待用户观察机库首次及反复切换 NUKE、离地与降落过场、回收终点及手动滑跑。尾部挂架复现时按 F8，可核对尾部部件的实际网格与父组件。补给崩溃仍待转储或稳定复现。
