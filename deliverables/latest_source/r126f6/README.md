# r126F6 · PL-10 原版涂装

以 r126F5 为基线。用之前提取的战雷 Dev 512×512 原版 pl_10_missile_c.png 替换 4K Endfield 底色，沿用原生 PL-10 模型。原版导引头玻璃槽的面角赋为 1，其余面角赋为 0。材质按顶点色在原版底色和黑色之间取值。Lua 与其他 IoStore 资源块沿用 r126F5。

重建时将 PL10_handoff.zip 中的 glTF、BIN 和其贴图放入 cache/r126f6/art，另将交付目录 VisualAcceptance/PL10/Stock-Dev/pl_10_missile_c.png 放入同目录并命名为 T_PL10_D.png。运行本目录 export_pl10.py 和 verify_fbx.py，再按 r126F5 的 UE 5.4 项目构建流程运行 import_pl10.py、Cook Windows、用 retoc 构建 PL10_P，最后运行本目录 build_release.py。

用户通过黑色导引头预览。FBX 回读验证黑色遮罩只覆盖原始玻璃槽，UE Cook、容器与 ZIP 差异、SHA-256 校验通过。局内待观察。
