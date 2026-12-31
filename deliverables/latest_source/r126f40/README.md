# F40 Master · 2026-12-20
完整发布树 Game。仅替换 AC8J35/Scripts/bay_visuals.lua。使用专用工具单独加载 F40，避免叠加旧包。先选 PL10 停留 5 秒，再单发、连发，观察开门、离架、回收。切 AESM 并激活，观察收轮过场和换装后再发射。记录 [F40 bay] 和 [AC8J35 bay sync]。
在 E:\AceCombat Programs\J35_AC8 下执行
```
$env:TEMP=$env:TMP=(Resolve-Path cache).Path
python -B deliverables/latest_source/r126f40/build.py
```
依赖 tools/lua_test、deliverables/archive/r126F39 的发布包、parallel_development/F36-H1/04_Mounts 下 deliverables/test.lua 与 SP/deliverables/test.lua。build.py 编译、运行 test.lua 及挂架模拟、校验差异、封包和回读。prepare.py 为历史生成脚本，仅从归档重建本轮改动时使用，需预先复制 r126F39/source/Game 并保留 archive/v1.1-esys/AC8J35-V1.1.zip，执行会覆盖本轮脚本及测试。待用户观察。
