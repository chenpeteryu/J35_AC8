using System.Buffers.Binary;
using System.Text;
using System.Text.Json;
using UAssetAPI;
using UAssetAPI.ExportTypes;
using UAssetAPI.UnrealTypes;

static UAsset Load(string path) =>
    new(path, EngineVersion.VER_UE5_4, customSerializationFlags: CustomSerializationFlags.SkipParsingExports);

static byte[] Serialize(string text, Encoding encoding, int length)
{
    byte[] payload = encoding.GetBytes(text + "\0");
    byte[] result = new byte[4 + payload.Length];
    BinaryPrimitives.WriteInt32LittleEndian(result, length);
    payload.CopyTo(result, 4);
    return result;
}

using var copy = JsonDocument.Parse(File.ReadAllBytes(args[0]));
foreach (var weapon in copy.RootElement.GetProperty("weapons").EnumerateArray())
{
    string name = weapon.GetProperty("weapon").GetString()!;
    string original = name switch
    {
        "XSWL" => "Xeno electromagnetic Shockwave Weapon Laser. A bay-mounted emitter fires concentrated electromagnetic pulses at a single air or ground target.",
        "AESM" => "Active electronic support measures. Generates a persistent electromagnetic field around the aircraft.",
        "NUKE" => "Nuclear special weapon. 3 km area elimination with a 46 s blast effect.",
        _ => throw new InvalidDataException(name),
    };
    string text = weapon.GetProperty("text").GetProperty("zh-Hans").GetProperty("description").GetString()!;
    string path = Directory.GetFiles(args[1], $"DT_{name}.uasset", SearchOption.AllDirectories).Single();
    var asset = Load(path);
    var export = (RawExport)asset.Exports.Single();
    byte[] old = Serialize(original, Encoding.ASCII, original.Length + 1);
    byte[] replacement = Serialize(text, Encoding.Unicode, -(text.Length + 1));
    if (args.Length == 2)
    {
        if (export.Data.AsSpan().IndexOf(replacement) < 0 || export.Data.AsSpan().IndexOf(old) >= 0)
            throw new InvalidDataException($"Cooked description readback mismatch in {path}");
        Console.WriteLine($"{name}: {text}");
        continue;
    }
    int offset = export.Data.AsSpan().IndexOf(old);
    if (offset < 0 || export.Data.AsSpan(offset + old.Length).IndexOf(old) >= 0)
        throw new InvalidDataException($"Expected one source description in {path}");
    byte[] expected = [..export.Data[..offset], ..replacement, ..export.Data[(offset + old.Length)..]];
    if (args.Length == 3)
    {
        export.Data = expected;
        asset.Write(path);
        if (!((RawExport)Load(path).Exports.Single()).Data.SequenceEqual(expected))
            throw new InvalidDataException($"Export readback mismatch in {path}");
    }
}

