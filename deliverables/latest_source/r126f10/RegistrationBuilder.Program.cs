using System.Buffers.Binary;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using UAssetAPI;
using UAssetAPI.ExportTypes;
using UAssetAPI.PropertyTypes.Objects;
using UAssetAPI.PropertyTypes.Structs;
using UAssetAPI.UnrealTypes;

bool xswlOnJ35 = args.Length == 3 && args[1] == "--xswl-aesm-on-j35";
bool aesmOnJ35 = xswlOnJ35 || (args.Length == 3 && args[1] == "--rgl-aesm-on-j35");
bool rglOnJ35 = (aesmOnJ35 && !xswlOnJ35) || (args.Length == 3 && args[1] == "--rgl-on-j35");
bool xswlDescriptionOnly = args.Length == 3 && args[1] == "--xswl-description";
bool xswlNative = args.Length == 3 && args[1] == "--xswl-native-eml";
bool displayOnly = args.Length == 3 && args[1] == "--display-only";
bool aesmIdentity = args.Length == 3 && args[1] == "--aesm-identity";
bool weaponTestBuild = rglOnJ35 || xswlOnJ35;
if (!displayOnly && !xswlNative && !aesmIdentity && !xswlDescriptionOnly && !weaponTestBuild && (args.Length is < 1 or > 2 || (args.Length == 2 && args[1] is not ("--stage-meshes" or "--stage-body" or "--verify-visual-sockets" or "--verify-bay-sockets"))))
    throw new ArgumentException("Expected the J35_AC8 project directory and optional mesh build or verification mode.");

const int planeId = 935010;
const int skinId = 93501001;
const string planeName = "J350001_j35";
const string mod = "/Game/Mods/AC8J35";
const string parameterName = "DT_PlayerParameter_J350001_j35";
string root = Path.GetFullPath(args[0]);
string input = Path.Combine(root, "pw_reference", "Live", "Content", "Mods", "PWMkI", "Registration");
string staging = (displayOnly || weaponTestBuild || xswlDescriptionOnly || xswlNative || aesmIdentity) ? Path.GetFullPath(args[2]) : Path.Combine(root, "registration_staging");
const string pwRgl = "/Game/Mods/PWMkI/V16/Weapons/Blueprints/BP_PW_RGL";
string output = Path.Combine(staging, "Live", "Content", "Mods", "AC8J35", "Registration");
if (aesmIdentity)
{
    BuildAesmIdentity();
    return;
}
if (displayOnly)
{
    BuildVehicleBlueprint("Display");
    return;
}
Directory.CreateDirectory(output);
if (xswlNative)
{
    BuildXswlWeaponClass(useStockEml: true);
    return;
}
if (xswlDescriptionOnly)
{
    BuildXswlWeaponTable();
    return;
}
if (weaponTestBuild)
{
    BuildFlightParameters();
    BuildVehicleBlueprint("Player");
    return;
}
if (args.Length == 2)
{
    if (args[1] is "--verify-visual-sockets" or "--verify-bay-sockets")
        VerifyVisualSockets(root, args[1] == "--verify-bay-sockets");
    else
        StageCookedMeshes(root, args[1] == "--stage-body");
    return;
}

Build("DT_LivePartsSlotSettings", "PW900010", "J35935010", 54, 1, (asset, raw) =>
{
    ReplaceInt(raw.Data, 34, 900010, planeId);
    // Match the local Su-57 parts table (body, arms, miscellaneous).
    int[] oldSlots = [7, 7, 5];
    int[] newSlots = [6, 6, 3];
    for (int i = 0; i < oldSlots.Length; i++)
        ReplaceInt(raw.Data, 38 + 4 * i, oldSlots[i], newSlots[i]);
});
Build("DT_LiveMenuAircraftTreeExNodeDataTable", "NewRow_PWMkI", "NewRow_AC8J35", 42, 1,
    (_, raw) => ReplaceInt(raw.Data, 33, 900010, planeId));

Build("DT_LiveAircraft", "PW900010", "J35935010", 458, 1, (asset, raw) =>
{
    ReplaceInt(raw.Data, 123, 900010, planeId);
    ReplaceInt(raw.Data, 249, 90001001, skinId);
    Rename(asset, "PW0001_pwmk", planeName);
    RemapBlueprint(asset, "Player");
    RemapImport(asset, "/Game/Mods/PWMkI/V16/Data/DT_PW_PlayerParameter",
        $"{mod}/Registration/{parameterName}");
    foreach (string icon in new[] {"Fill", "Outline", "Unlock", "Glow"})
    {
        RemapImport(asset, $"/Game/Mods/PWMkI/V32/UI/T_PW_Icon_{icon}", $"{mod}/UI/T_J35_Icon_{icon}");
        RemapImport(asset, $"/Game/Mods/PWMkI/V55/UI/T_PW_Icon_{icon}_V55", $"{mod}/UI/T_J35_Icon_{icon}");
    }
    ReplaceString(ref raw.Data, "PW-Mk.I", "J-35", 3);
    ReplaceString(ref raw.Data, "Icarus Armory\nPrototype", "J-35", 2);
    ReplaceString(ref raw.Data, "Prototype", "J-35", 1);
});

