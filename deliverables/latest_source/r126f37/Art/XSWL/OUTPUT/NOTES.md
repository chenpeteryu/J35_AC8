# F36-H1 · 01_XSWL · 光束与螺旋材质候选

**状态：离线 Blender 5.2 / Cycles 候选。没有 UE 预览、没有 UE 资产构建/Cook、没有实机验证。**  
本包只做材质与视觉预览；不改武器逻辑、不改 Lua、不打包、不安装、不改输入资产。

## 1. 交付内容

| 路径 | 说明 |
|---|---|
| `source/XSWL_ElectricBeam_F36-H1.blend` | 可编辑 Blender 节点。保留原网格、UV、原点、+X、160 m 单段、8 圈螺旋、分叉和四槽顺序；只替换 Core / Halo / Spring / Arc 四个材质并设置预览场景。 |
| `source/reference_input/XSWL_ElectricBeam.blend` | 输入 `.blend` 的原样副本（SHA-256 与 `input/` 一致），用于复现。 |
| `source/reference_input/SM_XSWL_ElectricBeam.fbx` | 输入 FBX 原样副本，用于几何核对。 |
| `source/make_materials.py` | 从 `reference_input` 重建候选 `.blend`、`material_targets.json`、`ue_material_parameters.csv`、`preview_settings.json`。 |
| `source/render_preview.py` | 从候选 `.blend` 渲染全部静帧、两段拼接、3 秒衰减帧。 |
| `source/build_sheets.py` | 用 Pillow 生成对照图、衰减接触表、动画校验 JSON，并调用 ffmpeg 编码 MP4。 |
| `source/reproduce.ps1` | 一键按顺序重跑上述脚本（需要 Blender 5.2、Python+Pillow、ffmpeg）。 |
| `source/material_targets.json` | 四槽目标值、图节点公式、覆盖取消清单、几何签名和预览设置。 |
| `source/ue_material_parameters.csv` | UE 材质参数对照表（线性 RGB）。 |
| `source/preview_settings.json` | 预览曝光、Bloom 参数、分辨率、动画帧数等。 |
| `source/preview_manifest.json` | 本次渲染的设置、拼接检查和输出文件清单。 |
| `source/animation_validation.json` | 72 帧亮度衰减、末帧空白测试与 MP4 信息。 |
| `preview/` | 候选静帧、Halo 关闭、两段拼接、3 秒动画和对照表。 |

## 2. 几何与单位（保留不动）

- 输入校验：`python -B check.py` 输出 `Originals verified`；基线三视图由原 `preview.ps1` 用 Blender 5.2 Cycles 重绘到 `work/`。
- 单位：Blender **1 BU = 1 m**；UE **1 BU = 100 cm**。单段长度 **160 BU = 16000 cm**。
- 对象 `SM_XSWL_ElectricBeam`：位置 `(0,0,0)`，旋转 `(0,0,0)`，缩放 `(1,1,1)`；长轴 **+X**；X 范围 `0..160`。
- 网格：**8482 顶点 / 8172 多边形**；面数按槽 `Core 32 / Halo 48 / Spring 4480 / Arc 3612`；UV 层 `BeamUV`；材质槽顺序 `Core, Halo, Spring, Arc`。
- 从 Spring 环几何反算：**561 环、8 圈螺旋**；Arc 的主臂和分叉几何未改。
- 网格签名（顶点、拓扑、材质索引、UV）：`da9da5b74a138041f3180cf63f172c3ddf4e4492a388ea916b434a8743e11663`。建材质前后相同；输入 `.blend` 与 `SM_XSWL_ElectricBeam.fbx` 导入结果均为 8482/8172、X `0..160`、四槽同名。
- **没有重新建模、没有重跑 `geometry.py`、没有重导出 FBX。**

## 3. 四槽目标值（线性 RGB）

所有四槽都使用 **Unlit / Additive 发光**（纯 Emission，无 Principled BSDF，无金属/镜面反射，压低塑料高光）。用 Additive 而不是不透明，是为了：
1. 日光背景下不会出现深色不透明边缘；
2. Fade 到 0 时能真正过渡到透明，而不是留下黑色剪影；
3. Halo 外缘保持加法透明。

全局控制组 `XSWL_Controls`：

| 控制 | 目标 | 作用 |
|---|---:|---|
| `Brightness` | 1.00 | 四槽发光强度总乘数 |
| `Fade` | 1.00 | 1=完全显示，0=完全透明；3 秒衰减动画驱动此值 |
| `HaloOpacity` | 1.00 | 只作用于 Halo；0 等价 Halo 关闭 / `M_Hidden` |

