using BimInsight.Revit.Core;

var checks = 0;
void Check(bool condition, string message)
{
    if (!condition) throw new InvalidOperationException(message);
    checks++;
}
void Reject(Action action, string message)
{
    try { action(); } catch (ArgumentException) { checks++; return; }
    throw new InvalidOperationException(message);
}
Rubric TestRubric() => new()
{
    Id = "test-65", Version = "1", Title = "Synthetic contract tests", Status = "draft_for_review",
    Criteria = Enumerable.Range(1, 65).Select(i => new Criterion
    {
        Id = (i <= 31 ? "D" + i.ToString("00") : "M" + (i - 31).ToString("00")),
        Group = i <= 31 ? "drawing" : "model", Title = "Test criterion " + i,
        MaxPoints = i <= 30 ? 2m : i == 31 ? 0m : i <= 63 ? 1m : 4m,
        Mode = i <= 24 || i is >= 32 and <= 59 ? "automatic" : "manual",
        Metric = "present", Comparison = "minimum", Threshold = 1,
        Requirement = "An explicitly configured test requirement."
    }).ToList()
};
// The fixture totals 60/40 without making a zero-point criterion valid.
var rubric = TestRubric();
rubric.Criteria[0].MaxPoints = 1m;
rubric.Criteria[30].MaxPoints = 1m;
var facts = new Dictionary<string, Fact> { ["present"] = new() { Value = 2, Population = 2, Evidence = [new("123", "Example")] } };
var source = new SourceInfo { FileName = "test.rvt", Sha256 = new string('a',64), RevitVersion = "2027", IsSaved = true, VersionMatched = true };

RubricEngine.Validate(rubric);
var report = RubricEngine.Evaluate(rubric, facts, source, "test-hash");
Check(report.Results.Count == 65, "All 65 criteria must be represented.");
Check(report.Results.Count(x => x.Status == "passed") == 52, "Exactly 52 automatic checks must run.");
Check(report.Results.Count(x => x.Status == "manual_pending") == 13, "Exactly 13 checks must await a reviewer.");
Check(report.TotalPoints is null, "Do not publish a total before manual grading.");
Check(!report.IsOfficial, "A local report cannot be an official grade.");
Check(report.Results[0].Evidence.Single().ElementId == "123", "Evidence must survive evaluation.");
Check(ReviewPolicy.SourceReady(source), "A saved matching source can be exported for app import.");
Check(HtmlReports.StatusLabel("manual_pending") == "Chưa đủ minh chứng", "Manual items must not wait for an instructor.");
Check(report.Disclaimer.Contains("ủy quyền") && report.ScoringPolicy.Contains("ủy quyền"), "Current review authority overlays the unchanged rubric.");

var missing = RubricEngine.Evaluate(rubric, new(), source, "test-hash");
Check(missing.Results[0].Explanation.Contains("Không có dữ kiện"), "Missing facts need a distinct actionable explanation.");
Check(missing.Results.Count(x => x.Status == "not_assessable") == 52, "Missing facts must not become zero or pass.");
Check(missing.Results.Where(x => x.Mode == "automatic").All(x => x.Points is null), "Unknown points must stay null.");
Check(missing.AutomaticSummary.Contains("chưa đánh giá") && !missing.AutomaticSummary.Contains("0/"), "Unassessed data must not be presented as a scored zero.");
facts["present"] = new() { Value = double.NaN, Population = 1 };
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Explanation.Contains("chưa có số đo hợp lệ"),
    "A completed population with an invalid measurement needs its distinct explanation.");
facts["present"] = new() { Value = null, Population = 1, Complete = true };
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Explanation.Contains("chưa có số đo hợp lệ"),
    "Normalization must not hide an absent measurement behind an incomplete-population explanation.");
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Status == "not_assessable", "Non-finite facts are invalid.");
facts["present"] = new() { Value = 0, Population = 0 };
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Status == "not_assessable", "An empty population must not pass an all-elements check.");
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Explanation.Contains("0")
    && RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Explanation.Contains("1"),
    "A verified empty population must state its observed count and minimum, not pretend extraction failed.");
facts["present"] = new() { Value = 0, Population = 0, Complete = false };
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Explanation.Contains("chưa được đọc đầy đủ"),
    "Incomplete extraction must not be described as verified object absence.");
