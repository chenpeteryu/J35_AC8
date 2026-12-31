using UAssetAPI;
using UAssetAPI.UnrealTypes;

if (args.Length != 2)
    throw new ArgumentException("Expected donor AnimBP asset and staging directory.");

const string source = "ABP_PlayerPlane_PP0021_su57_LandingGear";
const string target = "ABP_J35_LandingGear";
const string oldPath = "/Game/Blueprints/Vehicle/Player/Plane/PP0021_su57/" + source;
const string newPath = "/Game/Mods/AC8J35/GearNative/" + target;
const string donor = "/Game/Vehicles/Aircraft/PP/PP0021_su57/";
const string gear = "/Game/Mods/AC8J35/GearNative/";
const string additive = donor + "Animation/A_PP0021_su57_Landinggear_Ad";

UAsset Load(string file) =>
    new(file, EngineVersion.VER_UE5_4, customSerializationFlags: CustomSerializationFlags.SkipParsingExports);

if (Directory.Exists(args[0]))
{
    const string oldMesh = "/Game/Mods/AC8J35/Meshes/SK_J35_Gear";
    const string mesh = gear + "SK_J35_GearNative";
    foreach (string kind in new[] { "Player", "Display" })
    {
        string file = $"BP_{kind}Plane_J350001_j35.uasset";
        string relative = Path.Combine("Live", "Content", "Mods", "AC8J35", "Blueprints", file);
        string input = Path.Combine(args[0], relative);
        var plane = Load(input);
        var substitutions = new Dictionary<string, string>
        {
            [oldPath] = newPath,
            [source + "_C"] = target + "_C",
            [oldMesh] = mesh,
            ["SK_J35_Gear"] = "SK_J35_GearNative",
        };
        foreach (var (from, to) in substitutions)
        {
            int index = Enumerable.Range(0, plane.GetNameMapIndexList().Count)
                .Single(i => plane.GetNameReference(i).Value == from);
            plane.SetNameReference(index, FString.FromString(to));
        }
        string output = Path.Combine(args[1], relative);
        Directory.CreateDirectory(Path.GetDirectoryName(output)!);
        plane.Write(output);
        var result = Load(output);
        var keys = result.GetNameMapIndexList().Select(name => name.Value).ToHashSet();
        if (result.FolderName.Value != plane.FolderName.Value
            || substitutions.Any(pair => keys.Contains(pair.Key) || !keys.Contains(pair.Value))
            || !File.ReadAllBytes(Path.ChangeExtension(output, ".uexp"))
                .SequenceEqual(File.ReadAllBytes(Path.ChangeExtension(input, ".uexp"))))
            throw new InvalidDataException($"Plane binding did not round-trip: {file}");
        Console.WriteLine($"Verified private gear binding in {file}; export bytes unchanged.");
    }
    return;
}

var asset = Load(args[0]);
if (asset.FolderName.Value != oldPath)
    throw new InvalidDataException("Unexpected source AnimBP package");

void Rename(string from, string to)
{
    int index = Enumerable.Range(0, asset.GetNameMapIndexList().Count)
        .Single(i => asset.GetNameReference(i).Value == from);
    asset.SetNameReference(index, FString.FromString(to));
}
void Remap(string from, string to)
{
    Rename(from, to);
    Rename(from[(from.LastIndexOf('/') + 1)..], to[(to.LastIndexOf('/') + 1)..]);
}

Rename(oldPath, newPath);
foreach (var (prefix, suffix) in new[] { ("", ""), ("", "_C"), ("Default__", "_C"), ("ExecuteUbergraph_", "") })
    if (asset.GetNameMapIndexList().Any(name => name.Value == prefix + source + suffix))
        Rename(prefix + source + suffix, prefix + target + suffix);
Remap(donor + "Skeleton/S_PP0021_su57_GearOn", gear + "SK_J35_GearNative_Skeleton");
Remap(donor + "Animation/A_PP0021_su57_GearOn", gear + "A_J35_Gear_NativeDeploy");
asset.FolderName = FString.FromString(newPath);
string directory = Path.Combine(args[1], "Live/Content/Mods/AC8J35/GearNative");
Directory.CreateDirectory(directory);
string destination = Path.Combine(directory, target + ".uasset");
asset.Write(destination);
var verified = Load(destination);
var names = verified.GetNameMapIndexList().Select(name => name.Value).ToHashSet();
if (verified.FolderName.Value != newPath
    || !names.Contains(gear + "SK_J35_GearNative_Skeleton")
    || !names.Contains(gear + "A_J35_Gear_NativeDeploy")
    || !names.Contains("ABP_J35_LandingGear_C")
    || !names.Contains("Default__ABP_J35_LandingGear_C")
    || !names.Contains(additive)
    || !names.Contains("LiveAnimNode_FlightEngineBlend")
    || !File.ReadAllBytes(Path.ChangeExtension(destination, ".uexp"))
        .SequenceEqual(File.ReadAllBytes(Path.ChangeExtension(args[0], ".uexp"))))
    throw new InvalidDataException("AnimBP binary readback failed");
Console.WriteLine($"Verified {newPath}. Native graph export bytes preserved.");

