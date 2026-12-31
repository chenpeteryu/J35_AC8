# XSWL F38 · Blender → UE 5.4 材质转换记录

## 1. 目标与结果

将 `Art/XSWL/OUTPUT` 的发光材质候选转换为 UE 5.4.4 材质，并原位重建以下四个已有材质资产：

- `/Game/Mods/AC8XSWL/FX/ElectricBeam/M_XSWL_Beam_Core`
- `/Game/Mods/AC8XSWL/FX/ElectricBeam/M_XSWL_Beam_Halo`
- `/Game/Mods/AC8XSWL/FX/ElectricBeam/M_XSWL_Beam_Spring`
- `/Game/Mods/AC8XSWL/FX/ElectricBeam/M_XSWL_Beam_Arc`

四者统一为 **Additive / Unlit / Two-Sided**，所有颜色与参数写入 EmissiveColor；不使用 BaseColor、Metallic、Roughness、Specular 或 Opacity 引脚。这样保持 Blender 里的加法发光和双面效果，避免不透明模型在日光下出现深色边缘，并让 `Fade=0` 时真正消失。

## 2. 四槽接线

`/Game/Mods/AC8XSWL/FX/ElectricBeam/SM_XSWL_ElectricBeam` 的 StaticMaterials 读取结果：

| 槽 | ImportedMaterialSlotName | MaterialInterface |
|---:|---|---|
| 0 | Core | `M_XSWL_Beam_Core` |
| 1 | Halo | `M_XSWL_Beam_Halo` |
| 2 | Spring | `M_XSWL_Beam_Spring` |
| 3 | Arc | `M_XSWL_Beam_Arc` |

四边形原网格的 bounds 仍为 origin `(8000.0, -43.4577, -71.9001)`、extent `(8000.0, 589.6322, 608.6852)` cm，即 +X 长 16000 cm。没有重新导入或修改网格。

## 3. 节点转换

四者均使用单个 `MaterialExpressionCustom` 输出 `float3` 到 EmissiveColor；Fresnel 表达式为 `exponent=1.0, base_reflect_fraction=0.0`，对应 Blender 的 View Facing（正面 0、掠射 1）。UV 输入默认使用 UV0 = `BeamUV`。

### Core

参数：`CoreStop0..4`（VectorParameter，线性 RGB）、`EmissiveGain=3.40`、`Brightness=1.0`、`Fade=1.0`。

```hlsl
float f = saturate(Facing);
float3 c = lerp(CoreStop0.rgb, CoreStop1.rgb, saturate(f / 0.22));
c = lerp(c, CoreStop2.rgb, saturate((f - 0.22) / 0.33));
c = lerp(c, CoreStop3.rgb, saturate((f - 0.55) / 0.27));
c = lerp(c, CoreStop4.rgb, saturate((f - 0.82) / 0.18));
return c * (EmissiveGain * Brightness * Fade);
```

色标：`(0.560,0.860,1.000)` / `(0.380,0.770,1.000)` / `(0.100,0.500,1.000)` / `(0.025,0.220,1.000)` / `(0.012,0.090,0.800)`。

### Halo

参数：`Tint=(0.04,0.28,1.00)`、`EmissiveGain=2.20`、`OpacityGain=3.20`、`Brightness=1.0`、`Fade=1.0`、`HaloOpacity=1.0`。

```hlsl
float f = saturate(Facing);
float band = f * (1.0 - f);
return Tint.rgb * (EmissiveGain * OpacityGain * Brightness * Fade * HaloOpacity * band);
```

### Spring

参数：`Tint=(0.950,0.012,0.022)`、`WhiteTint=(1.0,0.48,0.32)`、`EmissiveGain=2.35`、`Brightness=1.0`、`Fade=1.0`、`WhitePulsePower=8.0`、`WhitePulseOffsetCycles=0.15`、`Turns=8.0`、`TubeShadeAmount=0.35`。

