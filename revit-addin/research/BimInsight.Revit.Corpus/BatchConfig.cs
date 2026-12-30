using System.IO;
using System.Text.RegularExpressions;

namespace BimInsight.Revit.Corpus;

public sealed class CorpusModel
{
    public string ModelId { get; set; } = "";
    public string SourcePath { get; set; } = "";
    public string? ExpectedSha256 { get; set; }
}

public sealed class BatchConfig
{
    public string TaskId { get; set; } = "";
    public string SourceRoot { get; set; } = "";
    public string OutputRoot { get; set; } = "";
    public string ProgressRoot { get; set; } = "";
    public string RubricPath { get; set; } = "";
    public List<CorpusModel> Models { get; set; } = [];
    public int MaxViewsPerKind { get; set; } = 3;
    public int ImagePixelSize { get; set; } = 2200;
    public bool ExportPdf { get; set; } = true;
    public bool ExportRenders { get; set; } = true;
    public bool PrivateOriginalRenders { get; set; }
    public bool ExitWhenDone { get; set; } = true;
    public bool ExportPlanExchange { get; set; }
    public bool CaptureAuditInputs { get; set; }
    public List<string> BuildingStoryLevelIds { get; set; } = [];
    public string? RoofLevelId { get; set; }
    public string RunDirectory(CorpusModel model) => Path.Combine(Path.GetFullPath(OutputRoot), model.ModelId, Guid.Parse(TaskId).ToString("N"));
    static bool Within(string path, string root)
    {
        var relative = Path.GetRelativePath(Path.GetFullPath(root), Path.GetFullPath(path));
        return relative != ".." && !relative.StartsWith(".." + Path.DirectorySeparatorChar) && !Path.IsPathRooted(relative);
    }
    public void Validate()
    {
        if (!Guid.TryParse(TaskId, out _) || !Path.IsPathFullyQualified(SourceRoot) || !Path.IsPathFullyQualified(OutputRoot)
            || !Path.IsPathFullyQualified(ProgressRoot) || !Path.IsPathFullyQualified(RubricPath)) throw new ArgumentException("Absolute paths and a task GUID are required.");
        if (Within(OutputRoot, SourceRoot) || Within(SourceRoot, OutputRoot) || Within(ProgressRoot, SourceRoot)) throw new ArgumentException("Research outputs must be separate from the original source directory.");
        if (Models.Count == 0 || Models.Count > 100 || Models.Select(m => m.ModelId).Distinct(StringComparer.OrdinalIgnoreCase).Count() != Models.Count)
            throw new ArgumentException("A batch requires unique model IDs and between one and 100 models.");
        if (MaxViewsPerKind is < 1 or > 10 || ImagePixelSize is < 512 or > 5000) throw new ArgumentException("Rendering limits exceed the bounded corpus policy.");
        if (PrivateOriginalRenders && !ExportRenders) throw new ArgumentException("Original private evidence requires render exports.");
        if (BuildingStoryLevelIds.Count > 0 || RoofLevelId is not null)
        {
            if (Models.Count != 1 || BuildingStoryLevelIds.Count != 2 || BuildingStoryLevelIds.Append(RoofLevelId ?? "").Any(id => !long.TryParse(id, out var n) || n <= 0)
                || BuildingStoryLevelIds.Append(RoofLevelId!).Distinct().Count() != 3)
                throw new ArgumentException("Preparing a template requires one source and three explicit distinct level IDs.");
        }
        foreach (var model in Models)
        {
            if (!Regex.IsMatch(model.ModelId, "^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$") || !Path.IsPathFullyQualified(model.SourcePath)
                || !Within(model.SourcePath, SourceRoot) || !Path.GetExtension(model.SourcePath).Equals(".rvt", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Model IDs must be safe path components and sources must be RVTs inside SourceRoot.");
            if (model.ExpectedSha256 is not null && !Regex.IsMatch(model.ExpectedSha256, "^[a-fA-F0-9]{64}$")) throw new ArgumentException("Expected SHA256 must contain 64 hexadecimal characters.");
        }
    }
}
