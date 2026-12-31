# r126F2 特武中文文案

以归档 r126F1 安装包和本目录 AC8J35_weapon_copy.json 为输入。XSWL、AESM、NUKE 使用 v2 定稿，显示名和简称继续使用型号。三条描述按 UE 宽字符 FString 写入，长度字段为含空终止符的负 UTF-16 码元数。用 retoc 重建后抽取这三条 DataTable 对应的资源块，放回各自原容器，以保留其余资源块。

在 J35_AC8 根目录运行以下命令。构建依赖 registration_builder/bin/Release/net9.0 下已有的 UAssetAPI、Newtonsoft.Json 和 ZstdSharp，以及 cache/j35_registration_iostore 下的 global 容器。

```powershell
dotnet build deliverables/latest_source/r126f2/WeaponCopy.csproj -p:NuGetAudit=false -o cache/r126f2-tool
python deliverables/latest_source/r126f2/build_release.py
```

发布包为 AC8J35-Loader-Test-r126F2.zip，附 SHA-256。机库实测需确认中文排版、全角引号、无截断，并检查武器列表和 HUD 的简称。
