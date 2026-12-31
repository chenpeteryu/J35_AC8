# F44 / F44R  ·  2026-12-27

E1 未完成的 12 秒体积动画及其加载、更新和回收代码均已撤出。保留 NUKE 及 E1 前的爆炸流程。沿用 F43 运行日志前缀与预览。build.py 还需要 archive/F40a/r126f40a/Game 作为核弹基线。仅选一个完整 ZIP。先用管理器移除旧版，尤其注意原独立 AESM Lua 模块不能残留。保留 AESM 资源。游戏运行时可用 F7 输出累计探测、扫描次数和计时。F6 仍只切换挂载刷新。

- F44 是保留已验收铰链的对照包。Game 是完整加载树。
- F44R 是原生舵面测试包。build.py 将 main.lua 的 useHinges 置为 false，排除两个 hinge 脚本，将 native 下的五个文件放入同一 IoStoreLoaderMod/AC8J35 目录。注册包中的玩家、展示机和机身改引私有资源。保留水平尾翼及其余骨骼。仅使用 J35 默认涂装，保留座舱玻璃和武器独立材质逻辑。
- F43N 为未修正轴心的中间实验，已归档，不使用。

## 本地复现

在 J35_AC8 根目录 PowerShell 执行。使用 Python 3.10、NumPy、SciPy、tools/lua_test、tools/retoc-v0.1.5、archive/r126F43 的基包以及 parallel_development/F36-H1/04_Mounts 测试。重新生成私有资产还需要 ac8_reference/scriptobjects.bin 和 Paks/global.utoc、global.ucas。它们只用于工具回读。inputs 含本次使用的本地参考骨架、动画、蓝图和姿态解析源码，不在安装包中。

~~~powershell
$env:TEMP=$env:TMP=(Resolve-Path cache).Path
$p='deliverables/latest_source/r126f44'
python -B "$p/flight.py"
python -B "$p/build.py" --test
python -B "$p/build.py"
~~~

仅重打 F44R 可给 build.py 传 --native-only。flight.py 在 cache/F43Rig_* 空目录内生成私有包，原版资产不写入游戏。使用同长度的独立目录保持对象短名，按 Zen 包导入和容器头重定向引用。副翼、襟翼、缝翼、方向舵沿先前验收的铰链重算旋转，保留偏角大小和方向，消除缝翼的供体平移。保留供体 Flap_Ad 叠加片段内容，实际混合与灯光需实测。pivot_check.csv 是原供体轴心到 J35 铰链的距离及假设偏转 15 度的估算。tracks.json 每行依次是骨名、位移键数、最小/最大角度、距轴心 100 cm 的轴线上点在旋转下的最大偏差（cm）。

~~~powershell
$env:BLENDER_USER_CONFIG="$env:TEMP/F43Blender"
& 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe' -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$p/preview_controls.py" -- (Get-Content cache/F43Rig-current.txt)
~~~

预览读取 art/J35_rigid_skin.blend、art/ac8_mesh_exchange/hinge_surfaces.json 和回读后的主序列，左侧蓝色第 50 帧，右侧橙色第 0 帧。它隔离八个活动面，不复现 AC8 运行时动画混合。

## 验证顺序

同一任务、相同画质，依次记录仅 PW-Mk.I、F44、F44R 的非 J35 稳态帧率。再比较 J35 机库、滑跑、滚转、偏航、低速、着陆和换装重生。检查舵面接缝、默认涂装、夜间发光、AESM 激活与退场、XSWL、PL10、NUKE 和 F7 日志。F44R 若加载失败或舵面异常，用 F44 隔离。实机待用户观察。

## 外部资料

- https://github.com/la-jcc/AC8MultiLockFilter/blob/a7471037e66e52ee739a50b02790ae8ab482b0ec/multilockfilter/Scripts/runtime.lua
- https://github.com/noobpickpocket/AceCombat8-Macross-Project/blob/6f8ace88ac0496b63e353738424467619b4f8481/docs/skeleton_and_socket_spec.md
- https://github.com/Warthewolf/ACE8-Skin-Studio/blob/f8a7d442a127e8332dc2167013eeb4a96460ecb5/docs/game-formats.md

