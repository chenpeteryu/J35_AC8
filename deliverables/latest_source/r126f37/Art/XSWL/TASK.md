# XSWL · 光束与螺旋
只做材质和视觉预览。以 input/XSWL_ElectricBeam.blend 为起点，FBX 用于几何核对。UE 5.4 的历史未烘焙资产在 input/Content 下。geometry.py 是原始生成记录，在副本中使用，重跑会覆盖对应导出。reference/F33-residue.png 是旧残留故障，不能作为目标外观。

保留原点、+X 长轴、16000 cm 单段长度、八圈螺旋、分叉电弧和四槽顺序。不要重新建模。蓝青核心中心近白，红色螺旋应看得清绕行方向，边缘柔和，压低金属高光和塑料反射。亮度、泛光宽度、衰减可调，过曝时不能糊成整条白棒。保持段间连续，检查两段首尾拼接。

|槽|原样件|F36 运行时覆盖|
|---|---|---|
|0|Core|MI_XSWL_CoreBlueStock|
|1|Halo|M_Hidden|
|2|Spring|奇段 MI_XSWL_CoreRed_Stock，偶段 MI_TLS_01_Beam4|
|3|Arc|MI_TLS_01_Beam4|

原始样件本来就有发光，游戏会覆盖默认材质。请分别给出四槽目标值和 Halo 关闭时的效果，提示主工程哪些覆盖需要取消。不要改 Lua。推荐提交 Blender 可编辑节点、UE 材质参数对照、同曝光深色和日光背景的侧视及斜视、两段拼接、3 秒衰减动画。保留首帧和完全消失帧。实际销毁由主工程处理。

在本包目录执行 .\preview.ps1，使用 Blender 5.2 和 Cycles 重绘原始三视图至 work。候选预览请复制脚本到包根的新文件，改为读取 OUTPUT/source 中的候选，不要把基线图当成候选。