Build("DT_HangarAircraft", "PW0001_pwmk", planeName, 121, 1, (asset, _) =>
{
    RemapBlueprint(asset, "Display");
    RemapImport(asset, "/Game/Cinematics/HangarLocatorSet/SM_HangarLocator_PP0028_su35",
        "/Game/Cinematics/HangarLocatorSet/SM_HangarLocator_PP0021_su57");
});

Build("DT_WingmanAircraft", "900010", "935010", 92, 1, (asset, raw) =>
{
    // Match the PW registration contract. Keep its underlying stock Su-35
    // wingman pawn as a temporary AI proxy while J-35 has no AI pawn.
    const string ai = "BP_WOP900010_pwmk";
    const string proxy = "BP_WOP1028_su35";
    // The stock names are already interned in this table's name map.
    ReplaceInt(raw.Data, 36, FindName(asset, "/Game/Mods/PWMkI/V58/Wingman/" + ai),
        FindName(asset, "/Game/Blueprints/Vehicle/AI/Wingman/" + proxy));
    ReplaceInt(raw.Data, 44, FindName(asset, ai + "_C"), FindName(asset, proxy + "_C"));
    RemapBlueprint(asset, "Player");
}, Path.Combine(root, "cache/pw_wingman/Live/Content/Mods/PWMkI/Registration"));

Build("DT_Skin", "I_EM_PW90001001", "I_EM_J3593501001", 1152, 5, (asset, raw) =>
{
    // The five serialized rows are 226 bytes each. Keep only the first row and match its key.
    if (raw.Data.Length != 18 + 5 * 226)
        throw new InvalidDataException("Unexpected skin export length.");
    raw.Data = raw.Data[..244];
    ReplaceInt(raw.Data, 14, 5, 1);
    ReplaceInt(raw.Data, 68, 90001001, skinId);
    foreach (int index in Enumerable.Range(1, 5))
    {
        RemapImport(asset, $"/Game/Mods/PWMkI/V63/Materials/MI_PW_SkinMarker_{index:00}", $"{mod}/Materials/MI_J35_Default");
        RemapImport(asset, $"/Game/Mods/PWMkI/V63/UI/T_PW_SkinIcon_{index:00}", $"{mod}/UI/T_J35_SkinIcon");
    }
    ReplaceString(ref raw.Data, "pwmk", "j35", 1);
    ReplaceString(ref raw.Data, "PW-Mk.I - Skin 05", "J-35 - Default", 1);
    ReplaceString(ref raw.Data, "Project Wingman / PW-Mk.I / Original skin 05", "J-35 / Default finish", 1);
});

string pl10Source = Path.Combine(root, "art/pl10_integration/PL10");
string pl10Target = Path.Combine(root, "registration_staging/Live/Content/Mods/PL10");
foreach (string file in Directory.EnumerateFiles(pl10Source, "*", SearchOption.AllDirectories))
{
    string destination = Path.Combine(pl10Target, Path.GetRelativePath(pl10Source, file));
    Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
    File.Copy(file, destination, overwrite: true);
}
string nukeSource = Path.Combine(root, "art/nuke_integration");
foreach (string file in Directory.EnumerateFiles(nukeSource, "*", SearchOption.AllDirectories))
{
    if (Path.GetExtension(file) == ".json") continue;
    string destination = Path.Combine(root, "registration_staging/Live/Content/Mods", Path.GetRelativePath(nukeSource, file));
    Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
    File.Copy(file, destination, overwrite: true);
}
StageXswlResources();
BuildXswlWeaponClass();
BuildXswlWeaponTable();
BuildFlightParameters();
BuildVehicleBlueprint("Player");
BuildVehicleBlueprint("Display");

foreach (string icon in new[] {"Icon_Fill", "Icon_Outline", "Icon_Unlock", "Icon_Glow", "SkinIcon"})
    BuildTexture("T_J35_" + icon, "UI");

BuildDefaultMaterial();

