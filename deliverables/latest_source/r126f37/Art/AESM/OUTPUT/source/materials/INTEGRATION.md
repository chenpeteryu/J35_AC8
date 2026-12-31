# AESM 美术接入契约（主工程负责）

本包只含美术候选：材质公式、生成脚本、纹理、OBJ、参数表和离线预览。**没有**修改拦截/扫描/伤害逻辑，没有打包、没有安装、没有动 `AESM_P` 资源索引。目标资源名按要求保留为 `BP_AESM_Ripple` 与 `BP_AESM_Field`；本包不附 BP 逻辑实现。

## 1. BP_AESM_Ripple

- 组件：单个 Static Mesh 卡，材质 `M_AESM_Ripple`，网格 `SM_AESM_Ripple_Card`（本地 XZ 平面，正面 +Y，原点=圆心，半径 2100 cm = 21 m）。
- 朝向：平面法线 +Y。朝向/追踪/挂点由主工程决定；材质 TwoSided，反转 180° 不应导致不可见。
- 生命周期：3.0 s 结束；2.5 s 时 `RippleMagnitude` 已经为 0（完全不可见），3.0 s 回收由主工程负责。
- 每帧传参（推荐方案 A）：
  - `RippleSize = size(t)`：原 r73 曲线，范围 0.3333–1.0，**无量纲**；不要传 21 或 21*size 这种米值。
  - `RippleMagnitude = magnitude(t)`：原 r73 曲线，0 / 0.5 / 2.5 s 分别为 0 / 1 / 0。
  - `Pulse = 1`，`Opacity = 1`，`UvRadialSpan = 1`。
- 尺寸口径：
  - 卡半径 21 m；外环的位置是卡半径的 0.72 倍（`OUTER_RING_FRACTION`）。
  - 可见外环半径 = `actor_uniform_scale × 21 m × 0.72 × RippleSize`。
  - 旧预览的 `21 × size × 0.72` 只是同一口径的对照，**不是实机测量**。
  - 若改用方案 B：actor 均匀缩放 `RippleSize` 且材质 `RippleSize=1`，视觉等价；不要两边同时乘。
  - 若主工程此前把 21 m 作为材质 `RippleSize` 传入，请改为除以 21（传归一化值），否则环不会出现在卡内。
- 旧网格兼容：
  - 旧网格 (SM_AESM_Ripple) 是 6.257 cm 宽、中心 Y 偏 +19.88 cm、UV.y 只有 0..0.049805；不要把它当新卡直接配 1.0 的 `UvRadialSpan`。
  - 如果必须暂用旧网格：`UvRadialSpan=0.049805`，并把 actor/组件缩放调整到卡半径 21 m（约 671.2×旧尺寸；注意旧网格自身有 +19.88 cm Y 偏移，需要补偿 pivot）。
  - 推荐直接换 `SM_AESM_Ripple_Card`，一次清掉偏移、UV 与单位问题。
- 时间曲线与数值：`../params/ripple_timeline_20fps.csv`、`../params/ripple_keyframes.csv`；实现见 `../aesm_design.py` 的 `ripple_envelope()`，与 `reference/r73_curve.lua.txt` 逐式一致。

## 2. BP_AESM_Field

- 与 `BP_AESM_Ripple` 完全独立：不共用材质、纹理、参数、生命周期或生成/销毁逻辑；不要把涟漪“烘焙”进领域材质。
- 组件建议（同一 actor 内，本地坐标同一原点）：
  - `Shell`：`SM_AESM_Field_Sphere`，材质 `M_AESM_Field_Shell`，scale = 1（半径 600 m = 60000 cm，原点在球心）。
  - `RingA`：`SM_AESM_Field_Ring`，材质实例 `MI_AESM_Field_RingA`，roll = +25°、初始 yaw = 0°、yaw(t) = +12°/s · t。
  - `RingB`：同一环形网格，材质实例 `MI_AESM_Field_RingB`，roll = -25°、初始 yaw = 90°、yaw(t) = 90° − 12°/s · t。
  - 两环绕领域本地 Z 轴反向旋转；变换对环形平面按 `Rz(Yaw(t)) · Rx(Roll)` 作用（等价于 FRotator(Pitch=0, Roll=±25°, Yaw=θ(t)) 的设定，若工程使用四元数请保持同一顺序）。
- 参数：
  - Shell：`ShellOpacity=0.18`、`PulseAmplitude=0.12`、`PulsePeriod=2.4`、`PulsePhase=0`、`FieldOpacityScale=1`。
  - 环：Ring A 0.34 / Ring B 0.26，同样的 2.4 s 脉冲。
  - 关掉：独立关闭组件可见性，或 `FieldOpacityScale=0`（可做淡出）；不要销毁 `BP_AESM_Ripple` 的组件，也不要用涟漪的 `RippleMagnitude` 驱动领域。
  - 脉冲相位：UE 材质用 `Time` 节点（世界时间）。若要求领域生成瞬间的透明度正好从 0.18 开始，主工程在生成/启用时设置 `PulsePhase = -2π × 当前世界时间 / 2.4`（或把 `PulseAmplitude=0` 并在 BP 里按本地时间驱动 `FieldOpacityScale`）。离线预览以 t=0 为生成时刻。
- 颜色、半径、环宽、初始角等见 `../params/aesm_params.json` 的 `field` 段。

## 3. 本包未做的事情

- 没有创建/修改实际 Blueprint 蓝图资产（主工程负责接入、组件层级、`BP_AESM_Ripple` / `BP_AESM_Field`）。
- 没有 UE 渲染截图或实机截图：预览均为 Python 软件渲染。
- 没有改动输入里的 `M_AESM_Ripple` / `BP_AESM_Ripple` / 网格 / 纹理原始资产；`ue/Content/F36H1_Candidate/` 是隔离工程中制作并编译的**候选**材质、纹理、MI（路径为 `/Game/F36H1_Candidate/`，不是旧 BP 引用的 `/Game/Mods/AESM/FX/`），需要主工程迁移/重指。
- UE 候选 `M_AESM_Ripple` 的 `UvRadialSpan` 默认是 1.0（配合新卡）；不要直接把它接到旧网格而不做缩放/UV 处理。旧兼容值见上文。
- 未在 UE 内导入/验证 OBJ 的最终朝向/UV/缩放，未做 UE 画面和实机测试。