四槽目标：

| 槽 | 槽名 | UE 融合/着色 | Blender 目标节点 | 目标参数（核心） |
|---:|---|---|---|---|
| 0 | Core | Additive / Unlit | `CoreProfile` + `EmissiveGain` | EmissiveGain **3.40**；Facing 0→近白青 `(0.560, 0.860, 1.000)`，0.22→`(0.380, 0.770, 1.000)`，0.55→`(0.100, 0.500, 1.000)`，0.82→`(0.025, 0.220, 1.000)`，1→蓝 `(0.012, 0.090, 0.800)` |
| 1 | Halo | Additive / Unlit | `Band=Facing*(1-Facing)` + `OpacityGain` + `Tint` | EmissiveGain **2.20**；OpacityGain **3.20**；Tint **`(0.040, 0.280, 1.000)`** |
| 2 | Spring | Additive / Unlit | UV 八圈脉冲 + `Tint`/`WhiteTint` + Facing 圆管明暗 | EmissiveGain **2.35**；Tint **`(0.950, 0.012, 0.022)`**；WhiteTint **`(1.000, 0.480, 0.320)`**；WhitePulsePower **8.0**；offset **0.15** cycle；Turns **8.0**；TubeShade **1 − 0.35·Facing** |
| 3 | Arc | Additive / Unlit | `ArcProfile` + `EmissiveGain` + 端部 UV 柔化 | EmissiveGain **2.00**；Facing 0→`(0.720, 0.900, 1.000)`，0.28→`(0.420, 0.760, 1.000)`，0.62→`(0.120, 0.440, 1.000)`，0.88→`(0.025, 0.200, 0.950)`，1→`(0.010, 0.060, 0.600)`；EndFadeUV **0.03** |

UE 等价公式（完整数值见 `ue_material_parameters.csv`）：

- Core：`Emissive = CoreProfile(saturate(Fresnel)) * EmissiveGain * Brightness * Fade`
- Halo：`Band = Fresnel*(1-Fresnel)`；`Emissive = Tint * EmissiveGain * Band * OpacityGain * Brightness * Fade * HaloOpacity`
- Spring：`P = (0.5 + 0.5*cos((U*8 - 0.15)*2π))^8`；`Color = lerp(Tint, WhiteTint, P)`；`Emissive = Color * EmissiveGain * Brightness * Fade * (1 - 0.35*Fresnel)`
- Arc：`Emissive = ArcProfile(saturate(Fresnel)) * EmissiveGain * Brightness * Fade * smoothstep(0,0.03,U) * smoothstep(0,0.03,1-U)`

Blender 中 `Layer Weight Facing` 与 UE `Fresnel`（BaseReflectFraction 0、Exponent 1）都按“正对观察=0、掠射=1”使用；实际 UE 节点端口和编译后的数值需由主工程重建后读回确认。

### 3.1 亮度、泛光宽度、衰减

- 亮度：改全局 `Brightness`；或在 UE 用同名 Scalar / MPC。
- 泛光宽度：Blender 合成器节点 `Bloom` 的 `Size`（目标 **0.80**，Fog Glow）；强度 **0.90**、阈值 **0.85**。UE 对应后处理 Bloom 需按项目曝光重新定标；本包没有 UE 实测值。曝光目标为 **-0.5 EV**，两者共用同一曝光。
- 衰减：由 `Fade` 控制；静帧/动画的 3 秒曲线为 `Fade = 1 - smoothstep(0, 1, frame/(frames-1))`。改帧数或 fps 可改 `preview_settings.json` 的 `frames` / `fps`；曲线在 `render_preview.py` 中一行。
- 过曝防护：Core/Arc 用 Facing 渐变而不是整根纯白；Spring 的白色高光只占每个周期的小段，且白色偏暖；Bloom Size 0.80 保持红、蓝、白层次。预览中过曝时没有变成整条白棒。

### 3.2 与历史 `M_XSWL_Beam_*` 父材质的兼容性