void BuildTexture(string name, string folder)
{
    // A single-mip, inline 512x512 PF_B8G8R8A8 UTexture2D cooked for this game.
    // The donor supplies serialization metadata only. All texels are replaced.
    const string sourceName = "T_PW_Icon_Fill_V55";
    const string sourcePath = "/Game/Mods/PWMkI/V55/UI/" + sourceName;
    const int pixelOffset = 358;
    const int bytes = 512 * 512 * 4;
    string newPath = mod + "/" + folder + "/" + name;
    string source = Directory.EnumerateFiles(Path.Combine(root, "pw_reference"), sourceName + ".uasset",
        SearchOption.AllDirectories).Single();
    var texture = Load(source);
    RawExport raw = texture.Exports.Single() as RawExport ?? throw new InvalidDataException("Expected texture export.");
    if (texture.FolderName.Value != sourcePath || raw.Data.Length != 1048958 ||
        BinaryPrimitives.ReadInt32LittleEndian(raw.Data.AsSpan(318)) != 512 ||
        BinaryPrimitives.ReadInt32LittleEndian(raw.Data.AsSpan(322)) != 512 ||
        !raw.Data.AsSpan(334, 11).SequenceEqual("PF_B8G8R8A8"u8) ||
        BinaryPrimitives.ReadInt32LittleEndian(raw.Data.AsSpan(pixelOffset + bytes)) != 512)
        throw new InvalidDataException("Unexpected UI texture layout.");
    byte[] pixels = File.ReadAllBytes(Path.Combine(root, "cache/ui_bgra", name + ".bgra"));
    if (pixels.Length != bytes) throw new InvalidDataException("Unexpected BGRA8 texture size: " + name);
    pixels.CopyTo(raw.Data.AsSpan(pixelOffset, bytes));
    // LightingGuid is a tagged FGuid. Give each newly authored image its own identity.
    byte[] id = System.Security.Cryptography.SHA256.HashData(Encoding.UTF8.GetBytes(newPath));
    id.AsSpan(0, 16).CopyTo(raw.Data.AsSpan(107, 16));
    Rename(texture, sourceName, name);
    Rename(texture, sourcePath, newPath);
    texture.FolderName = FString.FromString(newPath);
    string directory = Path.Combine(root, "registration_staging", "Live/Content/Mods/AC8J35", folder);
    Directory.CreateDirectory(directory);
    string destination = Path.Combine(directory, name + ".uasset");
    texture.Write(destination);
    var verified = Load(destination);
    var result = (RawExport)verified.Exports.Single();
    if (verified.FolderName.Value != newPath || result.ObjectName.ToString() != name ||
        !result.Data.AsSpan(pixelOffset, bytes).SequenceEqual(pixels))
        throw new InvalidDataException("UI texture package readback failed: " + name);
    Console.WriteLine($"Built and verified {newPath} (512x512 BGRA8).");
}
void BuildDefaultMaterial()
{
    const string sourceName = "MI_PP0021_su57_Gear";
    const string targetName = "MI_J35_Default";
    const string donor = "/Game/Vehicles/Aircraft/PP/PP0021_su57/";
    string oldPath = donor + "Materials/Common/" + sourceName;
    string newPath = mod + "/Materials/" + targetName;
    string source = Directory.EnumerateFiles(Path.Combine(root, "ac8_reference"), sourceName + ".uasset",
        SearchOption.AllDirectories).Single();
    var material = Load(source);
    var payload = (RawExport)material.Exports.Single();
    if (material.FolderName.Value != oldPath || payload.Data.Length != 23767 ||
        !material.GetNameMapIndexList().Any(name => name.Value == "/Game/Vehicles/Aircraft/Common/Material/MP/MP_Gear"))
        throw new InvalidDataException("Unexpected stock donor material layout.");
    foreach (var (inputSuffix, outputSuffix) in new[] {("C", "C"), ("MRO", "MRO"), ("N", "N")})
        RemapImport(material, donor + "Textures/Gear/T_PP0021_su57_Gear_" + inputSuffix,
            mod + "/Textures/T_J35_Body_" + outputSuffix);
    Rename(material, oldPath, newPath);
    Rename(material, sourceName, targetName);
    material.FolderName = FString.FromString(newPath);

    string directory = Path.Combine(root, "registration_staging", "Live/Content/Mods/AC8J35/Materials");
    Directory.CreateDirectory(directory);
    string destination = Path.Combine(directory, targetName + ".uasset");
    material.Write(destination);
    var verified = Load(destination);
    if (verified.FolderName.Value != newPath ||
        verified.Exports.Single().ObjectName.ToString() != targetName ||
        !((RawExport)verified.Exports.Single()).Data.SequenceEqual(payload.Data))
        throw new InvalidDataException("Default material readback failed.");
    Console.WriteLine($"Built and verified material {newPath}.");
}
void BuildVehicleBlueprint(string kind)
{
    const string donor = "PP0021_su57";
    string oldName = $"BP_{kind}Plane_{donor}";
    string newName = $"BP_{kind}Plane_{planeName}";
    string oldPath = $"/Game/Blueprints/Vehicle/Player/Plane/{donor}/{oldName}";
    string newPath = $"{mod}/Blueprints/{newName}";
    string source = Path.Combine(root, "ac8_reference", "Live/Content/Blueprints/Vehicle/Player/Plane",
        donor, oldName + ".uasset");
    var blueprint = Load(source);
    if (blueprint.FolderName.Value != oldPath)
        throw new InvalidDataException("Unexpected source blueprint " + source);

    // Rename the package and every self-export (generated class, CDO, graph).
    Rename(blueprint, oldPath, newPath);
    foreach (var (prefix, suffix) in new[] {("", ""), ("", "_C"), ("Default__", "_C"), ("ExecuteUbergraph_", "")})
    {
        string previous = prefix + oldName + suffix;
        if (blueprint.GetNameMapIndexList().Any(name => name.Value == previous))
            Rename(blueprint, previous, prefix + newName + suffix);
    }
    blueprint.FolderName = FString.FromString(newPath);

    string models = $"/Game/Vehicles/Aircraft/PP/{donor}/Model";
    RemapImport(blueprint, $"{models}/SK_{donor}", $"{mod}/Meshes/SK_J35_Body");
    RemapImport(blueprint, $"{models}/SK_{donor}_GearOn", $"{mod}/Meshes/SK_J35_Gear");
    if (kind == "Player")
    {
        RemapImport(blueprint, $"{models}/SM_{donor}_GearOff", $"{mod}/Meshes/SM_J35_GearOff");
        RemapWeapon(blueprint, "MSL/Player/Msl/BP_plwp_msl_r0", "/Game/Mods/PL10/Weapons/BP_PL10");
        RemapWeapon(blueprint, "MSL/Player/Hcaa/BP_plwp_hcaa_r1", aesmOnJ35
            ? "/Game/Mods/AESM/Weapons/BP_AESM" : "MSL/Player/Sasm/BP_plwp_sasm_r0");
        RemapWeapon(blueprint, "MSL/Player/Lacm/BP_plwp_lacm_r0", mod + "/Weapons/BP_NUKE");
        RemapWeapon(blueprint, "MSL/Player/Qaam/BP_plwp_qaam_r0", rglOnJ35 ? pwRgl : mod + "/Weapons/BP_XSWL");
    }
    else
    {
        const string weaponArt = "/Game/Vehicles/Weapons";
        RemapImport(blueprint, $"{weaponArt}/w_4aam_r1/Model/SM_w_4aam_r1", $"{weaponArt}/w_sasm_r0/Model/SM_w_sasm_r0");
        RemapImport(blueprint, $"{weaponArt}/w_qaam_r0/Model/SM_w_qaam_r0", $"{weaponArt}/w_eml_x0/Model/SM_w_eml_x0");
        foreach (var (donorRack, targetRack) in new[] {
            ("4aam_r1", "sasm_a0"), ("qaam_r0", "eml_x0")})
            RemapImport(blueprint, $"{weaponArt}/WeaponRack/Model/SM_WR_{donorRack}",
                $"{weaponArt}/WeaponRack/Model/SM_WR_{targetRack}");
    }

    // Keep the donor animation class and skeleton contract until the rig is retargeted.
    string directory = Path.Combine(staging, "Live/Content/Mods/AC8J35/Blueprints");
    Directory.CreateDirectory(directory);
    string destination = Path.Combine(directory, newName + ".uasset");
    blueprint.Write(destination);
    var verified = Load(destination);
    if (verified.FolderName.Value != newPath || verified.Exports.Count != blueprint.Exports.Count ||
        !verified.Exports.Select(e => e.ObjectName.ToString()).Contains(newName + "_C") ||
        !verified.Exports.Select(e => e.ObjectName.ToString()).Contains("Default__" + newName + "_C") ||
        !File.ReadAllBytes(Path.ChangeExtension(destination, ".uexp"))
            .SequenceEqual(File.ReadAllBytes(Path.ChangeExtension(source, ".uexp"))))
        throw new InvalidDataException("Blueprint scaffold round-trip failed " + newName);
    Console.WriteLine($"Built and verified blueprint scaffold {newPath}.");
}

