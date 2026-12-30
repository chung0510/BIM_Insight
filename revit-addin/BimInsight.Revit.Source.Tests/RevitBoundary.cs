// Autodesk boundary doubles. The production ReviewSession and real rubric/JSON writer
// are linked into this test executable; this is not native Revit verification.
using System.Security.Cryptography;
using BimInsight.Revit.Core;

namespace Autodesk.Revit.DB
{
    public sealed class TestApplication { public string VersionNumber { get; set; } = "2027"; }
    public sealed class TestVersion : IDisposable
    {
        public Guid VersionGUID { get; set; } = Guid.Parse("ab45c68c-1ed7-433b-ab31-c06a60a8b8a1");
        public int NumberOfSaves { get; set; } = 1;
        public void Dispose() { }
    }
    public sealed class Document
    {
        public static Dictionary<string, Document> Open { get; } = new(StringComparer.OrdinalIgnoreCase);
        public string PathName { get; set; }
        public string Title => System.IO.Path.GetFileNameWithoutExtension(PathName);
        public bool IsFamilyDocument { get; set; }
        public bool IsModified { get; set; }
        public bool VersionMatched { get; set; } = true;
        public bool MetadataUnavailable { get; set; }
        public TestApplication Application { get; } = new();
        public Document(string path) { PathName = path; Open[path] = this; }
        public static TestVersion GetDocumentVersion(Document doc) => new();
    }
    public sealed class BasicFileInfo(Document document) : IDisposable
    {
        public static BasicFileInfo Extract(string path)
        {
            var doc = Document.Open[path];
            if (doc.MetadataUnavailable) throw new IOException("Metadata unavailable");
            return new(doc);
        }
        public TestVersion GetDocumentVersion() => new()
        {
            VersionGUID = document.VersionMatched ? Document.GetDocumentVersion(document).VersionGUID : Guid.Empty
        };
        public void Dispose() { }
    }
}

namespace BimInsight.Revit2027
{
    using Autodesk.Revit.DB;
    public sealed record Extraction(SourceInfo Source, Dictionary<string, Fact> Facts);
    public static class Extractor
    {
        public static int Calls { get; set; }
        public static Extraction Read(Document doc, Rubric rubric)
        {
            Calls++;
            using var stream = File.OpenRead(doc.PathName);
            return new(new()
            {
                FileName = Path.GetFileName(doc.PathName), Sha256 = Convert.ToHexStringLower(SHA256.HashData(stream)),
                SizeBytes = stream.Length, IsSaved = true, IsModified = doc.IsModified,
                IsFamilyDocument = doc.IsFamilyDocument, RevitVersion = doc.Application.VersionNumber,
                VersionMatched = doc.VersionMatched && !doc.MetadataUnavailable
            }, []);
        }
    }
    public static class ReviewCommand
    {
        public static int SaveAsCalls { get; set; }
        public static void SaveSnapshot(Document document, string target)
        {
            SaveAsCalls++;
            var data = File.Exists(document.PathName) ? File.ReadAllText(document.PathName) : "unsaved document";
            File.WriteAllText(target, data + "\ncreated snapshot");
            document.PathName = target; document.IsModified = false;
            document.VersionMatched = true; document.MetadataUnavailable = false;
            Document.Open[target] = document;
        }
    }
    public static class AssignmentMarker
    {
        public static AssignmentContext? Read(Document _, SourceInfo __) => null;
    }
    public static class ManualEvidenceExtractor
    {
        public static Action<Document>? DuringRead { get; set; }
        public static ManualEvidence Read(Document doc) { DuringRead?.Invoke(doc); return new(); }
    }
}
