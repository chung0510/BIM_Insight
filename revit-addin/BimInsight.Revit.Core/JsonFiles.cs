using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Security.Cryptography;

namespace BimInsight.Revit.Core;

public static class JsonFiles
{
    public static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        WriteIndented = true,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        MaxDepth = 32
    };

    public static T Read<T>(string path)
    {
        var result = JsonSerializer.Deserialize<T>(File.ReadAllText(path, Encoding.UTF8), Options) ?? throw new ArgumentException("Empty JSON document.");
        if (result is ReviewReport report) report.MarkJsonExported();
        return result;
    }

    public static (Rubric Rubric, string Sha256) ReadRubric(string path)
    {
        using var file = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read);
        if (file.Length is <= 0 or > 256*1024) throw new ArgumentException("Rubric phải có dữ liệu và không quá 256 KiB.");
        var bytes = new byte[(int)file.Length];
        file.ReadExactly(bytes);
        var rubric = JsonSerializer.Deserialize<Rubric>(bytes,Options) ?? throw new ArgumentException("Empty rubric.");
        RubricEngine.Validate(rubric);
        return (rubric,Convert.ToHexStringLower(SHA256.HashData(bytes)));
    }
    public static T Clone<T>(T value) => JsonSerializer.Deserialize<T>(JsonSerializer.Serialize(value, Options), Options)!;
    public static void WriteNew<T>(string path, T value)
    {
        WriteTextNew(path, JsonSerializer.Serialize(value, Options));
        if (value is ReviewReport report) report.MarkJsonExported();
    }

    public static void WriteTextNew(string path, string text)
    {
        var target = Path.GetFullPath(path);
        var temporary = Path.Combine(Path.GetDirectoryName(target)!, ".bim-insight-" + Guid.NewGuid().ToString("N") + ".tmp");
        try
        {
            using (var stream = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                stream.Write(Encoding.UTF8.GetBytes(text));
                stream.Flush(true);
            }
            File.Move(temporary, target, false);
        }
        finally { if (File.Exists(temporary)) File.Delete(temporary); }
    }
}