void StageXswlResources()
{
    string source = Path.Combine(root, "art/xswl_v051/AC8XSWL");
    string target = Path.Combine(root, "registration_staging/Live/Content/Mods/AC8XSWL");
    foreach (string file in Directory.EnumerateFiles(source, "*", SearchOption.AllDirectories))
    {
        string relative = Path.GetRelativePath(source, file);
        if (relative.Replace('\\', '/').StartsWith("Weapons/BP_XSWL.", StringComparison.Ordinal))
            continue;
        string destination = Path.Combine(target, relative);
        Directory.CreateDirectory(Path.GetDirectoryName(destination)!);
        if (Path.GetExtension(file) == ".uasset")
        {
            var asset = Load(file);
            string intended = "/Game/Mods/AC8XSWL/" + Path.ChangeExtension(relative, null)!.Replace('\\', '/');
            string original = asset.FolderName.Value;
            if (original != intended)
            {
                string oldName = original[(original.LastIndexOf('/') + 1)..];
                string newName = intended[(intended.LastIndexOf('/') + 1)..];
                for (int index = 0; index < asset.GetNameMapIndexList().Count; index++)
                {
                    string name = asset.GetNameReference(index).Value;
                    if (name == original || name == oldName)
                        asset.SetNameReference(index, FString.FromString(name == original ? intended : newName));
                }
                asset.FolderName = FString.FromString(intended);
                asset.Write(destination);
                if (Load(destination).FolderName.Value != intended)
                    throw new InvalidDataException("XSWL asset identity readback failed: " + relative);
                Console.WriteLine($"Repaired XSWL package identity for {relative}.");
                continue;
            }
        }
        File.Copy(file, destination, overwrite: true);
    }
}

