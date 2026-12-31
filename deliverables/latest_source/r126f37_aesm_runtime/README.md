# r126F37 + AESM 运行时接入（候选）

基于 `AC8J35-Loader-Test-r126F37.zip`，只改 AESM：把 `Art/AESM/OUTPUT` 的候选美术做成 UE 5.4.4 运行时资产，导入网格，制作运行时蓝图，接入尺寸/朝向/生命周期，完成 Cook、IoStore 和整包回建。

- 整包候选：`deliverables/AC8J35-Loader-Test-r126F37-AESM.zip`，SHA-256 `4176df8b3a04793b58903679d74aec32f1f47a1cfbde175a6981cc2040a72bc1`
- AESM 增量包：`deliverables/F36-H1/F36-H1-02_AESM_RUNTIME.zip`（脚本 + AESM_P + evidence；哈希见同目录 `.sha256` 和包内 `evidence/`）

- 整包候选：[AC8J35-Loader-Test-r126F37-AESM.zip](../../AC8J35-Loader-Test-r126F37-AESM.zip)（同目录 `.sha256`）
- 基线：`AC8J35-Loader-Test-r126F37.zip`
- 构建脚本：`build.py`（从 F37 基线替换 5 个 AESM 成员；`aesm_field.lua` 内容不变，所以实际差异为 4 个成员）

## 1. 实际改动

### 1.1 UE 资产（mesh_cook，`/Game/Mods/AESM/FX`）

| 资产 | 说明 |
|---|---|
| `M_AESM_Ripple` | 按美术规格（显式 `RippleSize`/`RippleMagnitude`）重建的参考材质 |
| `M_AESM_Ripple_Runtime` | 运行时自驱动涟漪材质：`Time - StartTime` → 精确 r73 包络；`SizeScale` 接收世界尺寸；`StartTime` 由适配层在生成时写入 |
| `M_AESM_Field_Shell` / `M_AESM_Field_Ring` | 600 m 壳体 / 双环材质，Time+PulsePhase 驱动 2.4 s 脉冲 |
| `MI_AESM_Field_RingA/B` | 环 A/B 颜色与不透明度实例（0.34 / 0.26） |
| `T_AESM_Ripple_Radial` | 1024×8 RGB 线性 mask（R core / G glow / B ink） |
| `SM_AESM_Ripple_Card` | 涟漪卡，半径 2100 cm（21 m），XZ 平面，法线 +Y，原点居中 |
| `SM_AESM_Field_Sphere` | 领域球壳，半径 60000 cm（600 m） |
| `SM_AESM_Field_Ring` | 圆环，外半径 60000 cm、内半径 59200 cm（宽 8 m），XY 平面 |
| `BP_AESM_Field` | Actor 运行时蓝图：`Shell` + `RingA` + `RingB` 三个 `StaticMeshComponent`，各带 ComponentTag；RingA Roll=+25°、Yaw=0°，RingB Roll=-25°、Yaw=90° |
| `BP_AESM_Ripple` | Actor 运行时蓝图：`RippleCard` 组件，带 ComponentTag；相对 Yaw=-90°，使网格正面 +Y 对齐 actor +X（便于朝向玩家） |

蓝图是带网格/材质/标签的组件容器；逐帧覆盖材质参数、环旋转、涟漪朝向与销毁由 `main.lua` 的适配层 + 自驱动材质完成（没有 Blueprint 事件图，也没有新增运行时代码模块）。

### 1.2 运行时适配（`Game/.../Mods/AESM/Scripts`）

**`aesm_fx.lua`**
- 默认半径改为 60000 cm（600 m）；`rippleScale=0.035` → 涟漪卡全尺寸 2100 cm（21 m）。
- 修正“生成失败也计数”：只有 `spawnRipple` 返回有效 handle 时才递增 `state.ripples`。
- 修复生命周期：成功生成后调用 `deps.scheduleDestroy(handle, 3.0, now)`；reset 时销毁领域 Actor 与所有已记录涟漪。
- 环旋转改为 `spinDeg = 12°/s × t`（绝对角度，不受 tick 周期抖动影响）；不再向材质重复写旧版 `Pulse`/`RingSpinOuter`（脉冲由材质 Time 驱动）。
- `activate` 调用新的 `deps.prepareField`；`tick` 只负责跟随移动与 `RingSpin`。

**`main.lua`**
- 新增内置适配层（放在现有脚本内，不改 `aesm_field.lua` 的伤害/反导逻辑）：
  - `componentByTag`：按标签 `AESM_Field_Shell` / `AESM_Field_RingA` / `AESM_Field_RingB` / `AESM_RippleCard` 找组件。
  - `ensureFieldVisuals` / `createMID`：为壳与双环创建 Dynamic Material Instance；激活时把 `PulsePhase` 设为 `-2π·now/2.4`，保证生成瞬间壳层为 0.18，之后按材质 0.18±12% 脉冲。
  - `setRingSpin`：用 `K2_SetRelativeRotation` 写 A 环 `(Yaw=+spin, Roll=+25°)`、B 环 `(Yaw=90°−spin, Roll=−25°)`；`fx.tick` 改为每 100 ms 循环调用，实际 12°/s 反向旋转。
  - `spawnRipple`：生成时按“涟漪点→玩家机体位置”计算朝向（billboard），并把 `SizeScale = size/2100`、`StartTime = now` 写入涟漪 MID；同时 `SetLifeSpan(3.0)`。
  - `scheduleDestroy` + 100 ms 清理队列（3 s 兜底销毁）；玩家 EndPlay 时 `fx.reset()` 后清理队列。