- Core / Arc：历史父材质只有 `Tint` + `EmissiveGain`。仅改材质实例标量**不能**得到 Facing 驱动的“近白中心 → 蓝边”渐变和端部柔化；需要按上表增加渐变/Additive/Fade 节点。
- Halo：历史父材质已有 `Fresnel*(1-Fresnel)` 与 `OpacityGain`；可按上表设 `Tint/EmissiveGain/OpacityGain`，但目标 Additive 应把光晕乘到发光上（不要只依赖 Opacity 引脚）。
- Spring：历史父材质已有 `U*8 → cos → 0.5cos+0.5 → Power → Lerp(Tint,WhiteTint)`；目标把 Power 改为 8、相位偏移 0.15 cycle，并补 Fade/Brightness、Facing 明暗与 Additive。
- 具体节点公式见 `source/material_targets.json` 的 `ue_graph` 和 `source/ue_material_parameters.csv`；主工程如保留旧父材质，请先确认这些图改动和 BlendMode 才进入 Cook。

## 4. F36 运行时覆盖：主工程需要取消的项目

本包不修改 Lua。若要使用本候选，需要停用以下 F36 运行时材质覆盖（全部槽）：

| 槽 | 当前 F36 覆盖 | 处理 |
|---:|---|---|
| 0 | `MI_XSWL_CoreBlueStock` | **取消**，让候选 Core 显示 |
| 1 | `M_Hidden` | **取消** 才能显示 Halo；若主工程只想保留 Halo 关闭效果，可保留 `M_Hidden` 或把 `HaloOpacity` 设为 0 |
| 2 | 奇段 `MI_XSWL_CoreRed_Stock`，偶段 `MI_TLS_01_Beam4` | **两段都取消**，删除奇偶段材质切换，所有段用同一 Spring 材质 |
| 3 | `MI_TLS_01_Beam4` | **取消**，让候选 Arc 显示 |

**注意奇偶段覆盖**：本候选 Spring 的 8 圈 UV 脉冲在 `U=0` 与 `U=1` 相等，段间连续；继续保留奇偶段不同材质会人为制造接缝，并掩盖本候选。  
主工程若仍要保留旧材质回路，可以做开关并同时取消这四项；本包没有提供 Lua 或打包改动。

## 5. Halo 关闭效果

- 方法：`XSWL_Controls.HaloOpacity = 0`（Blender），或在 UE 把 Halo 发光乘以 0；等价于槽 1 保留 `M_Hidden`。
- 效果：去掉青白外层加法光晕，核心变为更细、更清晰的近白-蓝青线；Spring 和 Arc 不变。日光背景下少了外层亮边，但蓝白线仍可读。
- 对应文件：`preview/halo_off_dark_side.png`、`halo_off_dark_oblique.png`、`halo_off_day_side.png`、`halo_off_day_oblique.png`；与开启状态的上下/左右对照见 `preview/halo_on_off_sheet.png`，核心放大对照见 `preview/halo_on_off_closeup.png`。

## 6. 预览文件与设置

静帧均为 Blender 5.2 Cycles，1720×360，64 samples，AgX + **AgX Medium High Contrast**，曝光 **-0.5 EV**，Fog Glow Size 0.80 / Strength 0.90 / Threshold 0.85。暗背景为线性 RGB `(0.004, 0.008, 0.015)`；日光背景为相机朝向的程序化发光天空（不是游戏天空/HDRI）。深色与日光图使用同一曝光和同一材质，仅背景不同。

| 文件 | 内容 |
|---|---|
| `preview/dark_side.png` | 目标四槽，深色，侧视 |
| `preview/dark_oblique.png` | 目标四槽，深色，斜视 |
| `preview/day_side.png` | 目标四槽，日光背景，侧视 |
| `preview/day_oblique.png` | 目标四槽，日光背景，斜视 |
| `preview/halo_off_dark_side.png` / `halo_off_dark_oblique.png` | Halo 关闭，深色侧/斜视 |
| `preview/halo_off_day_side.png` / `halo_off_day_oblique.png` | Halo 关闭，日光侧/斜视 |
| `preview/views_dark_day_sheet.png` | 深色/日光、侧/斜四图总览 |
| `preview/halo_on_off_sheet.png` | Halo 开/关对照（深色/日光、侧/斜） |
| `preview/halo_on_off_closeup.png` | 核心 1.8× 放大，Halo 开/关差异 |
| `preview/join_dark_side.png` / `join_dark_oblique.png` | 两段首尾拼接，深色侧/斜视 |
| `preview/join_closeup_dark.png` | 接缝 x=160 m 的侧视放大（1720×520） |
| `preview/join_overview.png` | 两段拼接侧/斜总览 |
| `preview/decay_first.png` / `decay_last.png` | 3 秒动画首帧 / 完全消失末帧（1280×268） |
| `preview/decay_contact_sheet.png` | 0、0.5、1.0、1.5、2.0、2.5、2.75、末帧接触表 |
| `preview/decay_3s.mp4` | 72 帧、24 fps、3.000 s、H.264 |