void BuildXswlWeaponClass(bool useStockEml = false)
{
    const string name = "BP_XSWL";
    const string stock = "BP_plwp_eml_x0";
    string donor = useStockEml ? stock : name;
    string oldPath = useStockEml ? "/Game/Blueprints/Weapons/EML/Player/" + stock
        : "/Game/Mods/AC8XSWL/Weapons/" + name;
    const string newPath = mod + "/Weapons/" + name;
    string input = useStockEml
        ? Path.Combine(root, "ac8_reference/Live/Content/Blueprints/Weapons/EML/Player", stock + ".uasset")
        : Path.Combine(root, "art/xswl_v051/AC8XSWL/Weapons", name + ".uasset");
    var asset = Load(input);
    if (asset.FolderName.Value != oldPath)
        throw new InvalidDataException("Unexpected XSWL source package identity.");
    var defaults = asset.Exports.OfType<RawExport>().Single(e => e.ObjectName.ToString() == "Default__" + donor + "_C");
    byte[] signature = useStockEml
        ? [0x43, 0xe6, 0xff, 0xff, 0xff, 10, 9, 0, 0, 0, 4]
        : [0x43, 0xcb, 0xff, 0xff, 0xff, 47, 9, 0, 0, 0, 4];
    int offset = defaults.Data.AsSpan().IndexOf(signature);
    if (offset < 0 || defaults.Data.AsSpan(offset + signature.Length).IndexOf(signature) >= 0 ||
        (!useStockEml && defaults.Data.AsSpan().IndexOf(BitConverter.GetBytes(-900010f)) < 0))
        throw new InvalidDataException("Unexpected XSWL class default ID layout.");
    defaults.Data[offset + 5] = 114;
    Rename(asset, oldPath, newPath);
    if (useStockEml) ReplaceNames(asset, stock, name);
    asset.FolderName = FString.FromString(newPath);
    string folder = Path.Combine(Path.GetDirectoryName(output)!, "Weapons");
    Directory.CreateDirectory(folder);
    string destination = Path.Combine(folder, name + ".uasset");
    asset.Write(destination);
    var verified = Load(destination);
    var cookedDefaults = verified.Exports.OfType<RawExport>().Single(e => e.ObjectName.ToString() == "Default__" + name + "_C");
    if (verified.FolderName.Value != newPath || !cookedDefaults.Data.SequenceEqual(defaults.Data))
        throw new InvalidDataException("XSWL weapon class readback failed.");
    Console.WriteLine($"Built XSWL from {donor} with ID 114.");
}

void BuildAesmIdentity()
{
    string content = Path.Combine(staging, "Live/Content/Mods/AESM");
    string blueprint = Path.Combine(content, "Weapons/BP_AESM.uasset");
    var asset = Load(blueprint);
    if (asset.FolderName.Value != "/Game/Mods/AESM/Weapons/BP_AESM")
        throw new InvalidDataException("Unexpected AESM class package.");
    var defaults = asset.Exports.OfType<RawExport>().Single(e => e.ObjectName.ToString() == "Default__BP_AESM_C");
    // The ESM clone retains its donor defaults. The other 0x22 in the export is a name index.
    byte[] anchor = [0xed, 0xff, 0xff, 0xff, 4, 0, 0, 0, 1, 0, 0, 0, 34, 1, 0, 0, 0, 0, 0, 0, 0, 8, 0, 0, 0];
    int at = defaults.Data.AsSpan().IndexOf(anchor);
    if (at != 342 || defaults.Data.AsSpan(at + anchor.Length).IndexOf(anchor) >= 0)
        throw new InvalidDataException("Unexpected AESM donor defaults at the candidate ID offset.");
    defaults.Data[at + 12] = 116;
    asset.Write(blueprint);
    var checkedDefaults = Load(blueprint).Exports.OfType<RawExport>().Single(e => e.ObjectName.ToString() == "Default__BP_AESM_C");
    if (!checkedDefaults.Data.SequenceEqual(defaults.Data))
        throw new InvalidDataException("AESM class readback differs.");

    string table = Path.Combine(content, "Registration/DT_AESM.uasset");
    var weaponTable = Load(table);
    if (weaponTable.FolderName.Value != "/Game/Mods/AESM/Registration/DT_AESM")
        throw new InvalidDataException("Unexpected AESM data table package.");
    var row = (RawExport)weaponTable.Exports.Single();
    if (row.Data[32] != 116 || !row.Data.AsSpan(37, 5).SequenceEqual("aesm\0"u8))
        throw new InvalidDataException("Unexpected AESM descriptor row.");
    ReplaceString(ref row.Data, "Weapon_Name_esm", "AESM", 1);
    ReplaceString(ref row.Data, "WeaponShort_Name_esm", "AESM", 1);
    ReplaceString(ref row.Data, "Weapon_Description_esm", "Active electronic support measures. Generates a persistent electromagnetic field around the aircraft.", 1);
    weaponTable.Write(table);
    if (!((RawExport)Load(table).Exports.Single()).Data.SequenceEqual(row.Data))
        throw new InvalidDataException("AESM table readback differs.");
    Console.WriteLine("Built AESM display text and class identity candidate 116.");
}

