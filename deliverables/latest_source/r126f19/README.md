# r126F19 · 原生起降状态驱动 J-35 片段

从 J35_AC8 运行 python deliverables/latest_source/r126f19/build_release.py。基线 archive/r126F17，完整脚本见 Game，已验证容器见 gear_container。重建链由 j35-native-audit/build_native_gear_fbx.py、import_native_gear.py、GearBinding/Program.cs 与 GearBinding/relink_zen_gear.py 组成。原版依赖以项目缓存的只读提取素材为输入，保持 Cook UE 5.4 和 retoc 版本。

玩家和机库 J-35 蓝图改用私有 ABP_J35_LandingGear 与 SK_J35_GearNative。原生 FlightEngineBlend、起降状态和辅助片段仍在。Lua 收放覆盖和替换轮停用。保留原收轮静态网格、已验收舵面、Su-57 第一人称、r126F17 外部罩盖试验。检查机库停放、起飞前滑跑、起飞后收轮、降落放轮过场与玩家接管后滑跑。重点看衔接、转向、轮转与悬架。特别留意加载异常，必要时回到 r126F17 比较。

## 封包后复核

UE 对 50 根原生骨的父子层级核对通过，但参考位置存在显著误差，最大 57,072.81 cm。轮转、悬架和过场视觉不能据此判为兼容。按用户要求本轮以已交付的 r126F19 为实测包，后续根据实际表现判断。若严重错位，回退到 r126F17。[参考骨核对](../j35-native-audit/native-gear-reference-contract.json)
