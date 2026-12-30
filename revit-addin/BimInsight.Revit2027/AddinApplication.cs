using System.IO;
using System.Reflection;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using BimInsight.Revit.Core;

namespace BimInsight.Revit2027;

public sealed class AddinApplication : IExternalApplication
{
    public Result OnStartup(UIControlledApplication application)
    {
        const string tab = "BIM Insight";
        try { application.CreateRibbonTab(tab); } catch (Autodesk.Revit.Exceptions.ArgumentException) { }
        var panel = application.CreateRibbonPanel(tab, "Bài thực hành Revit");
        var button = new PushButtonData("BimInsightReview65", "Tự kiểm\n65 tiêu chí", Assembly.GetExecutingAssembly().Location, typeof(ReviewCommand).FullName!);
        button.ToolTip = "Chấm RVT đang mở và lưu JSON gắn với chính tệp đó. Nếu có thay đổi chưa lưu, Add-in hỏi lưu vào tệp hiện tại trước khi tiếp tục.";
        button.AvailabilityClassName = typeof(ProjectAvailability).FullName;
        panel.AddItem(button);
        var prepare = new PushButtonData("BimInsightPrepareAssignment", "Chuẩn bị\nbản bài chuẩn", Assembly.GetExecutingAssembly().Location, typeof(PrepareAssignmentCommand).FullName!);
        prepare.ToolTip = "Chọn hai tầng sử dụng và mái, rồi ghi template trên bản sao RVT mới. Không đổi cờ Building Story hoặc hình học.";
        prepare.AvailabilityClassName = typeof(ProjectAvailability).FullName;
        panel.AddItem(prepare);
        return Result.Succeeded;
    }
    public Result OnShutdown(UIControlledApplication application) => Result.Succeeded;
}

public sealed class ProjectAvailability : IExternalCommandAvailability
{
    public bool IsCommandAvailable(UIApplication applicationData, CategorySet selectedCategories) => applicationData.ActiveUIDocument?.Document is { IsFamilyDocument: false };
}

// View navigation requires a normal command context; no model transaction is opened.
[Transaction(TransactionMode.Manual)]
public sealed class ReviewCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var ui = commandData.Application;
        var doc = ui.ActiveUIDocument?.Document;
        if (doc is null || doc.IsFamilyDocument) { TaskDialog.Show("BIM Insight", "Hãy mở một dự án RVT Revit 2027."); return Result.Cancelled; }
        if (doc.Application.VersionNumber != "2027") { message = "Add-in này dành cho Revit 2027."; return Result.Failed; }
        try
        {
            var file = Path.Combine(Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location)!, "rubric.json");
            var (rubric,fingerprint) = JsonFiles.ReadRubric(file);
            var session = CaptureOriginalSource(doc, rubric, fingerprint);
            var window = new ReviewWindow(ui.ActiveUIDocument!, session.Report, rubric, session);
            new System.Windows.Interop.WindowInteropHelper(window).Owner = ui.MainWindowHandle;
            window.ShowDialog();
            if (window.RequestedEvidence is not null) NavigateEvidence(ui.ActiveUIDocument!,window.RequestedEvidence);
            return Result.Succeeded;
        }
        catch (System.OperationCanceledException) { return Result.Cancelled; }
        catch (Autodesk.Revit.Exceptions.OperationCanceledException) { return Result.Cancelled; }
        catch (Exception ex) when (ex is not OutOfMemoryException)
        {
            message = "BIM Insight chưa hoàn tất lượt tự kiểm: " + ex.GetType().Name + ". " + ex.Message;
            TaskDialog.Show("BIM Insight", message);
            return Result.Failed;
        }
    }

    private static ReviewSession CaptureOriginalSource(Document document, Rubric rubric, string fingerprint, string? outputRoot = null)
    {
        try { return ReviewSession.Capture(document, rubric, fingerprint, outputRoot); }
        catch (OriginalSourceSaveRequiredException error)
        {
            if (document.IsReadOnly)
                throw new IOException("RVT đang mở ở chế độ chỉ đọc nên chưa thể lưu các thay đổi vào chính tệp đó. Mở tệp có quyền ghi, lưu bằng Revit rồi tự kiểm lại.", error);
            var prompt = new TaskDialog("BIM Insight — Lưu RVT đang mở")
            {
                MainInstruction = "Lưu vào chính tệp RVT để JSON khớp nguồn",
                MainContent = error.Message + "\n\nTệp: " + document.PathName + "\n\nLựa chọn này lưu các thay đổi hiện có vào tệp trên.",
                CommonButtons = TaskDialogCommonButtons.Cancel,
                DefaultButton = TaskDialogResult.Cancel
            };
            prompt.AddCommandLink(TaskDialogCommandLinkId.CommandLink1, "Lưu vào tệp hiện tại và tiếp tục");
            if (prompt.Show() != TaskDialogResult.CommandLink1) throw new System.OperationCanceledException();
            var originalPath = Path.GetFullPath(document.PathName);
            document.Save();
            if (!string.Equals(Path.GetFullPath(document.PathName), originalPath, StringComparison.OrdinalIgnoreCase))
                throw new IOException("Đường dẫn RVT đã thay đổi trong khi lưu. Hãy mở đúng tệp cần chấm rồi tự kiểm lại.");
            return ReviewSession.Capture(document, rubric, fingerprint, outputRoot);
        }
    }

    public static void SaveSnapshot(Document document, string target)
    {
        if (File.Exists(target)) throw new IOException("Snapshot already exists; source preserved.");
        using var options = new SaveAsOptions { OverwriteExistingFile = false, MaximumBackups = 1 };
        if (document.IsWorkshared)
        {
            using var sharing = new WorksharingSaveAsOptions { SaveAsCentral = true };
            options.SetWorksharingOptions(sharing);
        }
        document.SaveAs(target,options);
    }

    public static ElementId? NavigateEvidence(UIDocument document, IReadOnlyList<ElementId> evidence)
    {
        var targets = evidence.Where(x => document.Document.GetElement(x) is not null).ToList();
        var view = targets.Select(x => document.Document.GetElement(x)).OfType<View>().FirstOrDefault(x => !x.IsTemplate);
        if (view is not null) { document.RequestViewChange(view); return view.Id; }
        if (targets.Count > 0) { document.Selection.SetElementIds(targets); document.ShowElements(targets); }
        return null;
    }
}