facts["present"] = new() { Value = 0, Population = 1 };
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results[0].Status == "failed", "A verified failure must be distinguished from unknown.");
source.IsModified = true;
Check(!ReviewPolicy.SourceReady(source), "Do not export an importable JSON bound to an older disk snapshot.");
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results.Count(x => x.Status == "not_assessable") == 52, "Unsaved edits cannot be bound to the saved file hash.");
source.IsModified = false;
source.VersionMatched = false;
Check(RubricEngine.Evaluate(rubric, facts, source, "test-hash").Results.Count(x => x.Status == "not_assessable") == 52, "A different on-disk Revit version must not receive points.");
source.VersionMatched = true;

var bad = TestRubric();
Reject(() => RubricEngine.Validate(bad), "Zero-point rubric must be rejected.");
bad = JsonFiles.Clone(rubric); bad.Criteria[1].Id = bad.Criteria[0].Id;
Reject(() => RubricEngine.Validate(bad), "Duplicate criterion IDs must be rejected.");
bad = JsonFiles.Clone(rubric); bad.Criteria[0].MaxPoints += 1m;
Reject(() => RubricEngine.Validate(bad), "Changing 60/40 totals must be rejected.");
bad = JsonFiles.Clone(rubric); bad.Criteria[0].Mode = "manual";
Reject(() => RubricEngine.Validate(bad), "Changing the 52/13 split must be rejected.");
bad = JsonFiles.Clone(rubric); bad.Criteria[0].Threshold = double.PositiveInfinity;
Reject(() => RubricEngine.Validate(bad), "Non-finite thresholds must be rejected.");
bad = JsonFiles.Clone(rubric); bad.Status = "teacher_approved";
Reject(() => RubricEngine.Validate(bad), "This draft deliverable cannot export teacher approval.");

var review = RubricEngine.Evaluate(rubric, new() { ["present"] = new() { Value = 2, Population = 2 } }, source, "test-hash");
var manual = rubric.Criteria.Where(x => x.Mode == "manual").Select(x => new ManualScore(x.Id, x.MaxPoints, "Local reviewer", "Evidence reviewed.")).ToList();
RubricEngine.ApplyManualScores(review, manual);
Check(review.HasUnexportedManualReviews, "Manual edits must remain marked as unexported.");
Check(review.TotalPoints == 100m, "A fully reviewed local result must sum to its configured 100 points.");
Check(!review.IsOfficial, "Manual local inputs still do not establish official approval.");
Reject(() => RubricEngine.ApplyManualScores(review, [new(rubric.Criteria[0].Id, 1m, "Reviewer", "Attempt")]), "Manual input must not overwrite an automatic result.");
Reject(() => RubricEngine.ApplyManualScores(review, [manual[0] with { Points = 100m }]), "Manual scores must respect criterion bounds.");

