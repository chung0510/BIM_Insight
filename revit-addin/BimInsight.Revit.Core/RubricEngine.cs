namespace BimInsight.Revit.Core;

public static class RubricEngine
{
    public static void Validate(Rubric rubric)
    {
        if (rubric is null || string.IsNullOrWhiteSpace(rubric.Id) || string.IsNullOrWhiteSpace(rubric.Version)
            || string.IsNullOrWhiteSpace(rubric.Title) || rubric.Status is not ("draft_for_review" or "project_baseline")
            || rubric.Criteria is null || rubric.Criteria.Count != 65)
            throw new ArgumentException("Rubric phải có định danh, phiên bản, trạng thái và đúng 65 tiêu chí.");
        if (rubric.Criteria.Any(x => x is null || string.IsNullOrWhiteSpace(x.Id) || string.IsNullOrWhiteSpace(x.Title)
            || string.IsNullOrWhiteSpace(x.Requirement) || x.MaxPoints <= 0 || x.MaxPoints > 100
            || x.Group is not ("drawing" or "model") || x.Mode is not ("automatic" or "manual")
            || x.MinimumPopulation < 0 || x.MinimumPopulation > 10000000 || x.SourceIds is null || x.ScoringLevels is null)
            || rubric.Criteria.Select(x => x.Id).Distinct(StringComparer.OrdinalIgnoreCase).Count() != 65)
            throw new ArgumentException("Mã tiêu chí phải duy nhất; điểm, nhóm và chế độ phải hợp lệ.");
        if (rubric.Criteria.Count(x => x.Group == "drawing") != 31 || rubric.Criteria.Where(x => x.Group == "drawing").Sum(x => x.MaxPoints) != 60m
            || rubric.Criteria.Count(x => x.Group == "model") != 34 || rubric.Criteria.Where(x => x.Group == "model").Sum(x => x.MaxPoints) != 40m
            || rubric.Criteria.Count(x => x.Mode == "automatic") != 52 || rubric.Criteria.Count(x => x.Mode == "manual") != 13)
            throw new ArgumentException("Cơ cấu bắt buộc: 31 bản vẽ/60 điểm, 34 mô hình/40 điểm, 52 tự động/13 thủ công.");
        if (rubric.Criteria.Where(x => x.Mode == "automatic").Any(x => string.IsNullOrWhiteSpace(x.Metric)
            || x.Comparison is not ("minimum" or "maximum" or "equal") || !double.IsFinite(x.Threshold) || x.Threshold < 0 || x.Threshold > 1e9))
            throw new ArgumentException("Quy tắc tự động cần metric, phép so sánh và ngưỡng hữu hạn hợp lệ.");
        if (rubric.AllowedDrawingScales is null || rubric.AllowedDrawingScales.Count == 0 || rubric.AllowedDrawingScales.Any(x => x is < 1 or > 10000)
            || !double.IsFinite(rubric.LevelElevationToleranceMm) || rubric.LevelElevationToleranceMm < 0 || rubric.LevelElevationToleranceMm > 1000)
            throw new ArgumentException("Tỷ lệ bản vẽ hoặc dung sai phân biệt cao độ không hợp lệ.");
        if (rubric.Status == "project_baseline")
        {
            static bool Date(string text) => DateOnly.TryParseExact(text, "yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.None, out _);
            if (!Date(rubric.AdoptedOn) || string.IsNullOrWhiteSpace(rubric.AdoptionBasis) || string.IsNullOrWhiteSpace(rubric.ScoringPolicy)
                || rubric.AssignmentBrief is null || rubric.AssignmentBrief.Count == 0 || rubric.AssignmentBrief.Any(string.IsNullOrWhiteSpace)
                || rubric.Sources is null || rubric.Sources.Count == 0
                || rubric.Sources.Any(x => x is null || string.IsNullOrWhiteSpace(x.Id) || string.IsNullOrWhiteSpace(x.Title)
                    || string.IsNullOrWhiteSpace(x.Publisher) || string.IsNullOrWhiteSpace(x.Supports) || string.IsNullOrWhiteSpace(x.Limitation)
                    || !Date(x.AccessedOn) || !Uri.TryCreate(x.Url, UriKind.Absolute, out var uri) || uri.Scheme != "https")
                || rubric.Sources.Select(x => x.Id).Distinct(StringComparer.OrdinalIgnoreCase).Count() != rubric.Sources.Count)
                throw new ArgumentException("Bản chốt cần phạm vi, căn cứ thông qua, chính sách điểm và nguồn HTTPS có ngày truy cập.");
            var sourceIds = rubric.Sources.Select(x => x.Id).ToHashSet(StringComparer.Ordinal);
            if (rubric.Criteria.Any(x => string.IsNullOrWhiteSpace(x.Rationale) || string.IsNullOrWhiteSpace(x.Limitation)
                || x.SourceIds.Count == 0 || x.SourceIds.Any(id => !sourceIds.Contains(id))
                || (x.Mode == "automatic" ? x.ScoringLevels.Count != 0
                    : x.ScoringLevels.Count != 3 || !x.ScoringLevels.Select(level => level?.Fraction).SequenceEqual(new decimal?[] { 0m, .5m, 1m })
                        || x.ScoringLevels.Any(level => level is null || string.IsNullOrWhiteSpace(level.Description)))))
                throw new ArgumentException("Mỗi tiêu chí cần căn cứ và giới hạn có nguồn; mục thủ công cần mô tả mức 0/50/100%.");
        }
    }

    public static ReviewReport Evaluate(Rubric rubric, Dictionary<string, Fact> facts, SourceInfo source, string rubricHash)
    {
        Validate(rubric);
        ArgumentNullException.ThrowIfNull(facts);
        ArgumentNullException.ThrowIfNull(source);
        var report = new ReviewReport
        {
            RubricId = rubric.Id, RubricVersion = rubric.Version, RubricStatus = rubric.Status,
            RubricSha256 = rubricHash, Disclaimer = ReviewPolicy.Disclaimer, Source = source,
            ScoringPolicy = ReviewPolicy.ScoringPolicy, AssignmentBrief = [..rubric.AssignmentBrief], Sources = JsonFiles.Clone(rubric.Sources),
            Facts = facts.ToDictionary(x => x.Key, x => new Fact
            {
                Value = x.Value.Value is double v && double.IsFinite(v) ? v : null,
                Population = x.Value.Population, Complete = x.Value.Complete && (x.Value.Value is double n && double.IsFinite(n)),
                Unit = x.Value.Unit, Detail = x.Value.Detail, Evidence = [..x.Value.Evidence]
            })
        };
        var bound = ReviewPolicy.SourceReady(source);
        foreach (var criterion in rubric.Criteria)
        {
            var result = new CriterionResult
            {
                Id = criterion.Id, Group = criterion.Group, Title = criterion.Title, Mode = criterion.Mode,
                MaxPoints = criterion.MaxPoints, Requirement = criterion.Requirement,
                Rationale = criterion.Rationale, Limitation = criterion.Limitation,
                SourceIds = [..criterion.SourceIds], ScoringLevels = [..criterion.ScoringLevels]
            };
            report.Results.Add(result);
            if (criterion.Mode == "manual")
            {
                if (report.Facts.TryGetValue(criterion.Metric, out var context)) result.Evidence = [..context.Evidence];
                result.Status = "manual_pending";
                result.Explanation = "Rà soát theo ủy quyền dựa trên minh chứng và mốc 0/50/100%; chưa có đủ căn cứ để chấm mục này.";
                continue;
            }
            if (!bound)
            {
                result.Explanation = "Nguồn chưa được gắn với RVT đã lưu của Revit 2027. Lưu mô hình và chạy lại; không tự gán 0 điểm.";
                continue;
            }
            if (!report.Facts.TryGetValue(criterion.Metric, out var fact) || !fact.Complete || !fact.Value.HasValue || fact.Population < criterion.MinimumPopulation)
            {
                result.Evidence = fact is null ? [] : [..fact.Evidence];
                result.Explanation = fact is null
                    ? "Không có dữ kiện cho tiêu chí này. Cần trích xuất lại đúng mô hình nguồn."
                    : facts[criterion.Metric].Complete && !fact.Value.HasValue
                        ? "Có dữ kiện nhưng chưa có số đo hợp lệ để chấm. Cần kiểm tra đối tượng trong mô hình."
                    : !fact.Complete ? "Quần thể chưa được đọc đầy đủ. Kiểm tra lỗi nguồn và trích xuất lại trước khi chấm."
                    : $"Quần thể hiện có {fact.Population} đối tượng; cần ít nhất {criterion.MinimumPopulation} để đánh giá tiêu chí này. Bổ sung đối tượng theo đề rồi kiểm tra lại; chưa tự quy thành đạt hoặc 0 điểm.";
                continue;
            }
            result.Measured = fact.Value.Value;
            result.Evidence = [..fact.Evidence];
            var pass = criterion.Comparison switch
            {
                "minimum" => fact.Value >= criterion.Threshold,
                "maximum" => fact.Value <= criterion.Threshold,
                "equal" => fact.Value == criterion.Threshold,
                _ => false
            };
            result.Status = pass ? "passed" : "failed";
            result.Points = pass ? criterion.MaxPoints : 0m;
            result.Explanation = $"Giá trị đo: {fact.Value.Value.ToString(System.Globalization.CultureInfo.InvariantCulture)} {fact.Unit}. {fact.Detail}";
        }
        return report;
    }

    public static void ApplyManualScores(ReviewReport report, IReadOnlyList<ManualScore> scores)
    {
        if (scores is null || scores.Count is < 1 or > 13 || scores.Select(x => x.CriterionId).Distinct().Count() != scores.Count)
            throw new ArgumentException("Danh sách điểm thủ công không hợp lệ.");
        var targets = report.Results.ToDictionary(x => x.Id);
        foreach (var score in scores)
        {
            if (!targets.TryGetValue(score.CriterionId, out var result) || result.Mode != "manual" || score.Points < 0 || score.Points > result.MaxPoints
                || (result.ScoringLevels.Count > 0 && !result.ScoringLevels.Any(level => score.Points == level.Fraction * result.MaxPoints))
                || string.IsNullOrWhiteSpace(score.Reviewer) || score.Reviewer.Length > 120 || string.IsNullOrWhiteSpace(score.Note) || score.Note.Length > 2000)
                throw new ArgumentException("Chỉ nhập điểm thủ công đúng giới hạn, có người rà soát và căn cứ.");
        }
        foreach (var score in scores)
        {
            var result = targets[score.CriterionId];
            result.Status = "manual_reviewed";
            result.Points = score.Points;
            result.Reviewer = score.Reviewer.Trim();
            result.ReviewNote = score.Note.Trim();
            result.Explanation = "Đã rà soát theo ủy quyền, có người đánh giá và căn cứ. Áp dụng cho tự kiểm cá nhân; kết quả của lớp được lưu riêng.";
            report.ManualReviewHistory.Add(score);
        }
        report.IsOfficial = false;
    }
}
