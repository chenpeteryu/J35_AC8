# r126F9 · PL-10 挂点旋转烘焙

从 J35_AC8 根目录运行 python deliverables/latest_source/r126f9/build_release.py，依赖 tools/lua_test 和 archive/r126F8 中的基线封包。stock_rack_samples.log 保留计算用的 13 条 Su-57 供体原生挂架收放采样。

SK_J35_Body 内两处 SOC_Msl 的相对旋转采用各自父骨轨迹拟合，保留原位置、父骨和横滚。位置字段和旧旋转同时作为二进制匹配前置条件。停用运行时同名挂点创建和待发弹体每轮世界旋转校正。原有材质与高度处理沿用。

在同一组供体采样上，单侧纵轴最大偏差从约 4.00° 降到 1.06°。固定旋转保留挂架原动画，采样之外的局内姿态、离架方向、补弹与精确平行度待实测。ZIP、Lua 和 IoStore 回读通过，容器内仅 SK_J35_Body 资源块改变。