```hlsl
float f = saturate(Facing);
float phase = (UV.x * Turns - WhitePulseOffsetCycles) * 6.283185307179586;
float pulse = pow(saturate(0.5 + 0.5 * cos(phase)), WhitePulsePower);
float3 c = lerp(Tint.rgb, WhiteTint.rgb, pulse);
float shade = 1.0 - TubeShadeAmount * f;
return c * (EmissiveGain * Brightness * Fade * shade);
```

### Arc

参数：`ArcStop0..4`（VectorParameter，线性 RGB）、`EmissiveGain=2.0`、`Brightness=1.0`、`Fade=1.0`、`EndFadeUV=0.03`。

```hlsl
float f = saturate(Facing);
float3 c = lerp(ArcStop0.rgb, ArcStop1.rgb, saturate(f / 0.28));
c = lerp(c, ArcStop2.rgb, saturate((f - 0.28) / 0.34));
c = lerp(c, ArcStop3.rgb, saturate((f - 0.62) / 0.26));
c = lerp(c, ArcStop4.rgb, saturate((f - 0.88) / 0.12));
float e = max(EndFadeUV, 0.0001);
float edge = smoothstep(0.0, e, UV.x) * smoothstep(0.0, e, 1.0 - UV.x);
return c * (EmissiveGain * Brightness * Fade * edge);
```

色标：`(0.720,0.900,1.000)` / `(0.420,0.760,1.000)` / `(0.120,0.440,1.000)` / `(0.025,0.200,0.950)` / `(0.010,0.060,0.600)`。

## 4. 验证记录

- `ue_build_summary.json`：`ok=true`、`errors=[]`；四个材质已重建并保存；四槽接线和 bounds 与源一致。
- `ue_verify_summary.json`：重新打开工程后四个材质均为 `BLEND_ADDITIVE / MSM_UNLIT / two_sided=true`；每个材质均有 `Fade`、`Brightness`、`EmissiveGain` 参数，Emissive 输入节点均为对应 `MaterialExpressionCustom`（`XSWLCore` / `XSWLHalo` / `XSWLSpring` / `XSWLArc`），输入和默认值与上表一致。
- `ue_validation/cook_summary.json`：见单独生成文件（UE Cook 结果、输出文件大小与哈希）。
- `ue_validation/lua_tests.txt`：离线 Lua 行为测试通过。
- `ue_validation/container_info.txt`：新 IoStore 容器 `XSWLBeam_P` 的 `retoc verify` 与文件列表。

## 5. 与旧材质/旧覆盖的关系

- 旧 `M_XSWL_Beam_Core/Spring/Arc` 是 Opaque；本次目标全部为 Additive。若主工程不能使用 Additive，需要重新评估观感和 Fade。
- 旧脚本每段调用 `SetMaterial` 覆盖四个槽为 `MI_XSWL_CoreBlueStock`、`M_Hidden`、`MI_XSWL_CoreRed_Stock` / `MI_TLS_01_Beam4`、`MI_TLS_01_Beam4`；F38 的 `xswl_launch_visuals.lua` 已完全删除这些覆盖和资源加载。
- F38 不再在运行时用原版材质覆写角色；直接使用网格四槽中的新材质，并创建四个共享 DMI 仅驱动 `Fade`。
- 旧 `MaterialControls` 资产仍留在原容器中，但此脚本不再引用；是否清理由主工程决定。

## 6. 未验证/风险

- 尚未在游戏中观察实际画面、HDR Bloom、性能、Fade 观感和组件销毁日志；只有 UE 5.4 编辑器编译/Cook 与离线测试结果。
- 新材质通过独立容器 `IoStoreLoaderMod/XSWLBeam/XSWLBeam_P.utoc/.ucas` 覆盖旧 `AC8XSWL` 包；依赖 IoStoreLoaderMod 按 A→Z 在后加载未列出的 mod（XSWLBeam 排在 AC8J35 之后）。如果用户 `loadorder.txt` 把 `XSWLBeam` 钉在 AC8J35 之前，需要调整顺序或合并进 AC8J35 容器。
- 本包没有创建 UE 渲染截图；Blender 预览图来自 Art/XSWL，不能替代游戏内验收。
