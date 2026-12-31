# r126 合包

运行 package.ps1。它以 cache/r125cf_plus25 的 stage 和归档 r125-1 安装包为基线，从 cache/r125a1_2_9/stage 合入已验收的 ElectricBeam 网格和材质。build_release.py 把 r125-1 的音效调用移入已验收的光束脚本，在命中或退场事件提交光束时触发一次。

局内回归检查包括蓝芯、红白螺旋、白色闪电、炮口闪光与音效、XSWL 10 km 锁距及飞行员挂点。后续基于验收包进行局部调整，并验证受影响的功能。