var directory = Path.Combine(Path.GetTempPath(), "bim-insight-core-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(directory);
try
{
    var file = Path.Combine(directory, "report.json");
    JsonFiles.WriteNew(file, review);
    Check(!review.HasUnexportedManualReviews, "Successful JSON export acknowledges persisted edits.");
    var loaded = JsonFiles.Read<ReviewReport>(file);
    Check(loaded.Results.Count == 65 && loaded.TotalPoints == 100m, "JSON export must round-trip the full report.");
    Check(!loaded.HasUnexportedManualReviews, "A loaded saved report is not an unsaved edit.");
    try { JsonFiles.WriteNew(file, missing); throw new Exception("Existing report was overwritten."); }
    catch (IOException) { checks++; }
    Check(JsonFiles.Read<ReviewReport>(file).TotalPoints == 100m, "A failed overwrite must preserve the existing report.");
    RubricEngine.ApplyManualScores(review, [manual[0] with { Points = 0m }]);
    try { JsonFiles.WriteNew(file, review); } catch (IOException) { }
    Check(review.HasUnexportedManualReviews, "Failed export must not discard dirty review state.");
}
finally { Directory.Delete(directory, true); }
var profilePath = Path.Combine("revit-addin", "rubric", "bim-insight-arch-65-draft-v1.json");
Check(File.Exists(profilePath), "The real 65-criterion draft profile is required.");
var profile = JsonFiles.Read<Rubric>(profilePath);
var loadedRubric = JsonFiles.ReadRubric(profilePath);
Check(loadedRubric.Sha256 == Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(profilePath))), "Rubric hash must describe exactly the parsed bytes.");
Reject(() => MeasuredValue.Finite(double.NaN), "Unavailable physical measurement must propagate as unknown.");
Reject(() => MeasuredValue.Finite(double.PositiveInfinity), "Infinite measurement must not be a scored failure.");
Reject(() => MeasuredValue.Flag(null), "A missing Building Story flag must not silently count as false.");
Check(MeasuredValue.Flag(1) && !MeasuredValue.Flag(0) && MeasuredValue.Finite(0) == 0, "Valid zero differs from an unavailable measurement.");
RubricEngine.Validate(profile);
Check(profile.Status == "draft_for_review", "The new rubric must not impersonate expert approval.");
Check(profile.Criteria.Where(x => x.Mode == "automatic").Sum(x => x.MaxPoints) == 76.5m, "The proposed automatic part must total 76.5 points.");
Check(profile.Criteria.Where(x => x.Mode == "manual").Sum(x => x.MaxPoints) == 23.5m, "The proposed manual part must total 23.5 points.");
review.Source.FileName = "<script>alert('source')</script>.rvt";
review.Results[0].Explanation = "<img src=x onerror=alert(1)>";
var html = HtmlReports.Render(review);
Check(!html.Contains("<script>") && !html.Contains("<img src=x"), "HTML reports must escape model/reviewer content.");
Check(html.Contains("&lt;script&gt;") && System.Net.WebUtility.HtmlDecode(html).Contains("DỰ THẢO"), "HTML must preserve escaped evidence and the draft warning.");
var baselinePath = Path.Combine("revit-addin", "rubric", "bim-insight-arch-65-v1.json");
var baseline = JsonFiles.ReadRubric(baselinePath).Rubric;
Check(baseline.Status == "project_baseline", "The adopted rubric must load without impersonating teacher approval.");
var baselineFacts = baseline.Criteria.Where(x => x.Mode == "automatic").ToDictionary(x => x.Metric,
    x => new Fact { Value = x.Threshold, Population = 1, Evidence = [new("123", "Local test evidence")] });
