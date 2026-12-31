# XSWL 材质接入候选 · r126F38-XSWL · 2026-12-18

在 `r126F37` 基线上只修改 XSWL 的 UE 材质/网格覆盖与光束运行时脚本，不修改 F37 的起落架、PL10、SP、注册、AESM 或武器逻辑。

候选 ZIP：`deliverables/AC8J35-Loader-Test-r126F38-XSWL.zip`  
SHA-256：`6e735882c313dca21d6b5eefc363dcc7310edadf6b429f30bd29d5318a2066b1`（52 个成员）

## 改动

1. **UE 材质**：在 UE 5.4.4 中把 `/Game/Mods/AC8XSWL/FX/ElectricBeam/M_XSWL_Beam_{Core,Halo,Spring,Arc}` 原位重建为 Additive / Unlit / Two-Sided 的 Custom 材质，节点公式与 `Art/XSWL/OUTPUT` 的 Blender 候选一致。四个材质均有 `Fade`、`Brightness`、`EmissiveGain` 标量；详见 [XSWL_UE_MATERIALS.md](XSWL_UE_MATERIALS.md)。
2. **四槽接入**：`SM_XSWL_ElectricBeam` 保留 `Core / Halo / Spring / Arc` 四槽及原绑定，网格未重新导入。重建后的 cooked 网格与四个材质位于独立容器：
   `IoStoreLoaderMod/XSWLBeam/XSWLBeam_P.utoc`、`XSWLBeam_P.ucas`。
   `XSWLBeam` 未写入 `loadorder.txt`，按 A→Z 排在 `+AC8J35` 之后加载；同名包由后者覆盖旧 `AC8J35Registration_P` 内的 XSWL 光束包。
3. **取消旧覆盖**：`xswl_launch_visuals.lua` 删除四槽的 `SetMaterial` 覆盖、`M_Hidden` / `MI_TLS_01_Beam4` / `MI_XSWL_CoreBlueStock` / `MI_XSWL_CoreRed_Stock` 加载与断言；直接使用网格四槽新材质。
4. **衰减**：每个角色首次使用光束时创建四个共享 `MaterialInstanceDynamic`（每槽一个），所有段复用。`Fade` 按 `1 - smoothstep(age/3)` 从 1 衰减至 0，`api.update` 与 100 ms 定时器都会推进；`drawSegments` 的新段继承当前 Fade。
5. **自动销毁**：`destroySegments()` 调用 `component:K2_DestroyComponent(component:GetOwner())`，在 3 秒到期（`reason=expired`）、同角色新光束替换（`reason=replaced`）、角色退出/隐藏 `api.detach`（`reason=detach`）时真正销毁组件并清空 `state.segments`。不再使用旧池的隐藏并缩零方案。

## 验证结果

- UE 构建：`ue_validation/ue_build_summary.json`，`ok=true`、`errors=[]`，4 槽接线与 bounds 核对。
- UE 重开校验：`ue_validation/ue_verify_summary.json`，`ok=true`；四材质均 Additive/Unlit/TwoSided，参数与 Custom 节点完整。
- UE Cook（SM5+SM6）：`ue_validation/cook_summary.json`，`Success - 0 error(s), 1 warning(s)`（唯一警告为 UTS 服务不可启动）；4 个材质在 SM5/SM6 均出现实际 shader 编译记录，共 8 条；5 个 cooked 文件齐全。
- Lua 回归：`ue_validation/lua_tests.txt`，`XSWL_LUA_VISUALS_TEST_OK`；覆盖 4 槽共享 DMI、分段创建继承、1.5 s 时 Fade=0.5、2.25 s 递减、3.0 s 到期销毁 20 段、下一发复用 DMI 并 Fade 复位 1.0、替换与 detach 销毁。
- 容器：`ue_validation/container_info.txt`，`retoc verify` 为 `verified`；6 个 chunk = 5 个 ExportBundleData + 1 ContainerHeader；5 个 ExportBundleData chunk ID 与旧 XSWL 光束 chunk 相同，新容器覆盖正确包。
- ZIP：`ue_validation/zip_validation.json`；在 r126F37 的 50 个成员上只改 `xswl_launch_visuals.lua` 并新增上述 2 个容器文件，CRC 通过。

## 复建/复验

```powershell
cd <J35_AC8>\deliverables\latest_source\r126f38_xswl
python -B tests\test_xswl_visuals.py
python -B build_release.py          # 读取 ../../AC8J35-Loader-Test-r126F37.zip，写 ../../AC8J35-Loader-Test-r126F38-XSWL.zip
```

`build_release.py` 会校验基线 SHA-256、Lua 语法、新容器 `retoc verify`、ZIP CRC 与差异白名单，并生成 ZIP sidecar 与脚本差异。

UE 源码（隔离工程重跑时用）见 `ue_src/build_ue_materials.py`、`ue_src/verify_ue_materials.py`；本目录的 `ue_project/` 已包含重建后的四个 `M_XSWL_Beam_*.uasset` 与原 `SM_XSWL_ElectricBeam.uasset`，以及 `Live.uproject` 与 `Config/`，可直接复制到工作区后用 UnrealEditor-Cmd 的 PythonScriptCommandlet 执行。重新 Cook 时依次运行构建、校验与：

```powershell
UnrealEditor-Cmd.exe <Live.uproject> -run=cook -targetplatform=Windows `
  -CookDir=/Game/Mods/AC8XSWL/FX/ElectricBeam -unattended -nosplash -NoCrashDialog -nop4 -DDC=BeamLocal
```

然后把 `Saved/Cooked/Windows/Live/Content/Mods/AC8XSWL/FX/ElectricBeam/` 的 5 对 `.uasset/.uexp` 复制到只含 `Live/Content/Mods/AC8XSWL/FX/ElectricBeam/` 的 stage，运行：

```powershell
E:\AceCombat Programs\J35_AC8\tools\retoc-v0.1.5\retoc.exe to-zen --version UE5_4 --no-parallel stage XSWLBeam_P.utoc
```

## 未验证 / 风险

- 没有实机/游戏内截图、HUD、Bloom、性能或 FPS 实测；本次只验证到 UE 编译器/Cook 与离线 Lua 模拟。实机需观察：四槽颜色是否如 Blender、`[AC8XSWL visuals] ElectricBeam material slots ready=4`、`destroyed ... reason=expired`、连发/替换/切机/返航后无残留组件与残留发光。
- 依赖 IoStoreLoaderMod 的默认 A→Z 顺序：`XSWLBeam` 在 `AC8J35` 之后。如果现场 `loadorder.txt` 显式把 `XSWLBeam` 排在 `AC8J35` 之前，需要改顺序或把新容器合并回 AC8J35 容器。
- 旧 `AC8XSWL` 光束包仍留在 `AC8J35Registration_P` 中作为回退来源；新容器以同名包覆盖。回退到 F37 时请同时移除 `IoStoreLoaderMod\XSWLBeam`，或整包覆盖回 F37（整包覆盖不会删除安装目录里多出的新文件夹；专用工具若只覆盖成员，需手动删该文件夹）。
- 新材质的 `Tint` 旧未用参数是否会出现在材质实例参数列表，已由 `ue_verify_summary.json` 记录原始参数清单；不影响 `Fade` 驱动。若后续改用旧 MaterialControls 或重命名父材质，需重新核对参数名。
