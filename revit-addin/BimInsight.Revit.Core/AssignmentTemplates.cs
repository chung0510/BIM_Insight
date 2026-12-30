using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace BimInsight.Revit.Core;

public sealed class AssignmentTemplate
{
    public string Schema { get; set; } = "";
    public string TemplateId { get; set; } = "";
    public string TemplateVersion { get; set; } = "";
    public string MarkerGuid { get; set; } = "";
    public string Title { get; set; } = "";
    public int BuildingStoryLevelCount { get; set; }
    public bool RequiresRoofLevel { get; set; }
    public List<string> Limitations { get; set; } = [];
}

public sealed class AssignmentContext
{
    public string Schema { get; set; } = "bim_insight_assignment_template_v1";
    public string TemplateId { get; set; } = "";
    public string TemplateVersion { get; set; } = "";
    public string TemplateSha256 { get; set; } = "";
    public string MarkerGuid { get; set; } = "";
    public bool Present { get; set; }
    public List<string> BuildingStoryLevelIds { get; set; } = [];
    public string? RoofLevelId { get; set; }
    public string SourceSha256 { get; set; } = "";
}

public sealed record AssignmentLevel(string Id, double Elevation);

public static class AssignmentTemplates
{
    public const string Id = "BIM_INSIGHT_TWO_STORY_RVT2027_V1";
    public const string Version = "1.0.0";
    public const string MarkerGuid = "f40e4cd4-a0ef-4837-aad2-e867f4d01651";
    static bool Hash(string value) => Regex.IsMatch(value ?? "", "^[a-f0-9]{64}$");
    static bool LevelId(string? value) => long.TryParse(value, out var id) && id > 0;

    public static (AssignmentTemplate Template, string Sha256) Read(string path)
    {
        var bytes = File.ReadAllBytes(path);
        if (bytes.Length is < 1 or > 16384) throw new ArgumentException("Assignment template exceeds its size limit.");
        var template = JsonSerializer.Deserialize<AssignmentTemplate>(bytes, JsonFiles.Options) ?? throw new ArgumentException("Empty assignment template.");
        if (template.Schema != "bim_insight_assignment_template_definition_v1" || template.TemplateId != Id
            || template.TemplateVersion != Version || template.MarkerGuid != MarkerGuid || template.BuildingStoryLevelCount != 2
            || !template.RequiresRoofLevel || template.Limitations.Count == 0)
            throw new ArgumentException("Unsupported assignment template.");
        return (template, Convert.ToHexStringLower(SHA256.HashData(bytes)));
    }

    public static AssignmentContext Missing(AssignmentTemplate template, string templateHash, string sourceHash)
    {
        var context = new AssignmentContext { TemplateId = template.TemplateId, TemplateVersion = template.TemplateVersion,
            TemplateSha256 = templateHash, MarkerGuid = template.MarkerGuid, SourceSha256 = sourceHash };
        Validate(context, sourceHash);
        return context;
    }

    public static AssignmentContext Bind(AssignmentTemplate template, string templateHash, IReadOnlyList<string> stories, string roof,
        IReadOnlyList<AssignmentLevel> availableLevels, string sourceHash)
    {
        var context = Missing(template, templateHash, sourceHash);
        context.Present = true; context.BuildingStoryLevelIds = [.. stories]; context.RoofLevelId = roof;
        Validate(context, sourceHash);
        var levels = availableLevels.ToDictionary(x => x.Id, StringComparer.Ordinal);
        var ids = stories.Append(roof).ToList();
        if (ids.Any(id => !levels.TryGetValue(id, out var level) || !double.IsFinite(level.Elevation))
            || levels[stories[0]].Elevation >= levels[stories[1]].Elevation || levels[stories[1]].Elevation >= levels[roof].Elevation)
            throw new ArgumentException("Select two existing storey levels in elevation order and a distinct roof above them.");
        return context;
    }

    public static void Validate(AssignmentContext context, string sourceHash)
    {
        if (context.Schema != "bim_insight_assignment_template_v1" || context.TemplateId != Id || context.TemplateVersion != Version
            || context.MarkerGuid != MarkerGuid || !Hash(context.TemplateSha256) || !Hash(sourceHash) || context.SourceSha256 != sourceHash
            || context.BuildingStoryLevelIds is null)
            throw new ArgumentException("Assignment context does not match its template or saved RVT source.");
        if (context.Present ? context.BuildingStoryLevelIds.Count != 2 || context.BuildingStoryLevelIds.Any(id => !LevelId(id))
                || !LevelId(context.RoofLevelId) || context.BuildingStoryLevelIds.Append(context.RoofLevelId!).Distinct().Count() != 3
            : context.BuildingStoryLevelIds.Count != 0 || context.RoofLevelId is not null)
            throw new ArgumentException("Assignment level roles are missing, duplicated or invalid.");
    }
}

public static class PlanExchange
{
    public static ReviewReport Export21(ReviewReport native)
    {
        if (native.SchemaVersion != "2.2.0" || native.Format != "bim_insight_revit_review_v1" || !ReviewPolicy.SourceReady(native.Source)
            || native.Results.Count != 65 || native.Results.Select(x => x.Id).Distinct().Count() != 65)
            throw new ArgumentException("Plan exchange requires a complete source-bound native 2.2 report.");
        if (native.AssignmentContext is not null) AssignmentTemplates.Validate(native.AssignmentContext, native.Source.Sha256!);
        var result = JsonFiles.Clone(native);
        result.SchemaVersion = "2.1.0";
        return result;
    }
}
