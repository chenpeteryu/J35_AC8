# F36-H1 / 02_AESM · 交付说明

日期：2026-12-18
范围：AESM 拦截涟漪 + 独立领域外观的美术候选。只改美术候选，不改拦截/扫描/伤害逻辑，不打包、不安装、不改 `AESM_P` 索引。

## 1. 交付内容

- `source/`：可编辑源码、HLSL 材质公式、纹理生成、网格生成、离线预览渲染、参数表、自检与复现脚本；`source/ue/` 为 UE 资产制作/校验脚本。
- `preview/`：固定曝光、固定尺度的分帧 PNG、GIF、对比图、可辨性与 HUD 避让示意图。
- `ue/`：UE 5.4.4 候选材质/纹理/MI 资产（`Content/F36H1_Candidate/`）、编译验证摘要与完整日志；`UE_COMPILE_VERIFICATION.md`。
- `NOTES.md`：本文件。

**验证边界（明确区分）**

| 项目 | 状态 |
|---|---|
| 离线软件渲染预览 | 已完成（本包 `preview/`） |
| UE 5.4.4 材质图编译 / 资产保存 | **已完成**：隔离工程、PCD3D_SM5 Editor、`Success - 0 error(s)`、`Shaders left to compile 0`；见 `ue/UE_COMPILE_VERIFICATION.md` |
| UE 渲染截图 | **未做** |
| UE 内网格导入/UV/朝向验证 | **未做** |
| 实机游戏截图 | **未做** |
| Blueprint / 玩法逻辑 / 打包 / 安装 | 未触碰（主工程负责） |

`reference/` 里的旧 `work/r73.png` 和 GIF 是旧网格软件模拟，不是蓝图运行；本包的候选预览同样是离线软件模拟，**不能当成 UE/实机验证**。

## 2. 涟漪（BP_AESM_Ripple / M_AESM_Ripple）

### 2.1 时间曲线

直接沿用 `reference/r73_curve.lua.txt` 的 Hermite 曲线，未改。`aesm_design.py::ripple_envelope()` 与旧式逐项一致。

| t / s | RippleSize | 强度 | 外环 / m（预览口径） |
|---:|---:|---:|---:|
| 0.00 | 0.333333 | 0% | 5.04 |
| 0.50 | 0.348449 | 100% | 5.27 |
| 1.10 | 0.423265 | 43% | 6.40 |
| 1.65 | 0.570272 | 14% | 8.62 |
| 2.05 | 0.737911 | 3% | 11.16 |
| 2.50 | 1.000000 | 0% | 15.12 |
| 3.00 | 1.000000 | 0% | 15.12 |

强度在 0 / 0.5 / 2.5 s 为 0 / 1 / 0；2.5–3.0 s 强度保持 0，3.0 s 生命周期结束（销毁由主工程负责）。

### 2.2 尺寸与单位

- 新卡 `SM_AESM_Ripple_Card`：半径 **2100 cm = 21 m**（UE 单位 1 uu = 1 cm），这就是任务里的“涟漪尺寸参数 21 m”。
- 本地平面 **XZ**，正面轴 **+Y**，原点在圆心（清掉旧网格 +19.88 cm 的 Y 偏移），法线 +Y，材质 TwoSided。
- UV：`UV.x = 角度/2π`，`UV.y = 径向距离/2100 cm`（圆心 0，盘缘 1）。材质用 `UV.y`，不再复用旧网格 0–0.049805 的中心裁切。
- 外环位置是卡半径的 0.72 倍：`可见外环半径 = actor 均匀缩放 × 21 m × 0.72 × RippleSize`。旧预览的 `21 × size × 0.72` 只作对照口径，**不是实机测量**。
- 旧网格兼容开关：材质 `UvRadialSpan=1.0` 用于新卡；若临时必须用旧网格，设 0.049805 并处理旧偏移/缩放（详见 `source/materials/INTEGRATION.md`）。建议直接换新卡。

### 2.3 外观

- 保留青蓝双环语言：外环青蓝 `#4CE8FF`，内环稍蓝 `#6FCBFF`。
- 径向 profile 仍为双环：外环平台中心 r≈0.72（0.665–0.785），内环中心 r≈0.43（0.385–0.480），另加柔和 glow 与更宽的深蓝分离边（ink, `#051729`）。
- 新增 `InkTint` / `TintInner` / 纹理的 B 通道 ink mask，用于日光、雪地这类亮背景：外缘有深蓝细边压住对比，暗背景下 ink 自然隐没。外环/内环位置仍对应旧双环语言。
- 峰值合成不透明度 **0.773**（`RippleMagnitude=1`），圆心与两环之间 alpha = 0；内环比外环弱（核心权重 0.78，alpha 0.640 峰值）。不设整盘填充，以避让 HUD 中心/读数区；`preview/ripple_hud_mock.png` 只是示意 HUD（非游戏 UI）。
- 纹理 `T_AESM_Ripple_Radial`：1024×8 RGB8 线性 mask（R core / G glow / B ink），sRGB OFF、Clamp、Bilinear、NoMipmaps。
- 材质设置：Surface / Translucent / Unlit / TwoSided；投影由主工程组件/材质编辑器关闭（UE Python 未暴露 `cast_shadow`，脚本未设置）。参数名保留旧资产：`Tint`、`Opacity`、`RippleMagnitude`、`RippleSize`、`Pulse`、`RippleTex`；新增 `TintInner`、`InkTint`、`UvRadialSpan`。完整公式和参数表见 `source/materials/UE_MATERIAL_SPEC.md`、`source/materials/*.hlsl.txt` 与 `source/params/aesm_params.json`。

## 3. 领域（BP_AESM_Field，独立、可关闭）

