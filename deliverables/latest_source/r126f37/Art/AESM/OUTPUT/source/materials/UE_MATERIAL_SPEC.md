# M_AESM_Ripple / M_AESM_Field · UE 5.4 材质规格

本文件描述可编辑材质的节点、参数和导入设置。所有候选预览均是离线软件渲染（见 `../render_previews.py`），不是 UE 运行截图，也不是实机画面。本次交付没有改武器逻辑、没有打包、没有安装模组。同一套公式也已在隔离的 UE 5.4.4 工程中生成候选 `.uasset` 并通过材质图编译；文件在 `../../ue/Content/F36H1_Candidate/`，路径 `/Game/F36H1_Candidate/`，验证边界见 `../../ue/UE_COMPILE_VERIFICATION.md`。

## 1. T_AESM_Ripple_Radial（候选纹理）

- 文件：`../assets/T_AESM_Ripple_Radial.png`，1024 × 8，RGB8。
- 数据通道：R = 亮环核心 mask，G = 柔和辉光 mask，B = 深蓝分离边 ink mask；不是颜色。
- 导入：sRGB **OFF**；Compression = Masks / TC_RGBA8；Address X/Y = Clamp；Filter = Bilinear；Mip = NoMipmaps。
- 采样：`Texture2DSample(Tex, TexSampler, float2(r, 0.5))`，所有行相同，V 固定 0.5。
- r 是归一化径向坐标（0 中心，1 盘缘），不是旧版的 0–0.049805 中心裁切。

## 2. M_AESM_Ripple

- Material Domain = Surface
- Blend Mode = Translucent
- Shading Model = Unlit
- Two Sided = **true**
- Cast Shadow：在组件或材质编辑器关闭（UE Python 未暴露 `cast_shadow`，脚本未设置；见 `../../ue/UE_COMPILE_VERIFICATION.md`）
- 输出：Emissive Color ← `RippleRadial`；Opacity ← `RippleOpacity`。
- 材质表达式：TexCoord[0]、TextureObjectParameter（RippleTex）、VectorParameter ×3、ScalarParameter ×6、Custom ×2。
- 代码：`M_AESM_Ripple.hlsl.txt` 中 `RippleRadial` / `RippleOpacity` 两个 Custom 节点，逐字填入；输入针脚名与文件注释一致。

参数默认值：

| 参数 | 类型 | 默认（线性值 / 说明） | 备注 |
|---|---|---|---|
| Tint | Vector3 | (0.07227185, 0.80695226, 1.0) / #4CE8FF | 外环青蓝 |
| TintInner | Vector3 | (0.15896084, 0.59720179, 1.0) / #6FCBFF | 内环稍蓝 |
| InkTint | Vector3 | (0.00151763, 0.00856813, 0.02217388) / #051729 | 日光/雪地分离边 |
| Opacity | Scalar | 1.0 | 可整体压暗 |
| RippleMagnitude | Scalar | 1.0 | BP 传入 r73 强度曲线 0..1 |
| RippleSize | Scalar | 1.0 | BP 传入 r73 size 曲线 0.333..1.0（无量纲） |
| Pulse | Scalar | 1.0 | 参与 opacity 的可见性乘数 |
| UvRadialSpan | Scalar | 1.0 | 仅旧网格设为 0.049805 |
| RippleTex | Texture2D | T_AESM_Ripple_Radial | 线性 mask |

候选公式（与离线渲染同式）：

```
r = saturate(UV.y / max(RippleSize * UvRadialSpan, 0.0001))
core/g/ink = texture RGB at (r, 0.5)
hot = lerp(Tint, TintInner, 1 - smoothstep(0.40, 0.56, r))
col = lerp(InkTint, hot, saturate(core*1.15 + glow*0.35)) * (0.90 + 0.55*core)
m = saturate(RippleMagnitude) * saturate(Pulse) * saturate(Opacity)
alpha = 1 - (1 - 0.64*core*m)(1 - 0.10*glow*m)(1 - 0.30*ink*m)
```