void BuildXswlWeaponTable()
{
    const string table = "DT_LiveWeapon";
    const string name = "DT_XSWL";
    const string oldPath = "/Game/Datatables/Information/" + table;
    const string newPath = mod + "/Registration/" + name;
    const int start = 1596, end = 1817, id = 14;
    var stock = Load(Path.Combine(root, "ac8_reference/Live/Content/Datatables/Information", table + ".uasset"));
    var raw = (RawExport)stock.Exports.Single();
    var eml = raw.Data[start..end];
    if (raw.Data.Length != 10982 || BinaryPrimitives.ReadInt32LittleEndian(raw.Data.AsSpan(14)) != 49 ||
        eml[id] != 10 || !eml.AsSpan(15, 8).SequenceEqual(new byte[] {4, 0, 0, 0, 101, 109, 108, 0}) ||
        raw.Data[end + id] != 11)
        throw new InvalidDataException("Stock DT_LiveWeapon row layout changed.");
    int key = stock.AddNameReference(FString.FromString("XSWL"));
    BinaryPrimitives.WriteInt32LittleEndian(eml.AsSpan(0), key);
    BinaryPrimitives.WriteInt32LittleEndian(eml.AsSpan(4), 0);
    eml[id] = 114;
    eml = [.. eml[..15], 5, 0, 0, 0, 120, 115, 119, 108, 0, .. eml[23..]];
    // PW RGL uses literal display strings in the same table.
    ReplaceString(ref eml, "Weapon_Name_emlb", "XSWL", 1);
    ReplaceString(ref eml, "WeaponShort_Name_emlb", "XSWL", 1);
    ReplaceString(ref eml, "Weapon_Description_emlb", "Xeno electromagnetic Shockwave Weapon Laser. A bay-mounted emitter fires concentrated electromagnetic pulses at a single air or ground target.", 1);
    raw.Data = [.. raw.Data[..18], .. eml];
    BinaryPrimitives.WriteInt32LittleEndian(raw.Data.AsSpan(14), 1);
    Rename(stock, oldPath, newPath);
    Rename(stock, table, name);
    stock.FolderName = FString.FromString(newPath);
    string destination = Path.Combine(output, name + ".uasset");
    stock.Write(destination);
    var verified = Load(destination);
    if (verified.FolderName.Value != newPath || verified.GetNameReference(key).Value != "XSWL" ||
        !((RawExport)verified.Exports.Single()).Data.SequenceEqual(raw.Data))
        throw new InvalidDataException("XSWL weapon table readback failed.");
    Console.WriteLine("Built XSWL weapon table from stock EML (114).");
}

void BuildFlightParameters()
{
    const string donor = "DT_PlayerParameter_PP0021_su57";
    string oldPath = "/Game/Datatables/Player/Parameter/" + donor;
    string newPath = $"{mod}/Registration/{parameterName}";
    string original = Path.Combine(root, "ac8_reference/Live/Content/Datatables/Player/Parameter", donor + ".uasset");
    var asset = Load(original);
    var raw = (RawExport)asset.Exports.Single();
    if (asset.FolderName.Value != oldPath || raw.Data.Length != 31717 ||
        !raw.Data.AsSpan(30, 3).SequenceEqual(new byte[] {21, 13, 17}))
        throw new InvalidDataException("Unexpected Su-57 flight parameter or weapon layout.");
    byte[] weapons = [rglOnJ35 ? (byte)47 : (byte)114, aesmOnJ35 ? (byte)116 : (byte)24, 115];
    weapons.CopyTo(raw.Data.AsSpan(30, 3));
    Rename(asset, oldPath, newPath);
    Rename(asset, donor, parameterName);
    asset.FolderName = FString.FromString(newPath);
    asset.Write(Path.Combine(output, parameterName + ".uasset"));
}

static void ReplaceNames(UAsset asset, string from, string to)
{
    for (int i = 0; i < asset.GetNameMapIndexList().Count; i++)
    {
        string previous = asset.GetNameReference(i).Value;
        if (previous.Contains(from, StringComparison.Ordinal))
            asset.SetNameReference(i, FString.FromString(previous.Replace(from, to, StringComparison.Ordinal)));
    }
}

static void RemapWeapon(UAsset asset, string from, string to)
{
    const string prefix = "/Game/Blueprints/Weapons/";
    Rename(asset, prefix + from, to.StartsWith("/Game/", StringComparison.Ordinal) ? to : prefix + to);
    ReplaceNames(asset, from[(from.LastIndexOf('/') + 1)..] + "_C", to[(to.LastIndexOf('/') + 1)..] + "_C");
}
void RemapBlueprint(UAsset asset, string kind)
{
    string original = $"BP_{kind}Plane_PW0001_pwmk";
    string target = $"BP_{kind}Plane_{planeName}";
    Rename(asset, $"/Game/Blueprints/Vehicle/Player/Plane/PW0001_pwmk/{original}", $"{mod}/Blueprints/{target}");
    Rename(asset, $"{original}_C", $"{target}_C");
}

