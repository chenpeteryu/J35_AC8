# r126F1 合并与验证

可安装包为 [AC8J35-Loader-Test-r126F1.zip](../../AC8J35-Loader-Test-r126F1.zip)，另附同名 SHA-256 校验文件。

以[归档 r126](../../archive/r126/)为基线，从 [F3 完整交接包](../../J35-r125A1-2-9F3-Complete-Handoff.zip)提取四个 Lua 脚本。替换 main.lua 和 nuke_runtime.lua，新增 pl10_mount_visuals.lua 和 special_mount_visuals.lua。所有运行脚本均保存在本目录的 Game 树中。资源构建沿用归档 r126 的源码说明及容器。完整差异见[补丁](../../archive/r126/r126-to-r126F1.diff)。

使用项目的 Python 和 tools/lua_test 运行本目录 build_release.py。它核对输入 SHA-256、ZIP 完整性、基线一致性和 F3 源码，再编译 Lua、运行 F3 挂载模拟测试并逐个比较输出包内的文件内容。

游戏内待观察。进入机库及任务检查 NUKE 初始挂载和双发装填，确认切换 XSWL 后挂载显示正常，并检查 PL10、AESM、SASM 的待机位置和外观。随后回归 XSWL 10 km 锁定、命中和超时退场光束及音效、飞行员挂点。