var baselineReport = RubricEngine.Evaluate(baseline,baselineFacts,source,JsonFiles.ReadRubric(baselinePath).Sha256);
Check(baselineReport.Results.Count(x => x.Status == "passed") == 52 && !baselineReport.IsOfficial, "Baseline conditions award points only as a local review.");
Check(baselineReport.Sources.Count == 25 && baselineReport.AssignmentBrief.SequenceEqual(baseline.AssignmentBrief), "The report must carry its scope and bibliography.");
Check(baselineReport.Results.All(x => x.SourceIds.Count > 0 && x.Rationale.Length > 0 && x.Limitation.Length > 0), "All 65 results retain the criterion basis and limits.");
bad = JsonFiles.Clone(baseline); bad.Criteria[0].SourceIds = ["missing-source"];
Reject(() => RubricEngine.Validate(bad), "A baseline must reject a broken source reference.");
bad = JsonFiles.Clone(baseline); bad.Criteria[0].Rationale = "";
Reject(() => RubricEngine.Validate(bad), "An unsupported baseline criterion must be rejected.");
bad = JsonFiles.Clone(baseline); bad.Sources[0].Url = "javascript:alert(1)";
Reject(() => RubricEngine.Validate(bad), "Source links must not become executable content.");
bad = JsonFiles.Clone(baseline); bad.AdoptionBasis = "";
Reject(() => RubricEngine.Validate(bad), "Adopting a baseline must preserve the recorded decision basis.");
bad = JsonFiles.Clone(baseline); bad.Criteria.First(x => x.Mode == "manual").ScoringLevels = [];
Reject(() => RubricEngine.Validate(bad), "Manual baseline criteria need observable scoring levels.");
bad = JsonFiles.Clone(baseline); bad.Criteria.First(x => x.Mode == "manual").ScoringLevels[1] = new(.75m,"Unexpected fraction");
Reject(() => RubricEngine.Validate(bad), "The finalized three-level policy must be consistent.");
baselineFacts["views.elevations"].Value = 3;
Check(RubricEngine.Evaluate(baseline,baselineFacts,source,"test").Results.Single(x => x.Id == "D03").Points == 0m, "Three elevation views do not meet the four-view brief.");
baselineFacts["views.elevations"].Complete = false;
Check(RubricEngine.Evaluate(baseline,baselineFacts,source,"test").Results.Single(x => x.Id == "D03").Points is null, "Incomplete view data differs from a verified failure.");
baselineFacts["levels.count"].Value = 3;
Check(RubricEngine.Evaluate(baseline,baselineFacts,source,"test").Results.Single(x => x.Id == "M03").Points == 1m, "Ground/first/roof levels meet this two-storey brief.");
Check(baseline.AllowedDrawingScales.Contains(5) && baseline.AllowedDrawingScales.Contains(10), "Architectural details may use the finalized 1:5 and 1:10 scales.");
var modelManual = baselineReport.Results.Single(x => x.Id == "M29");
RubricEngine.ApplyManualScores(baselineReport,[new("M29",.75m,"Local reviewer","Two physical storeys; one functional issue at view 123.")]);
Check(modelManual.Points == .75m && !baselineReport.IsOfficial, "Half-credit on a 1.5 point criterion must preserve its local status.");
var beforeReviews = baselineReport.ManualReviewHistory.Count;
Reject(() => RubricEngine.ApplyManualScores(baselineReport,[new("D25",2m,"Local reviewer","Layout checked."),new("M29",.5m,"Local reviewer","Off-grid score.")]), "Off-level scores must be rejected atomically.");
Check(baselineReport.ManualReviewHistory.Count == beforeReviews && baselineReport.Results.Single(x => x.Id == "D25").Points is null, "A bad batch must not change any manual score.");
var baselineHtml = HtmlReports.Render(baselineReport);
var baselineText = System.Net.WebUtility.HtmlDecode(baselineHtml);
Check(baselineText.Contains("BỘ TIÊU CHÍ ĐÃ CHỐT") && !baselineText.Contains("DỰ THẢO CHỜ DUYỆT"), "The baseline must not be presented as a pending draft.");
Check(baselineHtml.Contains("cmu.edu") && baselineText.Contains("Mức 0,75 điểm") && baselineText.Contains("Giới hạn:"), "Export must carry usable source links, exact scoring levels and limits.");
var restored = JsonFiles.Clone(baselineReport);
Check(restored.RubricStatus == "project_baseline" && restored.Results.Single(x => x.Id == "M29").ScoringLevels.Count == 3 && restored.Sources.Count == 25, "Provenance and score descriptors survive JSON round trips.");
baselineReport.Sources[0].Title = "<script>source</script>";
baselineReport.Sources[0].Url = "javascript:alert(1)";
Check(!HtmlReports.Render(baselineReport).Contains("href=\"javascript:") && !HtmlReports.Render(baselineReport).Contains("<script>"), "Even a separately edited report cannot render executable source markup.");
var evidenceJson = System.Text.Json.Nodes.JsonNode.Parse(System.Text.Json.JsonSerializer.Serialize(baselineReport, JsonFiles.Options))!;
var bounded = ManualEvidenceSection.Capture<int>([1, 2, 3], value => new() { ["element_id"] = value.ToString() }, 2);
Check(bounded.PopulationCount == 3 && bounded.ScannedCount == 2 && bounded.CapturedCount == 2 && bounded.OmittedCount == 1 && !bounded.Complete,
    "A sample cap must not claim the whole population was inspected.");
var partial = ManualEvidenceSection.Capture<int>([1, 2, 3], value => value == 2 ? throw new IOException("private source text") : new() { ["element_id"] = value.ToString() });
Check(partial.ScannedCount == 3 && partial.ReadErrorCount == 1 && partial.OmittedCount == 1 && !partial.Complete,
    "A failed object read must remain an explicit omission rather than a complete empty result.");