void Build(string table, string sourceKey, string targetKey, int sourceExportFileSize, int rows,
           Action<UAsset, RawExport> customize, string sourceDirectory = null)
{
    string oldPath = "/Game/Mods/PWMkI/Registration/" + table;
    string newPath = mod + "/Registration/" + table;
    string file = table + ".uasset";
    string original = Path.Combine(sourceDirectory ?? input, file);
    var asset = Load(original);
    if (asset.FolderName.Value != oldPath || new FileInfo(Path.ChangeExtension(original, ".uexp")).Length != sourceExportFileSize)
        throw new InvalidDataException("Unexpected reference package layout for " + table);
    RawExport raw = asset.Exports.Single() as RawExport ?? throw new InvalidDataException("Expected one raw export.");
    int sourceIndex = FindName(asset, sourceKey);
    if (BinaryPrimitives.ReadInt32LittleEndian(raw.Data.AsSpan(14)) != rows ||
        BinaryPrimitives.ReadInt32LittleEndian(raw.Data.AsSpan(18)) != sourceIndex)
        throw new InvalidDataException("Unexpected source rows for " + table);
    customize(asset, raw);
    asset.SetNameReference(sourceIndex, FString.FromString(targetKey));
    Rename(asset, oldPath, newPath);
    asset.FolderName = FString.FromString(newPath);
    string destination = Path.Combine(output, file);
    asset.Write(destination);
    var verified = Load(destination);
    var verifiedRaw = (RawExport)verified.Exports.Single();
    if (verified.FolderName.Value != newPath || verified.GetNameReference(sourceIndex).Value != targetKey ||
        !raw.Data.SequenceEqual(verifiedRaw.Data))
        throw new InvalidDataException("Legacy asset round-trip failed: " + table);
    Console.WriteLine($"Built and verified {newPath} ({targetKey}).");
}

static void Rename(UAsset asset, string from, string to) =>
    asset.SetNameReference(FindName(asset, from), FString.FromString(to));


static void RemapImport(UAsset asset, string from, string to)
{
    Rename(asset, from, to);
    Rename(asset, from[(from.LastIndexOf('/') + 1)..], to[(to.LastIndexOf('/') + 1)..]);
}

static UAsset Load(string path) =>
    new(path, EngineVersion.VER_UE5_4, customSerializationFlags: CustomSerializationFlags.SkipParsingExports);

static int FindName(UAsset asset, string name) =>
    Enumerable.Range(0, asset.GetNameMapIndexList().Count).Single(index => asset.GetNameReference(index).Value == name);

static void VerifyVisualSockets(string root, bool standardBayMounts)
{
    string path = Path.Combine(root, "cache/registration_roundtrip/Live/Content/Mods/AC8J35/Meshes/SK_J35_Body.uasset");
    var mesh = new UAsset(path, EngineVersion.VER_UE5_4);
    var body = mesh.Exports.OfType<NormalExport>().Single(export => export.ObjectName.ToString() == "SK_J35_Body");
    var sockets = ((ArrayPropertyData)body["Sockets"]).Value.Cast<ObjectPropertyData>()
        .Select(property => mesh.Exports[property.Value.Index - 1]).OfType<NormalExport>().ToArray();
    using var anchors = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "cache/j35_source_mounts.json")));
    foreach (var (name, anchor) in new[] {
        ("SOC_EF_Burner_01", "nozzle_1"), ("SOC_EF_Burner_02", "nozzle_2"), ("SOC_Pilot_Origin_01", "pilot1") })
    {
        var socket = sockets.Single(item => item["SocketName"]?.ToString() == name);
        if (socket.OuterIndex.Index != mesh.Exports.IndexOf(body) + 1 ||
            socket["BoneName"]?.ToString() != "BN_Body" ||
            socket["RelativeLocation"] is not StructPropertyData point ||
            point.Value.Single() is not VectorPropertyData vector || socket["RelativeRotation"] is null)
            throw new InvalidDataException($"Unverified mesh-owned visual socket: {name}");
        var expected = anchors.RootElement.GetProperty(anchor).EnumerateArray().Select(item => item.GetDouble()).ToArray();
        if (anchor == "pilot1") expected[2] += 25.0;
        var actual = new[] { vector.Value.X, vector.Value.Z, -vector.Value.Y };
        if (actual.Zip(expected).Any(pair => Math.Abs(pair.First - pair.Second) > 0.01))
            throw new InvalidDataException($"Cooked position differs from J-35 source anchor: {name}");
        Console.WriteLine($"{name} component cm: {string.Join(", ", actual)}");
    }
    foreach (var (name, bone, expected) in new[] {
        ("SOC_Msl_01", "BN_MissileCover_18", new[] {66.474932, -122.250604, 202.967618}),
        ("SOC_Msl_02", "BN_MissileCover_17", new[] {66.468968, -122.187632, -202.906735}) })
    {
        var socket = sockets.SingleOrDefault(item => item["SocketName"]?.ToString() == name);
        if (socket is null && !standardBayMounts) continue;
        if (!standardBayMounts || socket is null || socket.OuterIndex.Index != mesh.Exports.IndexOf(body) + 1 ||
            socket["BoneName"]?.ToString() != bone || socket["RelativeLocation"] is not StructPropertyData point ||
            point.Value.Single() is not VectorPropertyData vector)
            throw new InvalidDataException($"Unverified standard bay socket: {name}");
        var actual = new[] {vector.Value.X, vector.Value.Y, vector.Value.Z};
        if (actual.Zip(expected).Any(pair => Math.Abs(pair.First - pair.Second) > 0.01))
            throw new InvalidDataException($"Cooked rack position differs from J-35 bay anchor: {name}");
        Console.WriteLine($"{name} {bone} local cm: {string.Join(", ", actual)}");
    }
}