- `fieldParam` 适配 `Radius`（固定 600 m，无 actor 缩放）、`Opacity`（写 `ShellOpacity`）、`RingSpin`。
- `CONFIG.fx` 原有参数保持：`domeOpacity=0.18`、`pulsePeriodS=2.4`、`ringSpinDegPerS=12`、`rippleScale=0.035`、`rippleLifeS=3.0`。

### 1.3 IoStore 容器

`Game/Binaries/Win64/ue4ss/Mods/IoStoreLoaderMod/AESM/AESM_P.utoc/.ucas` 由：

1. r126F37 现有 `AESM_P` 经 `retoc to-legacy` 取出当前的 `BP_AESM` 与 `DT_AESM` 和 `scriptobjects.bin`；
2. 与 `mesh_cook/Saved/Cooked/Windows/Live/Content/Mods/AESM/FX` 下本次 Cook 的 12 个 FX 资产合并；
3. `retoc to-zen --no-parallel --version UE5_4` 重新打包。

回读（`retoc to-legacy`，配合本机 global 容器）提取 **14 个资产 + scriptobjects.bin，0 失败**；包含 `BP_AESM`、`DT_AESM`、两个运行时 BP、四个材质、两个材质实例、三个网格、纹理。清单见 `evidence/container_roundtrip.txt`。

## 2. 验证结果

| 项目 | 结果 |
|---|---|
| UE 5.4.4 材质/蓝图创建 | 0 errors（`evidence/author_ue2.log`、`ue_author_report.json`） |
| 材质重编译检查 | 0 errors；`M_AESM_Ripple_Runtime` 实际参数 `Tint/TintInner/InkTint/RippleTex/StartTime/Opacity/UvRadialSpan/SizeScale` |
| BP 组件核对 | `BP_AESM_Field`：Shell/RingA/RingB 的网格、材质、标签、初始旋转正确；`BP_AESM_Ripple`：RippleCard 标签、网格、材质、相对 Yaw -90° 正确（`evidence/ue_verify_report.json`） |
| 网格尺寸 | Card 2100×0×2100 cm；Sphere 60000³ cm；Ring 60000×60000×0 cm；原点均居中 |
| Windows Cook | 502 包；`Success - 0 error(s), 0 warning(s)`；12 个 FX 资产均有 cooked `.uasset/.uexp`（`evidence/cook.log`） |
| IoStore | `retoc verify` 通过；`to-legacy` 回读 14 个资产 + scriptobjects，0 失败 |
| Lua 语法 | `main.lua`、`aesm_field.lua`、`aesm_fx.lua` 通过 pinned lupa 编译 |
| Lua 行为级自检 | 45 项，0 失败（`evidence/lua_selftest.txt`） |
| 运行时包络 | HLSL 包络公式在 0/0.25/0.5/1.1/1.65/2.05/2.5/3.0/4.0 s 与美术曲线一致（见报告） |
| 整包 ZIP | 50 项，CRC 通过；实际变化 4 项：AESM `main.lua`、`aesm_fx.lua`、`AESM_P.utoc`、`AESM_P.ucas` |

## 3. 复现

1. **制作资产**（在 `mesh_cook` 隔离工程；脚本来自 `evidence/author_aesm_runtime.py`，运行时把输出路径改为本机实际路径）：
   ```powershell
   & 'E:\Epic Games\UE_5.4\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' `
     'E:/AceCombat Programs/J35_AC8/mesh_cook/Live.uproject' -run=pythonscript `
     -script='<path>/author_aesm_runtime.py' -unattended -nop4 -nosplash -AllowCommandletRendering
   ```
2. **Cook**：`UnrealEditor-Cmd.exe Live.uproject -run=cook -targetplatform=Windows -CookDir=<mesh_cook>/Content/Mods/AESM/FX -Unattended -nullrhi`。
3. **打包**：以 r126F37 `AESM_P` 的 legacy 提取为底（`retoc to-legacy`），加入 `scriptobjects.bin` 与 Cooked FX，运行 `retoc to-zen --no-parallel --version UE5_4 <staging> AESM_P.utoc`。
4. **整包**：在 `J35_AC8` 根目录运行 `python -B deliverables/latest_source/r126f37_aesm_runtime/build.py`。

## 4. 未验证 / 限制

- **未在游戏中实测**：没有启动 AC8，也没有安装该模组；发射 AESM、切换武器、任务结束清理、多个涟漪同时存在、真实相机朝向和 HUD 观感均未验收。
- **适配层依赖已验证的 UE4SS 模式**：`FindComponentByTag`、`CreateDynamicMaterialInstance`、`SetScalarParameterValue`、`K2_SetRelativeRotation`、`SetLifeSpan` 在现有其他模组脚本中有同类用法，但新的 AESM 组合路径未经过实机验证。
- 蓝图没有事件图：BPs 提供组件、标签和物理布局；动画由材质 Time/MID 参数与 Lua 适配层驱动。若要求“蓝图内建事件图”，还需补 C++/Blueprint 图作者步骤，但运行时不需要额外模块。
- 没有 UE 渲染截图；上一轮 `Art/AESM/OUTPUT/preview` 仍是离线软件渲染。
- 固定 600 m 视觉半径，未做 `domeScale≠1` 的缩放实现（当前 CONFIG 为 1.0）。
- `AESM_P.pak` 为 347 B 的 retoc 存根，与 F37 基线一致未纳入整包；回读只使用 `.utoc/.ucas`。