Check(partial.Errors.SequenceEqual(["IOException"]), "Evidence errors must not leak paths or project text from exception messages.");
var completeEvidence = ManualEvidenceSection.Capture<int>([1], value => new() { ["element_id"] = value.ToString() });
Check(completeEvidence.Complete && completeEvidence.OmittedCount == 0, "A successful full small population may be marked complete.");
evidenceJson["manual_evidence"] = System.Text.Json.Nodes.JsonNode.Parse("""
{"schema":"bim_insight_revit65_manual_evidence_v1","identity":{"physical_unique_id_sha256":"test-signature"},"criterion_sections":{"M31":["doors"]},"sections":{"doors":{"population_count":3,"scanned_count":2,"sample_limit":2,"read_error_count":0,"complete":false,"samples":[{"element_id":"101","width_mm":900},{"element_id":"102","width_mm":800}]}},"limitations":["Bounded evidence requires visual review."]}
""");
var evidenceReport = System.Text.Json.JsonSerializer.Deserialize<ReviewReport>(evidenceJson.ToJsonString(), JsonFiles.Options)!;
var evidenceRoundTrip = System.Text.Json.Nodes.JsonNode.Parse(System.Text.Json.JsonSerializer.Serialize(evidenceReport, JsonFiles.Options))!;
Check(evidenceRoundTrip["manual_evidence"]?["sections"]?["doors"]?["omitted_count"]?.GetValue<int>() == 1,
    "Bounded native evidence must survive report import and explicitly count omitted objects.");
Check(evidenceReport.Results.Count(x => x.Mode == "manual" && x.Points is null) == 12,
    "Structured evidence must not award or replace manual scores.");
var templateFile = Path.Combine("revit-addin", "template", "bim-insight-two-story-v1.json");
var (template, templateHash) = AssignmentTemplates.Read(templateFile);
var selectedLevels = new List<AssignmentLevel> { new("101", 0), new("102", 3), new("103", 6), new("104", 9) };
var context = AssignmentTemplates.Bind(template, templateHash, ["101", "102"], "103", selectedLevels, source.Sha256!);
Check(context.Present && context.SourceSha256 == source.Sha256 && context.TemplateSha256 == templateHash, "Template context must bind its selected levels to exactly this saved source hash.");
Check(context.BuildingStoryLevelIds.SequenceEqual(["101", "102"]) && context.RoofLevelId == "103", "The explicitly selected level roles must survive binding.");
Reject(() => AssignmentTemplates.Bind(template, templateHash, ["101", "101"], "103", selectedLevels, source.Sha256!), "The same level cannot represent two storeys.");
Reject(() => AssignmentTemplates.Bind(template, templateHash, ["101", "102"], "102", selectedLevels, source.Sha256!), "The roof cannot double as a storey.");
Reject(() => AssignmentTemplates.Bind(template, templateHash, ["101", "missing"], "103", selectedLevels, source.Sha256!), "A marker cannot refer to a nonexistent level.");
Reject(() => AssignmentTemplates.Bind(template, templateHash, ["102", "103"], "101", selectedLevels, source.Sha256!), "The roof must be above the two selected storeys.");
Reject(() => AssignmentTemplates.Bind(template, templateHash, ["101", "102"], "103", selectedLevels, "stale"), "An assignment context requires a source SHA256.");
var absentTemplate = AssignmentTemplates.Missing(template, templateHash, source.Sha256!);
Check(!absentTemplate.Present && absentTemplate.BuildingStoryLevelIds.Count == 0 && absentTemplate.SourceSha256 == source.Sha256, "Legacy projects must record an absent marker without assigning floor roles.");
baselineReport.AssignmentContext = context;
var canonical = System.Text.Json.JsonSerializer.Serialize(baselineReport, JsonFiles.Options);
var planReport = PlanExchange.Export21(baselineReport);
Check(planReport.SchemaVersion == "2.1.0" && baselineReport.SchemaVersion == "2.2.0", "A plan export must leave the canonical native schema unchanged.");
Check(planReport.Results.Count == 65 && planReport.Source.Sha256 == source.Sha256 && planReport.AssignmentContext?.SourceSha256 == source.Sha256, "Plan exchange must preserve all 65 rows and source/template binding.");
planReport.SchemaVersion = "2.2.0";
Check(System.Text.Json.JsonSerializer.Serialize(planReport, JsonFiles.Options) == canonical, "The 2.1 exchange must be lossless apart from its explicit version.");
planReport.Results[0].Explanation = "Changed exported copy";
Check(baselineReport.Results[0].Explanation != "Changed exported copy", "Plan export cannot mutate the raw native report.");
var staleTemplate = JsonFiles.Clone(baselineReport); staleTemplate.AssignmentContext!.SourceSha256 = new string('b',64);
Reject(() => PlanExchange.Export21(staleTemplate), "A stale marker/source binding cannot be exported as plan-compatible.");
Console.WriteLine($"PASS: {checks} core checks (synthetic facts; not Revit runtime verification).");
