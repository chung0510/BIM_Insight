namespace BimInsight.Revit.Core;

public sealed class ManualEvidence
{
    public string Schema { get; set; } = "bim_insight_revit65_manual_evidence_v1";
    public Dictionary<string, object?> Identity { get; set; } = new();
    public Dictionary<string, string[]> CriterionSections { get; set; } = new();
    public Dictionary<string, ManualEvidenceSection> Sections { get; set; } = new();
    public List<string> Limitations { get; set; } = [];
}

public sealed class ManualEvidenceSection
{
    public int PopulationCount { get; set; }
    public int ScannedCount { get; set; }
    public int SampleLimit { get; set; }
    public int ReadErrorCount { get; set; }
    public bool Complete { get; set; }
    public int CapturedCount => Samples.Count;
    public int OmittedCount => Math.Max(0, PopulationCount - CapturedCount);
    public Dictionary<string, object?> Summary { get; set; } = new();
    public List<Dictionary<string, object?>> Samples { get; set; } = [];
    public List<string> Errors { get; set; } = [];

    public static ManualEvidenceSection Capture<T>(IReadOnlyList<T> population,
        Func<T, Dictionary<string, object?>> read, int sampleLimit = 40)
    {
        if (sampleLimit is < 1 or > 200) throw new ArgumentOutOfRangeException(nameof(sampleLimit));
        var section = new ManualEvidenceSection { PopulationCount = population.Count, SampleLimit = sampleLimit };
        foreach (var item in population.Take(sampleLimit))
        {
            section.ScannedCount++;
            try { section.Samples.Add(read(item)); }
            catch (Exception error) when (error is not OutOfMemoryException)
            {
                section.ReadErrorCount++;
                if (!section.Errors.Contains(error.GetType().Name)) section.Errors.Add(error.GetType().Name);
            }
        }
        section.Complete = section.ScannedCount == section.PopulationCount && section.ReadErrorCount == 0;
        return section;
    }
}
