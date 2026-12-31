# J-35 r126F36 · 2026-12-17
从 E:\AceCombat Programs\J35_AC8 运行，TEMP、TMP、BLENDER_USER_RESOURCES 指向项目 cache。Game 为完整脚本，依次执行 python -B deliverables/latest_source/r126f36/test.py 和同路径 build_release.py。需要 tools/lua_test 和 archive/r126F35、r126F13 原包与校验。只用用户的专用工具安装完整 ZIP。测试机库、滑跑、收放和座舱盖。日志搜索 AC8J35 gear、ground、canopy。

重烘焙使用 Blender 5.2，先执行 build_native_gear_fbx_units_candidate.py 和 build_rest.py。对项目 J35_AC8_binding_review.blend 执行 bake_closure.py，再执行 export_canopy_lid_fbx.py。UE5.4 在 mesh_cook/Live.uproject 用 -run=pythonscript -script=绝对路径 运行。先备份移出 GearNative 下网格、骨架、动画三个旧资产，依次运行 import_native_gear.py、check_local.py、check_native_gear_contract.py、import_canopy_lid.py、read_lid.py。复制 cache/ue_gear_native_import_report.json 到本目录。对 GearNative、CanopyMotion 目录 Cook Windows，分别覆盖 stage、lid_stage 已有同名文件，保留 ABP 和玻璃。用 tools/retoc-v0.1.5/retoc.exe to-zen --version UE5_4 输入目录 目标utoc 分别生成 gear_container/J35GearNative_P.utoc、lid_container/J35CanopyLid_P.utoc 并 verify。gear_container 下 AC8J35Registration_P.ucas 和 utoc 从 F13 包取，打包脚本逐字节比对。

F36 runtime checks: landing deployment, takeoff retraction, tail stores and shadows after rearm, canopy at 60 FPS, XSWL cleanup after control transfer.

Check the nose panel and both exhausts in mission cinematics, handoff to player, rearm and takeoff. Compare normal gameplay and hangar against F35.

F36: after landing idle for at least 5 minutes, rearm and relaunch. Check UE4SS.log for gear creation stopped and bay sync failures.

F7 prints cached J35 fields from the last normal discovery pass (~1s). No live component scan. Check age and actor path. No nested weapons or unknown actor classes. F6 toggles mount refresh. Preserve UE4SS.log before restarting.

F36: compare Mission008 PL10/XSWL/AESM with F35. Check J35STATE and J35RACK logs, visible stores, SASM bay, gear and tail during taxi, landing and relaunch. No key needed. Check moving and stationary control surfaces and frame times.

F36: compare first frames of each cinematic, glass tone, nozzle shadows, AESM/NUKE/XSWL mounts and release, PL10 roll. Blender 5.2 -b -P deliverables/latest_source/r126f36/preview_roll.py from project root uses art/pl10_integration/SM_PL10.fbx.

F36: Mission008, fire XSWL before landing, compare first and repeated takeoffs and AESM to NUKE loadout change. Preserve UE4SS.log (J35STATE, J35TAIL, AESM sweep, J35PERF). No manual sampling required.

F36 首测：机库完整开合，切换视角，检查末段闪动。Mission008 进入战斗观察首帧名称，弹舱内左右 PL10 及重装后姿态。UE4SS.log 搜索 continuous lid、PL10 roll、HUD label。复查 FBX：项目根目录 J35_AC8 下运行 Blender 5.2 -b --factory-startup -P deliverables/latest_source/r126f36/inspect_lid.py，再用 Python（Pillow）运行同目录 project.py。frames.csv 为 60 Hz 全部采样，lid.png 为等比例侧面投影，角度相对全开姿态。不是实机录像。
