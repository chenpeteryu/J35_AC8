# F39 Master · 2026-12-20
Game 为完整发布树。在 E:\AceCombat Programs\J35_AC8 下用 PowerShell 运行
```
$env:TEMP=$env:TMP=(Resolve-Path cache).Path
python -B deliverables/latest_source/r126f39/build.py
```
依赖项目 tools/lua_test、archive/r126F37 的原 ZIP 以及 parallel_development/F36-H1/04_Mounts 下 deliverables/test.lua 和 SP/deliverables/test.lua。build.py 对当前 Game 编译并模拟、生成差异、打包和回读。test.lua 是新增模拟。seed.py、edit.py、bay.py、finalize.py 为按顺序从各分支还原本次编辑的历史脚本，非日常构建入口，运行会覆盖 Game。源分支保存在 archive 下的 r126F37、r126F38-XSWL、r126F37-AESM，另需 latest_source/r126f36 和 PL10 A6 原包。ESYS 不参与。
只用专用工具单独加载 F39，先停用旧版本和分支包，尤其不要残留 J35GearGraph_P。检查展机轮底、出击舱盖、连续滑跑放轮与收轮、PL10 选择与点射、AESM 开启、NUKE 弹体位置。降落后保持换装 10 秒再起飞，核对 HUD、操控恢复和 [F39 rearm] 距离、released 记录。若换装后无法正常加速，停用候选并保留 UE4SS.log。游戏内待用户观察。