- 与涟漪完全分离：独立材质、纹理/网格、参数、生命周期；没有把两者烘焙。主工程把领域作为独立 actor/组件勾挂和销毁。
- 半径 **600 m**（球网格半径 60000 cm），原点在球心。
- 球壳：低透明，`ShellOpacity=0.18`，第一项参数；`opacity(t)=0.18×(1+0.12×sin(2πt/2.4))×FieldOpacityScale`。t=0 精确 0.18；范围 0.1584–0.2016；周期 2.4 s；仅透明度脉冲，不改变半径。UE 材质用世界 `Time` 节点；要让生成瞬间正好是 0.18，主工程启用时把 `PulsePhase` 设为 `-2π×当前世界时间/2.4`，或由 BP 用本地时间驱动 `FieldOpacityScale`。
- 两条反向旋转环：环速 12°/s，绕领域本地 Z 轴；A 为 `Rz(+12°/s·t)·Rx(+25°)`，B 为 `Rz(90°−12°/s·t)·Rx(−25°)`。环外半径 600 m，宽 8 m；A 透明度 0.34、B 0.26。旋转由 BP 组件变换完成，不用 UV 滚动冒充。
- 关闭：组件隐藏或 `FieldOpacityScale=0`。本包不含关闭逻辑，只提供美术。
- 颜色：壳 `#3E8FB8`；环 A `#7FE9FF`、环 B `#A6C8FF`。
- 注意：UE 球壳材质 TwoSided；离线预览按**单个表面 0.18** 显示（玩家在领域内时只看到一层内表面）。从球外看 UE 会叠前后两层，若要求外部合计 0.18，请只保留一个可见面或把每层改为 0.09 并记录。

## 4. 预览

全部为固定曝光（0 EV）、固定正交尺度的离线软件渲染，线性光 alpha 合成后转 sRGB；无 bloom、无自动曝光。

- 涟漪主图：`preview/ripple_face_frames.png`（0、0.5、1.1、1.65、2.05、2.5、3.0 s + 1.1 s 斜视；40 m × 30 m 视野）。
- 斜视图：`preview/ripple_oblique_frames.png`（仰角 45°，同一世界尺度）。
- 可辨性：`preview/ripple_readability_day_snow_dark.png`（日光/雪地/暗背景 × 0.5/1.1/1.65 s）。
- HUD 示意：`preview/ripple_hud_mock.png`（非游戏 HUD，只检查中心区）。
- 动画：`preview/ripple_face.gif`、`preview/ripple_oblique.gif`（61 帧 @20fps，0–3 s；末帧停留 0.6 s 展示完全消失）。
- 旧/新对比：`preview/ripple_old_vs_candidate.png`（旧方程与候选同一 21 m 尺度、同一曝光），`preview/ripple_curve_comparison.png`（曲线与关键值），`preview/legacy_r73_reference.png`（原参考图，只作对照）。
- 领域：`preview/field_frames_dark.png`、`preview/field_frames_day.png`（1800 m × 1350 m 正交，0/0.6/1.2/1.8/2.4 s）、`preview/field_toggle.png`（关/开）、`preview/field_pulse_rotation.gif`（30 s @5fps 无缝环转+脉冲）、`preview/field_pulse_curve.png`。
- 单帧 PNG 在 `preview/ripple_frames/`（7 个关键时间 × 正面/斜视）。

可见性证据：自检脚本确认 **0、2.5、3.0 s 的正面与斜视帧与纯背景逐像素相同**；2.5/3.0 s 强度=0、材质 alpha=0。见 `preview/validation_report.md`。

## 5. 复现

在 `02_AESM/OUTPUT/source` 下（Python 3 + NumPy + Pillow + 微软雅黑）：

```powershell
python -B make_textures.py
python -B make_meshes.py
python -B make_params.py
python -B render_previews.py
python -B verify_output.py
python -B ..\..\check.py --return
```

`preview.ps1` 原脚本因本机 PowerShell 执行策略无法直接运行，已按等价环境变量直接执行 `preview.py` 完成了对原始素材的检查（原始输入未改，`check.py` 验证通过）。

## 6. 自检与限制

- `verify_output.py`：40/40 通过（曲线端点、alpha、纹理、网格 UV/法线/原点、消失帧逐像素、领域脉冲/环角、禁止的运行时文件）。
- `check.py --return` 另行验证原始素材未变、输出结构合格，并生成 `SHA256SUMS.txt`。
- UE 5.4.4 材质图编译与保存已在隔离工程通过（3 个材质、2 个 MI、1 个纹理；0 errors）。候选资产在 `/Game/F36H1_Candidate/`，不是旧 BP 引用的 `/Game/Mods/AESM/FX/`；主工程需迁移/重指，并自行制作 `BP_AESM_Ripple` / `BP_AESM_Field`。详见 `ue/UE_COMPILE_VERIFICATION.md`；该节只证明 UE 材质编译，不证明 UE 画面或实机。
- 未验证：UE 静态网格导入后的实际朝向/UV/缩放、UE 透明排序/色调映射与 bloom 对观感的影响、实机拦截时序/尺寸/朝向/挂点/清理、性能与 HUD 真机遮挡。主工程接入后应单独记录。
- 预览背景（日光/雪地/暗背景及示意 HUD）是程序生成的测试背景，不是游戏画面；用于对比可辨性和遮挡，不代表最终环境。
- 旧参考图是窄裁切模拟；本候选按 21 m 卡半径的世界尺度重画，所以与旧图像素大小不能直接对照，只能用曲线、环位置比例与颜色语言对照。
- 候选保留“增强可辨性”的 ink 分离边；如需更接近旧资产，可将 `InkTint` 的 B 通道权重或 `InkTint` 亮度调低，但雪地/日光可辨性会下降。
