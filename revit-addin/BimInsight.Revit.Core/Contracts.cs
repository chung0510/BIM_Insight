using System.Text.Json.Serialization;

namespace BimInsight.Revit.Core;

public sealed class Rubric
{
    public string Id { get; set; } = "";
    public string Version { get; set; } = "";
    public string Title { get; set; } = "";
    public string Status { get; set; } = "draft_for_review";
    public string Scope { get; set; } = "Bài thực hành kiến trúc nhà ở hai tầng, Revit 2027.";
    public string Disclaimer { get; set; } = "Tiêu chí và ngưỡng dự thảo cần giảng viên duyệt; không phải quy chuẩn xây dựng.";
    public List<int> AllowedDrawingScales { get; set; } = [20, 25, 50, 100, 200];
    public double LevelElevationToleranceMm { get; set; } = 1;
    public string AdoptedOn { get; set; } = "";
    public string AdoptionBasis { get; set; } = "";
    public string ScoringPolicy { get; set; } = "";
    public List<string> AssignmentBrief { get; set; } = [];
    public List<RubricSource> Sources { get; set; } = [];
    public List<Criterion> Criteria { get; set; } = [];
}

public sealed class RubricSource
{
    public string Id { get; set; } = "";
    public string Title { get; set; } = "";
    public string Publisher { get; set; } = "";
    public string Url { get; set; } = "";
    public string AccessedOn { get; set; } = "";
    public string Supports { get; set; } = "";
    public string Limitation { get; set; } = "";
}

public sealed record ScoringLevel(decimal Fraction, string Description);

public sealed class Criterion
{
    public string Id { get; set; } = "";
    public string Group { get; set; } = "";
    public string Title { get; set; } = "";
    public decimal MaxPoints { get; set; }
    public string Mode { get; set; } = "automatic";
    public string Metric { get; set; } = "";
    public string Comparison { get; set; } = "minimum";
    public double Threshold { get; set; }
    public int MinimumPopulation { get; set; } = 1;
    public string Requirement { get; set; } = "";
    public string Rationale { get; set; } = "";
    public string Limitation { get; set; } = "";
    public List<string> SourceIds { get; set; } = [];
    public List<ScoringLevel> ScoringLevels { get; set; } = [];
}

public sealed record EvidenceRef(string ElementId, string Name, string Kind = "element");

public sealed class Fact
{
    public double? Value { get; set; }
    public int Population { get; set; } = 1;
    public bool Complete { get; set; } = true;
    public string Unit { get; set; } = "count";
    public string Detail { get; set; } = "";
    public List<EvidenceRef> Evidence { get; set; } = [];
}

public sealed class SourceInfo
{
    public string FileName { get; set; } = "";
    public string? Sha256 { get; set; }
    public long SizeBytes { get; set; }
    public string RevitVersion { get; set; } = "";
    public bool IsSaved { get; set; }
    public bool IsModified { get; set; }
    public bool IsFamilyDocument { get; set; }
    public bool VersionMatched { get; set; }
    public string? DocumentVersionGuid { get; set; }
    public int? DocumentSaveNumber { get; set; }
    public string? DiskVersionGuid { get; set; }
    public int? DiskSaveNumber { get; set; }
    public DateTimeOffset ExtractedAt { get; set; } = DateTimeOffset.UtcNow;
    public List<string> Issues { get; set; } = [];
}

public sealed class CriterionResult
{
    public string Id { get; set; } = "";
    public string Group { get; set; } = "";
    public string Title { get; set; } = "";
    public decimal MaxPoints { get; set; }
    public string Mode { get; set; } = "";
    public string Status { get; set; } = "not_assessable";
    public decimal? Points { get; set; }
    public double? Measured { get; set; }
    public string Explanation { get; set; } = "";
    public string Requirement { get; set; } = "";
    public string Rationale { get; set; } = "";
    public string Limitation { get; set; } = "";
    public List<string> SourceIds { get; set; } = [];
    public List<ScoringLevel> ScoringLevels { get; set; } = [];
    public List<EvidenceRef> Evidence { get; set; } = [];
    public string? Reviewer { get; set; }
    public string? ReviewNote { get; set; }
}

public sealed record ManualScore(string CriterionId, decimal Points, string Reviewer, string Note);

public sealed class ReviewReport
{
    public string SchemaVersion { get; set; } = "2.2.0";
    public string Format { get; set; } = "bim_insight_revit_review_v1";
    public string Id { get; set; } = Guid.NewGuid().ToString("N");
    public DateTimeOffset CreatedAt { get; set; } = DateTimeOffset.UtcNow;
    public string RubricId { get; set; } = "";
    public string RubricVersion { get; set; } = "";
    public string RubricStatus { get; set; } = "";
    public string RubricSha256 { get; set; } = "";
    public string Disclaimer { get; set; } = "";
    public string ScoringPolicy { get; set; } = "";
    public List<string> AssignmentBrief { get; set; } = [];
    public List<RubricSource> Sources { get; set; } = [];
    public bool IsOfficial { get; set; }
    public SourceInfo Source { get; set; } = new();
    public AssignmentContext? AssignmentContext { get; set; }
    public Dictionary<string, Fact> Facts { get; set; } = new();
    public ManualEvidence? ManualEvidence { get; set; }
    public List<CriterionResult> Results { get; set; } = [];
    public List<ManualScore> ManualReviewHistory { get; set; } = [];
    [JsonIgnore] private int exportedManualReviews;
    [JsonIgnore] public bool HasUnexportedManualReviews => ManualReviewHistory.Count > exportedManualReviews;
    public void MarkJsonExported() => exportedManualReviews = ManualReviewHistory.Count;
    public decimal AutomaticEarned => Results.Where(x => x.Mode == "automatic").Sum(x => x.Points ?? 0m);
    public decimal AutomaticAssessedMax => Results.Where(x => x.Mode == "automatic" && x.Points.HasValue).Sum(x => x.MaxPoints);
    public decimal AutomaticMax => Results.Where(x => x.Mode == "automatic").Sum(x => x.MaxPoints);
    public string AutomaticSummary => AutomaticAssessedMax == 0m ? "Phần tự động: chưa đánh giá được"
        : $"Điểm trên phần tự động đã đánh giá: {AutomaticEarned:0.##}/{AutomaticAssessedMax:0.##} (tối đa toàn bộ phần tự động: {AutomaticMax:0.##})";
    public decimal? TotalPoints => Results.Count == 65 && Results.All(x => x.Points.HasValue) ? Results.Sum(x => x.Points!.Value) : null;
}
