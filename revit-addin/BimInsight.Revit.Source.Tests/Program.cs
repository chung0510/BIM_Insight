using System.Security.Cryptography;
using System.Text.Json;
using Autodesk.Revit.DB;
using BimInsight.Revit.Core;
using BimInsight.Revit2027;

var workspace = Directory.GetCurrentDirectory();
var run = Path.Combine(workspace, ".local", "revit65-original-source-20261214", "source-tests", Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(run);
var (rubric, rubricHash) = JsonFiles.ReadRubric(Path.Combine(workspace, "revit-addin/rubric/bim-insight-arch-65-v1.json"));
var outcomes = new List<object>();
var failed = 0;
string Hash(string path) { using var stream = File.OpenRead(path); return Convert.ToHexStringLower(SHA256.HashData(stream)); }
void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
void Run(string name, Action<Document, string> action)
{
    var directory = Path.Combine(run, name); Directory.CreateDirectory(directory);
    var original = Path.Combine(directory, "Project1.rvt"); File.WriteAllText(original, "test-owned original RVT bytes");
    var doc = new Document(original);
    ReviewCommand.SaveAsCalls = 0; Extractor.Calls = 0; ManualEvidenceExtractor.DuringRead = null;
    try { action(doc, directory); outcomes.Add(new { name, status = "passed" }); Console.WriteLine("PASS " + name); }
    catch (Exception error) { failed++; outcomes.Add(new { name, status = "failed", error = error.Message }); Console.WriteLine("FAIL " + name + ": " + error.Message); }
}
bool Rejected(Action action) { try { action(); return false; } catch (IOException) { return true; } }

Run("saved_original_exports_matching_JSON", (doc, directory) =>
{
    var original = doc.PathName; var digest = Hash(original);
    var session = ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"));
    Require(session.SourcePath == original && doc.PathName == original, "The opened RVT path must remain the original.");
    Require(!session.SnapshotCreated && ReviewCommand.SaveAsCalls == 0, "Self-review must not SaveAs a replacement source.");
    var exported = JsonFiles.Read<ReviewReport>(session.JsonPath);
    Require(exported.Source.FileName == "Project1.rvt" && exported.Source.Sha256 == digest && Hash(original) == digest, "JSON must bind the exact selected original RVT bytes.");
    Require(exported.Results.Count == 65 && exported.Results.Count(r => r.Mode == "manual") == 13, "The 65-criterion contract must survive.");
    Require(!Directory.EnumerateFiles(session.DirectoryPath, "*.rvt").Any(), "The result folder must not contain a hidden replacement RVT.");
});
Run("unsaved_changes_require_explicit_save_to_original", (doc, directory) =>
{
    doc.IsModified = true; var original = doc.PathName; var digest = Hash(original);
    Require(Rejected(() => ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"))), "Modified input must require saving the same RVT, not auto-create a replacement.");
    Require(doc.PathName == original && Hash(original) == digest && ReviewCommand.SaveAsCalls == 0, "Rejecting unsaved edits must not change source or write a snapshot.");
});
Run("version_mismatch_does_not_create_snapshot", (doc, directory) =>
{
    doc.VersionMatched = false; var original = doc.PathName;
    Require(Rejected(() => ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"))), "A version mismatch must ask for an explicit save/recheck on the original.");
    Require(doc.PathName == original && ReviewCommand.SaveAsCalls == 0, "A version mismatch must never change the selected source.");
});
Run("metadata_error_does_not_change_source", (doc, directory) =>
{
    doc.MetadataUnavailable = true; var original = doc.PathName;
    Require(Rejected(() => ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"))), "Uncertain metadata must not cause an automatic SaveAs.");
    Require(doc.PathName == original && ReviewCommand.SaveAsCalls == 0, "Metadata uncertainty must preserve original path.");
});
Run("new_unsaved_document_requires_user_selected_path", (doc, directory) =>
{
    doc.PathName = "";
    Require(Rejected(() => ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"))), "A never-saved document needs a user-selected RVT path before JSON export.");
    Require(ReviewCommand.SaveAsCalls == 0, "The self-review command must not choose another RVT for the user.");
});
Run("source_change_during_manual_evidence_stops_JSON", (doc, directory) =>
{
    ManualEvidenceExtractor.DuringRead = d => File.AppendAllText(d.PathName, "external concurrent save");
    var reports = Path.Combine(directory, "reports");
    Require(Rejected(() => ReviewSession.Capture(doc, rubric, rubricHash, reports)), "A source changed after extraction must not produce an importable stale-hash JSON.");
    Require(!Directory.Exists(reports) || !Directory.EnumerateFiles(reports, "*.json", SearchOption.AllDirectories).Any(), "No stale JSON may be published.");
});
Run("document_modified_during_manual_evidence_stops_JSON", (doc, directory) =>
{
    ManualEvidenceExtractor.DuringRead = d => d.IsModified = true;
    Require(Rejected(() => ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"))), "New unsaved edits after extraction must stop export.");
});
Run("explicit_user_save_allows_same_path_capture", (doc, directory) =>
{
    var original = doc.PathName; doc.IsModified = true;
    File.AppendAllText(original, "\nexplicit user save"); doc.IsModified = false;
    var session = ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"));
    Require(session.SourcePath == original && session.Report.Source.Sha256 == Hash(original) && ReviewCommand.SaveAsCalls == 0, "After user save, JSON must bind the same RVT path and its new bytes.");
});

Run("export_after_another_save_requires_new_capture", (doc, directory) =>
{
    var session = ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"));
    File.AppendAllText(doc.PathName, "\nlater user save");
    Require(Rejected(() => session.VerifySource(doc)), "An older report must not be re-exported against newly saved RVT bytes.");
});
Run("export_after_unsaved_edits_requires_new_capture", (doc, directory) =>
{
    var session = ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"));
    doc.IsModified = true;
    Require(Rejected(() => session.VerifySource(doc)), "Export must check the live document, not only the saved report flags.");
});
Run("export_from_another_opened_path_is_rejected", (doc, directory) =>
{
    var session = ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(directory, "reports"));
    var another = Path.Combine(directory, "Another.rvt"); File.Copy(doc.PathName, another); doc.PathName = another;
    Require(Rejected(() => session.VerifySource(doc)), "Changing the document path after capture must not silently change the report source.");
});

var result = new { status = failed == 0 ? "passed" : "failed", tests = outcomes.Count, failed, verification = "Production ReviewSession with real file hashes/JSON and Autodesk boundary doubles; not a native Revit run.", run, cases = outcomes };
File.WriteAllText(Path.Combine(run, "result.json"), JsonSerializer.Serialize(result, new JsonSerializerOptions { WriteIndented = true }));
Console.WriteLine(JsonSerializer.Serialize(result));
Environment.ExitCode = failed == 0 ? 0 : 1;
