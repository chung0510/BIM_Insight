using System.IO;
using System.Security.Cryptography;
using System.Text.Json;
using System.Windows.Media.Imaging;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Events;
using BimInsight.Revit.Core;
using BimInsight.Revit2027;

namespace BimInsight.Revit.Corpus;

/// <summary>Research-only, config-driven application; never registered by the production installer.</summary>
public sealed class Application : IExternalApplication
{
    BatchConfig config = null!;
    ExternalEvent? externalEvent;
    int index;
    string sentinel = "";
    static string Hash(string path)
    {
        using var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
        return Convert.ToHexStringLower(SHA256.HashData(stream));
    }
    static void Assert(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
    static void WriteProgress(string path, object data)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        var temporary = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        File.WriteAllText(temporary, JsonSerializer.Serialize(data, JsonFiles.Options));
        File.Move(temporary, path, true);
    }
    void Event(object value) => File.AppendAllText(Path.Combine(config.ProgressRoot, "events-" + config.TaskId + ".jsonl"), JsonSerializer.Serialize(value) + "\n");
    public Result OnStartup(UIControlledApplication application)
    {
        try
        {
            config = JsonFiles.Read<BatchConfig>(Path.Combine(Path.GetDirectoryName(typeof(Application).Assembly.Location)!, "corpus-config.json"));
            config.Validate();
            Directory.CreateDirectory(config.ProgressRoot);
            externalEvent = ExternalEvent.Create(new Executor(this));
            application.Idling += Schedule;
            application.DialogBoxShowing += Dialog;
            Event(new { kind = "startup", task_id = config.TaskId, utc = DateTimeOffset.UtcNow });
            return Result.Succeeded;
        }
        catch (Exception error)
        {
            File.WriteAllText(Path.Combine(Path.GetDirectoryName(typeof(Application).Assembly.Location)!, "startup-error.txt"), error.ToString());
            return Result.Failed;
        }
    }
    public Result OnShutdown(UIControlledApplication application)
    {
        application.Idling -= Schedule; application.DialogBoxShowing -= Dialog; externalEvent?.Dispose(); return Result.Succeeded;
    }
    void Dialog(object? sender, DialogBoxShowingEventArgs args)
    {
        Event(new { kind = "dialog", dialog_id = args.DialogId, message = (args as TaskDialogShowingEventArgs)?.Message, utc = DateTimeOffset.UtcNow });
        // This informational upgrade notice applies only to the task-owned copy, never the original RVT.
        if (args.DialogId == "TaskDialog_Views_Related_To_Analytical_Changed" && args is TaskDialogShowingEventArgs advisory
            && advisory.Message.Contains("analytical elements might be modified or lost during the upgrade process", StringComparison.Ordinal))
        {
            var result = (int)TaskDialogResult.Ok;
            var accepted = args.OverrideResult(result);
            if (!accepted) { result = (int)TaskDialogResult.Close; accepted = args.OverrideResult(result); }
            Event(new { kind = "acknowledge_known_upgrade_advisory", dialog_id = args.DialogId, result, accepted, scope = "private_working_copy_only", utc = DateTimeOffset.UtcNow });
        }
    }
    void PrepareSentinel(UIApplication ui)
    {
        if (!string.IsNullOrEmpty(sentinel)) return;
        sentinel = Path.Combine(config.ProgressRoot, "sentinel-" + config.TaskId + ".rvt");
        using var document = ui.Application.NewProjectDocument(UnitSystem.Metric);
        SaveAs(document, sentinel);
        document.Close(false);
        ui.OpenAndActivateDocument(sentinel);
    }
    static void SaveAs(Document document, string path)
    {
        Assert(!File.Exists(path), "An existing snapshot must never be overwritten.");
        using var options = new SaveAsOptions { OverwriteExistingFile = false, MaximumBackups = 1 };
        if (document.IsWorkshared)
        {
            using var sharing = new WorksharingSaveAsOptions { SaveAsCentral = true };
            options.SetWorksharingOptions(sharing);
        }
        document.SaveAs(path, options);
    }
    sealed class Executor(Application owner) : IExternalEventHandler
    {
        public void Execute(UIApplication ui) => owner.ProcessNext(ui);
        public string GetName() => "BIM Insight private corpus capture";
    }
    void Schedule(object? sender, IdlingEventArgs args)
    {
        if (sender is not UIApplication ui) return;
        ui.Idling -= Schedule;
        externalEvent!.Raise();
    }
    void ProcessNext(UIApplication ui)
    {
        if (index >= config.Models.Count) return;
        Process(ui, config.Models[index++]);
        if (index < config.Models.Count) { ui.Idling += Schedule; return; }
        WriteProgress(Path.Combine(config.ProgressRoot, "batch-" + config.TaskId + ".json"), new { task_id = config.TaskId, status = "finished", processed = index, utc = DateTimeOffset.UtcNow });
        if (config.ExitWhenDone) ui.PostCommand(RevitCommandId.LookupPostableCommandId(PostableCommand.ExitRevit));
    }
    void Process(UIApplication ui, CorpusModel model)
    {
        var progressPath = Path.Combine(config.ProgressRoot, model.ModelId + "-" + config.TaskId + ".json");
        var state = new Dictionary<string, object?>
        {
            ["task_id"] = config.TaskId, ["model_id"] = model.ModelId, ["source_path"] = model.SourcePath,
            ["started_utc"] = DateTimeOffset.UtcNow, ["status"] = "running", ["anonymized"] = false,
            ["render_exports_requested"] = config.ExportRenders,
            ["capture_mode"] = config.ExportRenders ? "active_document_with_renders" : "background_document_structured_only"
        };
        void Stage(string stage) { state["stage"] = stage; state["updated_utc"] = DateTimeOffset.UtcNow; WriteProgress(progressPath, state); }
        Document? doc = null; string? original = null; string? run = null;
        try
        {
            Stage("hash_original");
            original = Hash(model.SourcePath); state["source_sha256"] = original;
            state["source_size_bytes"] = new FileInfo(model.SourcePath).Length;
            try
            {
                using var info = BasicFileInfo.Extract(model.SourcePath);
                using var version = info.GetDocumentVersion();
                state["original_document_version_guid"] = version.VersionGUID.ToString("D");
                state["original_document_save_number"] = version.NumberOfSaves; state["original_revit_format"] = info.Format;
            }
            catch (Exception error) when (error is not OutOfMemoryException) { state["original_version_read_error"] = error.GetType().Name; }
            Assert(model.ExpectedSha256 is null || original.Equals(model.ExpectedSha256, StringComparison.OrdinalIgnoreCase), "Source does not match its inventory fingerprint.");
            var target = config.RunDirectory(model); Assert(!Directory.Exists(target), "This task/model output already exists; preserve it and use a fresh task GUID."); run = target;
            var privateRoot = Path.Combine(run, "private"); var renderRoot = Path.Combine(run, "renders_pending_privacy_review");
            Directory.CreateDirectory(privateRoot); Directory.CreateDirectory(renderRoot); state["run_directory"] = run;
            var copy = Path.Combine(privateRoot, "original-copy.rvt"); File.Copy(model.SourcePath, copy, false);
            Assert(Hash(copy) == original, "The working copy differs from the original.");
            Stage("open_private_copy");
            using var options = new OpenOptions();
            using (var info = BasicFileInfo.Extract(copy))
                if (info.IsWorkshared) options.DetachFromCentralOption = DetachFromCentralOption.DetachAndPreserveWorksets;
            var modelPath = ModelPathUtils.ConvertUserVisiblePathToModelPath(copy);
            if (config.ExportRenders)
            {
                PrepareSentinel(ui);
                doc = ui.OpenAndActivateDocument(modelPath, options, false).Document;
            }
            else doc = ui.Application.OpenDocumentFile(modelPath, options);
            Stage("save_native_snapshot");
            SaveAs(doc, Path.Combine(privateRoot, "native-source-2027.rvt"));
            if (config.BuildingStoryLevelIds.Count > 0)
            {
                Stage("prepare_explicit_assignment_working_copy");
                AssignmentMarker.PrepareWorkingCopy(doc, Path.Combine(privateRoot, "assignment-working-copy-2027.rvt"), config.BuildingStoryLevelIds, config.RoofLevelId!);
            }
            var (rubric, rubricHash) = JsonFiles.ReadRubric(config.RubricPath);
            Assert(rubricHash == "81e23e778541b2f0023c1303e99e2b4cc3823c11ff2921b49d3b23fca6c8727c", "The locked 65-criterion profile changed.");
            Stage("capture_65_criteria_and_manual_evidence");
            var session = ReviewSession.Capture(doc, rubric, rubricHash, Path.Combine(privateRoot, "reviews"));
            state["report_path"] = session.JsonPath; state["snapshot_path"] = session.SourcePath; state["snapshot_sha256"] = session.Report.Source.Sha256;
            if (config.ExportPlanExchange)
            {
                state["plan_report_path"] = Path.Combine(session.DirectoryPath, "BIMInsight-plan-2.1.json");
                JsonFiles.WriteNew((string)state["plan_report_path"]!, PlanExchange.Export21(session.Report));
            }
            Assert(session.Report.Results.Count == 65 && session.Report.Results.Count(r => r.Mode == "manual" && r.Points is null) == 13, "Capture changed the manual-score contract.");
            Assert(ReviewPolicy.SourceReady(session.Report.Source) && session.Report.Source.Sha256 == Hash(session.SourcePath), "Report source is not the saved native snapshot.");
            Stage("capture_full_phase_and_option_population");
            state["scope_evidence_path"] = Path.Combine(run, "private-scope-evidence.json");
            JsonFiles.WriteNew((string)state["scope_evidence_path"]!, ScopeEvidence.Read(doc, session.Report.Source.Sha256!));
            state["scope_evidence_sha256"] = Hash((string)state["scope_evidence_path"]!);
            if (config.CaptureAuditInputs)
            {
                Stage("capture_private_native_audit_inputs");
                state["audit_inputs_path"] = Path.Combine(run,"private-native-audit-inputs.json");
                JsonFiles.WriteNew((string)state["audit_inputs_path"]!,AuditInputs.Read(doc,session.Report.Source.Sha256!));
                state["audit_inputs_sha256"] = Hash((string)state["audit_inputs_path"]!);
            }
            state["automatic_assessed_max"] = session.Report.AutomaticAssessedMax; state["automatic_earned"] = session.Report.AutomaticEarned;
            Stage("private_inventory");
            state["private_inventory_path"] = Path.Combine(privateRoot, "raw-inventory.json");
            state["manual_evidence_path"] = Path.Combine(run, "manual-evidence.json");
            JsonFiles.WriteNew((string)state["private_inventory_path"]!, ManualEvidenceExtractor.ReadPrivateInventory(doc));
            JsonFiles.WriteNew((string)state["manual_evidence_path"]!, session.Report.ManualEvidence);
            state["identity_path"] = Path.Combine(run, "physical-identity.json");
            JsonFiles.WriteNew((string)state["identity_path"]!, session.Report.ManualEvidence?.Identity);
            state["private_inventory_sha256"] = Hash((string)state["private_inventory_path"]!);
            if (!config.ExportRenders) { state["status"] = "captured"; return; }
            var sanitizedCopy = !config.PrivateOriginalRenders;
            object? sanitation = null;
            if (sanitizedCopy)
            {
                Stage("prepare_sanitized_render_copy");
                state["render_snapshot_path"] = Path.Combine(renderRoot, "sanitized-model.rvt");
                SaveAs(doc, (string)state["render_snapshot_path"]!);
                sanitation = Sanitize(doc, model.ModelId);
                doc.Save();
            }
            else
            {
                // Private grading evidence must retain the source's annotation layout.
                Stage("prepare_private_original_render_evidence");
                state["render_snapshot_path"] = session.SourcePath;
            }
            var afterIdentity = ManualEvidenceExtractor.ReadPhysicalIdentity(doc);
            var beforeIdentity = session.Report.ManualEvidence?.Identity;
            var physicalMatch = beforeIdentity is not null && new[] { "physical_element_count", "physical_unique_id_sha256", "geometry_placement_sha256", "geometry_read_error_count" }
                .All(key => beforeIdentity.TryGetValue(key, out var before) && afterIdentity.TryGetValue(key, out var after) && Equals(before, after));
            Assert(physicalMatch, "The render document changed the physical element or placement signature; renders stopped.");
            JsonFiles.WriteNew(Path.Combine(renderRoot, "sanitation-audit.json"), new { anonymized = false, sanitized_copy = sanitizedCopy, requires_visual_privacy_review = true, physical_signature_match = physicalMatch, sanitation });
            Stage("native_render_exports");
            var renderManifest = Render(doc, renderRoot, sanitizedCopy);
            JsonFiles.WriteNew(Path.Combine(renderRoot, "renders.json"), renderManifest);
            state["render_manifest"] = Path.Combine(renderRoot, "renders.json"); state["sanitized_copy"] = sanitizedCopy;
            state["physical_signature_match"] = physicalMatch;
            state["status"] = "captured";
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            state["failed_stage"] = state["stage"];
            state["status"] = "failed"; state["exception_type"] = error.GetType().Name; state["error"] = error.Message;
            if (run is not null && Directory.Exists(run)) File.WriteAllText(Path.Combine(run, "private-error.txt"), error.ToString());
        }
        finally
        {
            try
            {
                Stage("close_model");
                if (doc?.IsValidObject == true)
                {
                    if (config.ExportRenders) ui.OpenAndActivateDocument(sentinel);
                    doc.Close(false);
                }
            }
            catch (Exception error) { state["close_error"] = error.GetType().Name; }
            if (state.TryGetValue("snapshot_path", out var savedPath) && state.TryGetValue("snapshot_sha256", out var savedHash))
            {
                try { state["snapshot_unchanged_after_close"] = savedHash is string expected && Hash((string)savedPath!) == expected; }
                catch (Exception error) { state["snapshot_unchanged_after_close"] = false; state["snapshot_verification_error"] = error.GetType().Name; }
                if (!Equals(state["snapshot_unchanged_after_close"], true)) state["status"] = "failed_snapshot_integrity";
            }
            try { state["original_unchanged"] = original is not null && Hash(model.SourcePath) == original; }
            catch (Exception error) { state["original_unchanged"] = false; state["verification_error"] = error.GetType().Name; }
            if (original is not null && !Equals(state["original_unchanged"], true)) state["status"] = "failed_original_integrity";
            state["completed_utc"] = DateTimeOffset.UtcNow; Stage("finished");
            if (run is not null && Directory.Exists(run)) JsonFiles.WriteNew(Path.Combine(run, "capture-result.json"), state);
            GC.Collect(); GC.WaitForPendingFinalizers();
        }
    }
    sealed class ReplaceFamily : IFamilyLoadOptions
    {
        public bool OnFamilyFound(bool inUse, out bool overwrite) { overwrite = true; return true; }
        public bool OnSharedFamilyFound(Family shared, bool inUse, out FamilySource source, out bool overwrite) { source = FamilySource.Family; overwrite = true; return true; }
    }
    static object Sanitize(Document doc, string modelId)
    {
        var changedParameters = 0; var readonlyStrings = 0; var errors = new List<string>();
        var textCount = 0; var familyTextCount = 0; var familyCount = 0;
        void ClearStrings(Element element)
        {
            foreach (var parameter in element.Parameters.Cast<Parameter>().Where(p => p.StorageType == StorageType.String && p.HasValue && !string.IsNullOrEmpty(p.AsString())))
            {
                if (parameter.IsReadOnly) { readonlyStrings++; continue; }
                // Titleblock parameters can update the owning sheet immediately. Keep
                // required identifiers valid until the explicit sheet renaming below.
                if (parameter.Id.Value == (long)BuiltInParameter.SHEET_NUMBER || parameter.Id.Value == (long)BuiltInParameter.SHEET_NAME) continue;
                try { if (parameter.Set("")) changedParameters++; } catch (Exception error) { errors.Add(error.GetType().Name); }
            }
        }
        var titleblocks = new FilteredElementCollector(doc).OfCategory(BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().OfType<FamilyInstance>().ToList();
        using (var transaction = new Transaction(doc, "Sanitize research render copy"))
        {
            transaction.Start();
            ClearStrings(doc.ProjectInformation); doc.ProjectInformation.Name = modelId; doc.ProjectInformation.Number = modelId;
            foreach (var block in titleblocks) { ClearStrings(block); ClearStrings(block.Symbol); }
            foreach (var view in new FilteredElementCollector(doc).OfClass(typeof(View)).Cast<View>().Where(v => !v.IsTemplate))
            {
                try { view.Name = "view-" + view.Id.Value; if (view is ViewSheet sheet) sheet.SheetNumber = "S-" + sheet.Id.Value; }
                catch (Exception error) { errors.Add(error.GetType().Name); }
            }
            foreach (var text in new FilteredElementCollector(doc).OfClass(typeof(TextNote)).Cast<TextNote>())
            {
                try { text.Text = "[redacted]"; textCount++; } catch (Exception error) { errors.Add(error.GetType().Name); }
            }
            transaction.Commit();
        }
        var families = titleblocks.Select(b => b.Symbol.Family).DistinctBy(f => f.Id).ToList();
        foreach (var family in families.Take(40))
        {
            Document? familyDoc = null;
            try
            {
                if (!family.IsEditable) { errors.Add("TitleblockFamilyNotEditable"); continue; }
                familyDoc = doc.EditFamily(family);
                using (var transaction = new Transaction(familyDoc, "Redact static titleblock text"))
                {
                    transaction.Start();
                    foreach (var text in new FilteredElementCollector(familyDoc).OfClass(typeof(TextNote)).Cast<TextNote>()) { text.Text = "[redacted]"; familyTextCount++; }
                    transaction.Commit();
                }
                familyDoc.LoadFamily(doc, new ReplaceFamily()); familyCount++;
            }
            catch (Exception error) { errors.Add(error.GetType().Name); }
            finally { if (familyDoc?.IsValidObject == true) familyDoc.Close(false); }
        }
        return new
        {
            identifying_string_parameters_cleared = changedParameters, readonly_string_parameters_remaining = readonlyStrings,
            project_text_notes_redacted = textCount, titleblock_family_text_notes_redacted = familyTextCount,
            titleblock_family_population = families.Count, titleblock_families_processed = familyCount,
            titleblock_families_omitted = families.Count - familyCount, errors = errors.Distinct().ToArray(),
            limitation = "Arbitrary labels, linked content, images, schedules and embedded family text can retain identities. Renders remain private pending visual review. Text redaction can alter annotation wrapping."
        };
    }
    object Render(Document doc, string output, bool sanitizedCopy)
    {
        var all = new FilteredElementCollector(doc).OfClass(typeof(View)).Cast<View>().Where(v => !v.IsTemplate && v.CanBePrinted).OrderBy(v => v.Id.Value).ToList();
        var kinds = new[] { ViewType.DrawingSheet, ViewType.FloorPlan, ViewType.CeilingPlan, ViewType.Section, ViewType.Elevation, ViewType.ThreeD };
        // D25/D31 require the sheet set; navigation views remain bounded separately.
        const int sheetLimit = 200;
        var selected = kinds.SelectMany(kind => all.Where(v => v.ViewType == kind).Take(kind == ViewType.DrawingSheet ? sheetLimit : config.MaxViewsPerKind)).ToList();
        var exports = new List<object>();
        foreach (var view in selected)
        {
            var key = "native-" + view.ViewType + "-" + view.Id.Value;
            try
            {
                using var options = new ImageExportOptions
                {
                    FilePath = Path.Combine(output, key), ExportRange = ExportRange.SetOfViews,
                    HLRandWFViewsFileType = ImageFileType.PNG, ShadowViewsFileType = ImageFileType.PNG,
                    ImageResolution = ImageResolution.DPI_150, ZoomType = ZoomFitType.FitToPage, PixelSize = config.ImagePixelSize
                };
                options.SetViewsAndSheets([view.Id]); doc.ExportImage(options);
                var files = Directory.GetFiles(output, key + "*.png"); Assert(files.Length == 1, "Expected one native PNG per selected view.");
                int width, height;
                using (var stream = File.OpenRead(files[0])) { var png = new PngBitmapDecoder(stream, BitmapCreateOptions.PreservePixelFormat, BitmapCacheOption.OnLoad); width = png.Frames[0].PixelWidth; height = png.Frames[0].PixelHeight; }
                var page = view is ViewSheet sheet ? new { width_mm = UnitUtils.ConvertFromInternalUnits(sheet.Outline.Max.U - sheet.Outline.Min.U, UnitTypeId.Millimeters), height_mm = UnitUtils.ConvertFromInternalUnits(sheet.Outline.Max.V - sheet.Outline.Min.V, UnitTypeId.Millimeters) } : null;
                exports.Add(new { view_id = view.Id.Value.ToString(), unique_id = view.UniqueId, view_type = view.ViewType.ToString(), status = "exported", file = Path.GetFileName(files[0]), sha256 = Hash(files[0]), pixel_width = width, pixel_height = height, page });
            }
            catch (Exception error) when (error is not OutOfMemoryException) { exports.Add(new { view_id = view.Id.Value.ToString(), view_type = view.ViewType.ToString(), status = "failed", exception_type = error.GetType().Name, error = error.Message }); }
        }
        object? pdf = null;
        var sheets = selected.OfType<ViewSheet>().Select(s => s.Id).ToList();
        if (config.ExportPdf && sheets.Count > 0)
        {
            try
            {
                using var options = new PDFExportOptions { Combine = true, FileName = "native-sheets" };
                options.SetExportInBackground(false);
                Assert(doc.Export(output, sheets, options), "Native PDF exporter returned false.");
                var path = Path.Combine(output, "native-sheets.pdf"); Assert(File.Exists(path), "Native PDF did not materialize.");
                pdf = new { status = "exported", file = Path.GetFileName(path), sha256 = Hash(path), sheet_ids = sheets.Select(s => s.Value.ToString()).ToArray(), page_size = "native_sheet_default" };
            }
            catch (Exception error) when (error is not OutOfMemoryException) { pdf = new { status = "failed", exception_type = error.GetType().Name, error = error.Message }; }
        }
        return new
        {
            schema = "bim_insight_revit65_native_renders_v1", anonymized = false, sanitized_copy = sanitizedCopy, requires_visual_privacy_review = true,
            source_is_private_sanitized_copy = sanitizedCopy, native_view_population = all.Count, selected_view_count = selected.Count,
            omitted_view_count = all.Count - selected.Count, max_views_per_kind = config.MaxViewsPerKind, max_sheets = sheetLimit,
            population_by_kind = all.GroupBy(v => v.ViewType.ToString()).ToDictionary(g => g.Key, g => g.Count()), exports, pdf
        };
    }
}
