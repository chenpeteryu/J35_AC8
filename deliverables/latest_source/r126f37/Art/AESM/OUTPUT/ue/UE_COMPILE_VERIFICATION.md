# UE 5.4.4 候选材质资产与编译验证

## 内容

`Content/F36H1_Candidate/`：

| 资产 | 类型 | 说明 |
|---|---|---|
| `M_AESM_Ripple.uasset` | Material | 在隔离工程中按候选规格新建（不引用旧材质）；保留旧参数名并新增 `TintInner`、`InkTint`、`UvRadialSpan`；引用新纹理 `T_AESM_Ripple_Radial` |
| `Textures/T_AESM_Ripple_Radial.uasset` | Texture2D | 1024×8 线性 mask（sRGB OFF、TC_MASKS、Clamp、Bilinear、NoMipmaps） |
| `M_AESM_Field_Shell.uasset` | Material | 600 m 球壳，`ShellOpacity=0.18`，2.4 s 脉冲 |
| `M_AESM_Field_Ring.uasset` | Material | 环边缘柔化 + 2.4 s 脉冲；`RingTint`/`RingOpacity` 为实例参数 |
| `MI_AESM_Field_RingA.uasset` | MaterialInstanceConstant | Ring A：`#7FE9FF`，RingOpacity 0.34 |
| `MI_AESM_Field_RingB.uasset` | MaterialInstanceConstant | Ring B：`#A6C8FF`，RingOpacity 0.26 |

这些候选位于 `/Game/F36H1_Candidate/`（不是旧 BP 引用的 `/Game/Mods/AESM/FX/`）。主工程接入时需要自行迁移/重指材质路径；本包没有创建或修改 Blueprint 资产。

## 验证记录

- 引擎：Unreal Engine **5.4.4-35576357+++UE5+Release-5.4**，隔离工程 `work/UE_AESM/AESMTest.uproject`。
- 运行方式：`UnrealEditor-Cmd.exe <project> -run=pythonscript -script=<verify_ue_assets.py> -unattended -nop4 -nosplash -AllowCommandletRendering`（DDC 指向工作区内可写路径）。
- 结果（`logs/verify_ue_assets3.log`、`logs/ue_verify_summary.json`）：
  - 三个材质均执行 `recompile_material`；日志出现 `Missing cached shadermap ... compiling`。
  - 日志汇总：**Success - 0 error(s), 2 warning(s)**；`Shaders left to compile 0`。两条 warning 为运行环境相关（DDC/SSL），不是材质编译错误。
  - `ue_verify_summary.json` 的 `ok = true`，`errors = []`。
  - 参数清单核对：`M_AESM_Ripple` 标量参数 `Opacity, Pulse, RippleSize, RippleMagnitude, UvRadialSpan`；矢量参数 `Tint, TintInner, InkTint`；纹理参数 `RippleTex`。`M_AESM_Field_Shell` 有 `ShellOpacity=0.18`；`M_AESM_Field_Ring` 有 `RingOpacity`；两个 MI 的父材质为 `M_AESM_Field_Ring`，覆盖值分别为 0.34 / 0.26。
  - 候选材质的表达式检查：`RippleRadial` 输入包含 `TintInner`、`InkTint`、`UvRadialSpan`；`RippleOpacity` 包含 `Pulse`、`UvRadialSpan`；`RippleTex` 指向新纹理 `T_AESM_Ripple_Radial`，采样器类型 `SAMPLERTYPE_MASKS`；表达式默认值为新 `Tint` (0.072272, 0.806952, 1.0)、`Opacity=1.0`、`RippleSize=1.0`、`RippleMagnitude=1.0`。
  - 材质属性：`BLEND_TRANSLUCENT`、`MSM_UNLIT`、`two_sided=True`。
- 完整日志见 `logs/make_ue_assets2.log`（制作/保存）与 `logs/verify_ue_assets3.log`（重新编译/校验）。

## 未验证

- **没有 UE 渲染截图**，也没有 UE 相机/场景构图；本包所有 `preview/` 图像是 Python 软件渲染。
- 没有导入/验证 OBJ 静态网格在 UE 中的最终朝向、UV 或缩放（网格文件在 `../source/assets/`）。
- 没有创建 `BP_AESM_Ripple` / `BP_AESM_Field` 蓝图、接入 `AESM_P` 索引、或做游戏安装/实机测试。
- UE 的 tonemapper、bloom、透明排序和 HUD 叠加可能改变观感；需主工程或实机复核。
- 材质脚本无法设置 `cast_shadow` 属性（UE Python 未暴露）；请在组件或材质编辑器确认不投影。这不影响本次编译结果。

复现脚本在 `../source/ue/`（`make_ue_assets.py`、`recompile_verify.py`、`verify_ue_assets.py`）。在一个空白 UE 5.4 隔离工程中直接运行 `make_ue_assets.py` 即可从零创建这些候选资产（脚本从 `OUTPUT/source/assets/` 读取纹理 PNG）；验证脚本把摘要写到自身目录。无需旧 `M_AESM_Ripple` 参考资产。