static void StageCookedMeshes(string root, bool bodyOnly)
{
    const string destinationPackage = "/Game/Mods/AC8J35/Meshes/";
    const string stockSkeletonPath = "/Game/Vehicles/Aircraft/PP/PP0021_su57/Skeleton/";
    const string materialPath = "/Game/Mods/AC8J35/Materials/MI_J35_Default";
    string cooked = Path.Combine(root, "mesh_cook", "Saved/Cooked/Windows/Live/Content/Mods/AC8J35/Meshes");
    string stage = Path.Combine(root, "registration_staging", "Live/Content/Mods/AC8J35/Meshes");
    string work = Path.Combine(root, "cache", "mesh_cook_merge");
    Directory.CreateDirectory(work);
    using var report = JsonDocument.Parse(File.ReadAllText(Path.Combine(root, "cache", "ue_mesh_import_report.json")));
    var resultFiles = new List<string>();
    foreach (var (mesh, skeleton) in new[] {
        ("SK_J35_Body", "S_PP0021_su57"), ("SK_J35_Gear", "S_PP0021_su57_GearOn"), ("SM_J35_GearOff", "")})
    {
        if (bodyOnly && mesh != "SK_J35_Body") continue;
        string file = mesh + ".uasset";
        string original = Path.Combine(cooked, file);
        string verified = Path.Combine(work, file);
        var asset = Load(original);
        if (asset.FolderName.Value != destinationPackage + mesh)
            throw new InvalidDataException("Unexpected cooked package name: " + original);
        FindName(asset, materialPath);
        if (skeleton.Length > 0)
        {
            string old = report.RootElement.GetProperty(mesh).GetProperty("editor_skeleton").GetString() ?? "";
            int dot = old.LastIndexOf('.');
            if (dot < 0 || !old.StartsWith(destinationPackage, StringComparison.Ordinal))
                throw new InvalidDataException("Unexpected imported skeleton reference: " + old);
            Rename(asset, old[..dot], stockSkeletonPath + skeleton);
            Rename(asset, old[(dot + 1)..], skeleton);
        }
        asset.Write(verified);
        var readback = Load(verified);
        FindName(readback, materialPath);
        if (skeleton.Length > 0)
        {
            FindName(readback, stockSkeletonPath + skeleton);
            FindName(readback, skeleton);
        }
        if (!File.ReadAllBytes(Path.ChangeExtension(original, ".uexp"))
            .SequenceEqual(File.ReadAllBytes(Path.ChangeExtension(verified, ".uexp"))))
            throw new InvalidDataException("Mesh export changed during reference remap: " + mesh);
        resultFiles.Add(verified);
        resultFiles.Add(Path.ChangeExtension(verified, ".uexp"));
        foreach (string ext in new[] {".ubulk", ".uptnl", ".m.ubulk"})
        {
            string bulk = Path.Combine(cooked, mesh + ext);
            if (File.Exists(bulk)) resultFiles.Add(bulk);
        }
    }
    Directory.CreateDirectory(stage);
    foreach (string file in resultFiles)
        File.Copy(file, Path.Combine(stage, Path.GetFileName(file)), overwrite: true);
    Console.WriteLine("Staged cooked meshes with verified material and stock skeleton references.");
}

static void ReplaceInt(byte[] data, int offset, int from, int to)
{
    var span = data.AsSpan(offset, 4);
    if (BinaryPrimitives.ReadInt32LittleEndian(span) != from)
        throw new InvalidDataException($"Unexpected row value at export byte {offset}.");
    BinaryPrimitives.WriteInt32LittleEndian(span, to);
}

static byte[] FStringBytes(string text)
{
    byte[] bytes = Encoding.ASCII.GetBytes(text + "\0");
    var result = new byte[4 + bytes.Length];
    BinaryPrimitives.WriteInt32LittleEndian(result, bytes.Length);
    bytes.CopyTo(result.AsSpan(4));
    return result;
}

static void ReplaceString(ref byte[] data, string from, string to, int expected)
{
    byte[] needle = FStringBytes(from);
    byte[] replacement = FStringBytes(to);
    using var result = new MemoryStream();
    int found = 0;
    ReadOnlySpan<byte> rest = data;
    while (rest.IndexOf(needle) is int offset && offset >= 0)
    {
        result.Write(rest[..offset]);
        result.Write(replacement);
        rest = rest[(offset + needle.Length)..];
        found++;
    }
    if (found != expected) throw new InvalidDataException($"Expected {expected} instances of serialized {from}, got {found}.");
    result.Write(rest);
    data = result.ToArray();
}

