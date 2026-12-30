using System.IO;
using System.Security.Cryptography;
using Autodesk.Revit.DB;
using BimInsight.Revit.Core;

namespace BimInsight.Revit2027;

public sealed class OriginalSourceSaveRequiredException(string message) : IOException(message);

public sealed record ReviewSession(ReviewReport Report, string JsonPath, string SourcePath, bool SnapshotCreated)
{
    public string DirectoryPath => Path.GetDirectoryName(JsonPath)!;
    public static string DefaultRoot
    {
        get
        {
            var root = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
            if (string.IsNullOrWhiteSpace(root)) root = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            return Path.Combine(root, "BIM Insight", "Revit Reviews");
        }
    }

    public static ReviewSession Capture(Document document, Rubric rubric, string rubricHash, string? outputRoot = null)
    {
        if (document.IsFamilyDocument || document.Application.VersionNumber != "2027")
            throw new ArgumentException("Hãy mở một dự án RVT trong Revit 2027.");
        var originalPath = LocalSourcePath(document);
        if (document.IsModified)
            throw new OriginalSourceSaveRequiredException("Mô hình đang có thay đổi chưa lưu. Cần lưu vào chính RVT đang mở trước khi chấm và xuất JSON.");
        var data = Extractor.Read(document, rubric);
        if (!ReviewPolicy.SourceReady(data.Source))
            throw new OriginalSourceSaveRequiredException("Chưa đối chiếu được mô hình trong Revit với chính tệp RVT trên đĩa. Hãy lưu tệp đang mở rồi tự kiểm lại.");
        var report = RubricEngine.Evaluate(rubric, data.Facts, data.Source, rubricHash);
        report.AssignmentContext = AssignmentMarker.Read(document, report.Source);
        try { report.ManualEvidence = ManualEvidenceExtractor.Read(document); }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            report.ManualEvidence = new() { Limitations = ["Native manual evidence unavailable: " + error.GetType().Name] };
        }
        VerifySource(document, originalPath, report.Source);
        var directory = Path.Combine(outputRoot ?? DefaultRoot, DateTime.Now.ToString("yyyyMMdd-HHmmss") + "-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(directory);
        var json = Path.Combine(directory, $"BIMInsight-{report.Id[..8]}.json");
        JsonFiles.WriteNew(json, report);
        return new(report, json, originalPath, false);
    }

    public void VerifySource(Document document) => VerifySource(document, SourcePath, Report.Source);

    private static string LocalSourcePath(Document document)
    {
        if (string.IsNullOrWhiteSpace(document.PathName)
            || !Path.GetExtension(document.PathName).Equals(".rvt", StringComparison.OrdinalIgnoreCase)
            || !File.Exists(document.PathName))
            throw new IOException("Hãy lưu dự án thành tệp RVT trên máy bằng Revit trước, sau đó bấm Tự kiểm 65 tiêu chí. JSON sẽ gắn với đúng tệp bạn lưu.");
        return Path.GetFullPath(document.PathName);
    }

    private static void VerifySource(Document document, string originalPath, SourceInfo source)
    {
        if (!string.Equals(LocalSourcePath(document), originalPath, StringComparison.OrdinalIgnoreCase)
            || !ReviewPolicy.SourceReady(source) || document.IsModified)
            throw new IOException("Mô hình hoặc tệp nguồn đã thay đổi sau khi đọc dữ liệu. Lưu RVT đang mở, đóng bảng và chạy Tự kiểm 65 tiêu chí lại trước khi xuất JSON.");
        using var stream = new FileStream(originalPath, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
        if (stream.Length != source.SizeBytes || Convert.ToHexStringLower(SHA256.HashData(stream)) != source.Sha256)
            throw new IOException("Nội dung RVT đã thay đổi trong lúc tự kiểm. Hãy chạy lại để JSON khớp chính tệp đang mở.");
    }
}