### 6.1 两段拼接

- 使用同一网格数据的第二个对象，沿 +X 平移 **160 BU（160 m）**；首段 X `0..160`，次段 X `160..320`，接缝间隙 **0**。
- Core、Halo、Spring 的 UV/材质按段连续；Spring 的 8 圈脉冲在 `U=0` 与 `U=1` 同值（已在 `preview_manifest.json` 记录）。
- **Arc 限制**：原始 Arc 主臂/分叉的起点和终点本来就不周期对齐，且任务禁止重新建模。本候选在 Arc 材质两端各加 **3% UV 软渐隐**，避免硬切；如果主工程要求 Arc 也完全无缝，需要在主工程里重叠一小段或重新生成几何，这超出本包范围。Core/Halo/Spring 的段间连续性不受此限制。

### 6.2 3 秒衰减

- 72 帧 / 24 fps = **3.000 s**；同一侧视相机、深色背景；`Fade` 从 1 按 smoothstep 衰减到 0。
- 首帧 `decay_first.png` 与末帧 `decay_last.png` 已保留；末帧所有槽透明，只剩背景。`animation_validation.json` 记录逐帧平均亮度和末帧标准差；`build_sheets.py` 会断言亮度的单调下降和末帧空白。
- 实际销毁仍由主工程负责；这里只展示亮度/透明度衰减，不改变 `xswl_launch_visuals.lua` 的生命周期。

## 7. 重现

在包含 `check.py` 的包根目录执行（本包为 `01_XSWL`）：

```powershell
cd <解压目录>\01_XSWL
python -B check.py
powershell -NoProfile -ExecutionPolicy Bypass -File .\preview.ps1      # 原始基线三视图 -> work/
# 候选预览（不覆盖 input/reference）
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P OUTPUT/source/make_materials.py
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P OUTPUT/source/render_preview.py
python -B OUTPUT/source/build_sheets.py
python -B check.py --return
```

或直接：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\OUTPUT\source\reproduce.ps1
```

缓存/临时目录：`work/cache`。渲染帧工作目录：`work/preview_cache/decay_frames`（不进入 OUTPUT）。
**依赖**：Blender 5.2.1 LTS、Python 3.10+、Pillow 10+、ffmpeg（MP4）；基线 `preview.ps1` 还需要原输入文件。本机直接执行 `.\preview.ps1` 被执行策略拦截，以上用 `-ExecutionPolicy Bypass` 完成。

## 8. 验证与限制

已做：

- `check.py` 校验原始文件（`Originals verified`）；输入未改。
- 网格/UV/签名在生成候选前后一致；FBX 导入与 `.blend` 的顶点、面数、X 范围、四槽名一致；Spring 反算 8 圈。
- 深色/日光、Halo 开/关、两段拼接、3 秒衰减首末帧均已实际渲染，并检查画面。
- 3 秒动画的 `decay_last.png` 已通过末帧空白断言；`decay_first.png` 是动画第 0 帧，使用同一目标材质与相机（动画分辨率）。
- 未修改 Lua；OUTPUT 中无 `.lua`、`.dll`、`.exe`、`.pak`、`.utoc`、`.ucas` 等运行文件。

未做 / 限制：

- **没有 UE 资产构建、没有 Cook、没有 UE 预览截图、没有实机画面。** 本机检测到 `E:\Epic Games\UE_5.4`，但本交付选择离线方案；没有把历史 `input/Content` 未烘焙资产或旧 UE 参考图当作候选图。
- 日光背景是 Cycles 程序化发光天空，不是 UE 天空/HDRI；Bloom 是 Blender Fog Glow，不是 UE 后处理 Bloom。UE 里的亮度、尺寸、颜色会因曝光、Bloom 参数、Tonemapper 和材质 BlendMode 不同而需要重调。
- 目标四槽为 Additive / Unlit。若主工程必须沿用不透明 Core/Spring/Arc，需另行评估日光下的深色边缘和 Fade 实现，本包预览不适用。
- 两段拼接的 Arc 几何非周期（见 6.1）；本包只用材质 UV 端部柔化，不能替代几何级无缝设计。
- 所有颜色为线性 RGB；UE 材质实例/ParameterCollection 的具体接入、覆盖取消和运行时 Fade 驱动仍由主工程完成，并以实机验证为准。