峰值合成不透明度约 0.773（发生在 r≈0.72 的外环平台，m=1 时）；圆心与两环之间 alpha = 0。所有参数可编辑；`RippleSize`、`RippleMagnitude` 由 BP/时间轴驱动。

## 3. M_AESM_Field_Shell

- Surface / Translucent / Unlit / Two Sided = true；Cast Shadow 请在组件/材质编辑器关闭。
- Emissive Color = `ShellTint`（Vector3，线性默认 (0.04817182, 0.27467731, 0.47932018) / #3E8FB8）。
- Opacity 节点输入：Time（Time 节点，秒）、ShellOpacity、PulseAmplitude、PulsePeriod、PulsePhase、FieldOpacityScale。
- Opacity 代码见 `M_AESM_Field.hlsl.txt`。

| 参数 | 默认 | 说明 |
|---|---|---|
| ShellOpacity | 0.18 | 初始（t=0）壳层不透明度 |
| PulseAmplitude | 0.12 | 相对幅度，范围 0.1584–0.2016 |
| PulsePeriod | 2.4 | 周期，秒 |
| PulsePhase | 0.0 | 弧度 |
| FieldOpacityScale | 1.0 | 关闭/淡出用；0 即完全不可见 |

`opacity(t) = saturate(0.18 * (1 + 0.12 * sin(2π·t / 2.4)) * FieldOpacityScale)`。t=0 时精确为 0.18；只脉动透明度，半径固定 600 m。

说明：材质 TwoSided，从球外看会叠前后两个表面；候选离线预览按单个表面 0.18 显示（玩家在领域内时只看到一层内表面）。若主工程要求“外部合计 0.18”，请只保留一个可见面，或在实例上改用 0.09/层并记录改动。

## 4. M_AESM_Field_Ring

- Surface / Translucent / Unlit / Two Sided = true；Cast Shadow 请在组件/材质编辑器关闭。
- 网格 `SM_AESM_Field_Ring` 本地平面 XY、法线 +Z；UV.y：0 内缘 → 1 外缘（环宽 8 m）。
- Emissive Color → `RingTint`（实例参数），Opacity → 自定义节点（`edge` 边缘柔化 + 2.4 s 脉冲 + FieldOpacityScale），代码见 `M_AESM_Field.hlsl.txt`。
- 两个 Material Instance：
  - Ring A：RingTint = (0.21223076, 0.81484657, 1.0) / #7FE9FF；RingOpacity = 0.34。
  - Ring B：RingTint = (0.38132601, 0.57758044, 1.0) / #A6C8FF；RingOpacity = 0.26。
- 两个实例共用 PulseAmplitude=0.12、PulsePeriod=2.4、PulsePhase=0、FieldOpacityScale=1。
- 环的旋转由 BP 的组件变换完成，材质本身不旋转 UV；这样 12°/s 是真实世界旋转而不是贴图滚动。

## 5. 导入与检查清单

1. 导入材质纹理为线性 mask（sRGB OFF）。
2. 导入候选 OBJ 时确认单位：1 OBJ 单位 = 1 cm。卡半径 2100 cm；球半径 60000 cm；环外半径 60000 cm、宽 800 cm。
3. 候选卡原点在圆心，平面 XZ，正面 +Y；旧网格的 +19.88 cm Y 偏移和 0..0.049805 UV 裁切**不**在新资源中复用。
4. 材质 TwoSided 打开，确认从背面也能看到双环；卡不投影、不参与碰撞。
5. 在 UE 中编译材质后，检查 `RippleSize=1, RippleMagnitude=1` 时峰值亮度与 `../preview/ripple_face_frames.png` 接近；若使用旧网格，将 `UvRadialSpan` 设为 0.049805 并检查尺寸换算。
6. 任何 UE 编译或实机结果请单独记录；不要把离线预览写成 UE/实机验证。
