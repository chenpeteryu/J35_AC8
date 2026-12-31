# F40a · 2026-12-21
Game 为完整发布树。使用专用工具只导入 F40a。检查不再三选一，机体与 AESM、XSWL 效果均可用，复测 PL10 选中、发射和回位。与 F40 相比只改变两个资源容器对的位置，保留独立 Lua 入口。实机待用户观察。
在 E:\AceCombat Programs\J35_AC8 下执行
```
$env:TEMP=$env:TMP=(Resolve-Path cache).Path
python -B deliverables/latest_source/r126f40a/build.py
```
依赖项目 tools/lua_test、archive/r126F40 原包及源码、parallel_development/F36-H1/04_Mounts 的 deliverables/test.lua 和 SP/deliverables/test.lua。build.py 运行模拟、校验 44 项内容及单一资源目录，打包回读。prepare.py 仅供从归档再生成 Game 和 build.py。
