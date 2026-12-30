using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.ExtensibleStorage;
using BimInsight.Revit.Core;

namespace BimInsight.Revit2027;

public static class AssignmentMarker
{
    sealed class Marker
    {
        public string TemplateId { get; set; } = "";
        public string TemplateVersion { get; set; } = "";
        public string TemplateSha256 { get; set; } = "";
        public List<string> BuildingStoryLevelIds { get; set; } = [];
        public string RoofLevelId { get; set; } = "";
    }
    public static string TemplatePath => Path.Combine(Path.GetDirectoryName(typeof(AssignmentMarker).Assembly.Location)!, "assignment-template.json");
    static readonly Guid Guid = System.Guid.Parse(AssignmentTemplates.MarkerGuid);
    public static List<AssignmentLevel> Levels(Document doc) => new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>()
        .Select(level => new AssignmentLevel(level.Id.Value.ToString(), level.Elevation)).ToList();

    public static AssignmentContext Read(Document doc, SourceInfo source)
    {
        var (template, hash) = AssignmentTemplates.Read(TemplatePath);
        var context = AssignmentTemplates.Missing(template, hash, source.Sha256!);
        var schema = Schema.Lookup(Guid);
        if (schema is null) return context;
        try
        {
            var entity = doc.ProjectInformation.GetEntity(schema);
            if (!entity.IsValid()) return context;
            var marker = JsonSerializer.Deserialize<Marker>(entity.Get<string>(schema.GetField("Assignment")), JsonFiles.Options)
                ?? throw new ArgumentException("Empty assignment marker.");
            context.Present = true; context.TemplateId = marker.TemplateId; context.TemplateVersion = marker.TemplateVersion;
            context.TemplateSha256 = marker.TemplateSha256; context.BuildingStoryLevelIds = marker.BuildingStoryLevelIds; context.RoofLevelId = marker.RoofLevelId;
            AssignmentTemplates.Validate(context, source.Sha256!);
            if (hash != marker.TemplateSha256) throw new ArgumentException("Template definition changed.");
            // Deleted levels remain explicit evidence of the student's mistake, never silently reassigned.
            var ids = Levels(doc).Select(level => level.Id).ToHashSet();
            if (context.BuildingStoryLevelIds.Append(context.RoofLevelId!).Any(id => !ids.Contains(id)))
                source.Issues.Add("assignment_template_referenced_level_missing: Một Level đã chọn trong template không còn trong mô hình.");
            return context;
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            source.Issues.Add("assignment_template_marker_invalid: " + error.GetType().Name);
            return AssignmentTemplates.Missing(template, hash, source.Sha256!);
        }
    }

    public static void PrepareWorkingCopy(Document doc, string target, IReadOnlyList<string> storyIds, string roofId)
    {
        if (doc.IsFamilyDocument || doc.Application.VersionNumber != "2027") throw new ArgumentException("A Revit 2027 project is required.");
        var (template, hash) = AssignmentTemplates.Read(TemplatePath);
        _ = AssignmentTemplates.Bind(template, hash, storyIds, roofId, Levels(doc), new string('0', 64));
        target = Path.GetFullPath(target);
        if (!Path.GetExtension(target).Equals(".rvt", StringComparison.OrdinalIgnoreCase) || File.Exists(target)
            || (!string.IsNullOrEmpty(doc.PathName) && Path.GetFullPath(doc.PathName).Equals(target, StringComparison.OrdinalIgnoreCase)))
            throw new ArgumentException("Select a new RVT working-copy path; existing source files are preserved.");
        var originalPath = doc.PathName;
        string? originalHash = null;
        // Revit retains a write handle while the source document is open.
        if (File.Exists(originalPath)) { using var original = new FileStream(originalPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite); originalHash = Convert.ToHexStringLower(SHA256.HashData(original)); }
        ReviewCommand.SaveSnapshot(doc, target);
        var schema = Schema.Lookup(Guid);
        if (schema is null)
        {
            var builder = new SchemaBuilder(Guid);
            builder.SetSchemaName("BIMInsightAssignmentTemplateV1");
            builder.SetReadAccessLevel(AccessLevel.Public); builder.SetWriteAccessLevel(AccessLevel.Public);
            builder.AddSimpleField("Assignment", typeof(string));
            schema = builder.Finish();
        }
        var marker = new Marker { TemplateId = template.TemplateId, TemplateVersion = template.TemplateVersion, TemplateSha256 = hash,
            BuildingStoryLevelIds = [.. storyIds], RoofLevelId = roofId };
        using (var transaction = new Transaction(doc, "BIM Insight — assign template roles on working copy"))
        {
            transaction.Start();
            var entity = new Entity(schema);
            entity.Set(schema.GetField("Assignment"), JsonSerializer.Serialize(marker, JsonFiles.Options));
            doc.ProjectInformation.SetEntity(entity);
            if (transaction.Commit() != TransactionStatus.Committed) throw new IOException("Template marker transaction was not committed.");
        }
        doc.Save();
        if (originalHash is not null)
        {
            using var original = new FileStream(originalPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
            if (Convert.ToHexStringLower(SHA256.HashData(original)) != originalHash) throw new IOException("Original source integrity check failed.");
        }
    }
}
