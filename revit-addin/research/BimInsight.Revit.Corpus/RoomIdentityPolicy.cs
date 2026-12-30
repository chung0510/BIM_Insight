namespace BimInsight.Revit.Corpus;

internal sealed record RoomPointCandidate(string Id,string LevelId,string PhaseId,bool ContainsPoint);

internal static class RoomIdentityPolicy
{
    public static string? SelectUnique(IEnumerable<RoomPointCandidate> candidates,string levelId,string phaseId)
    {
        var matches=candidates.Where(v=>v.LevelId==levelId&&v.PhaseId==phaseId&&v.ContainsPoint).ToArray();
        if(matches.Length>1)throw new InvalidOperationException("Ambiguous Rooms on Level "+levelId+", phase "+phaseId+": "+string.Join(",",matches.Select(v=>v.Id)));
        return matches.SingleOrDefault()?.Id;
    }
}
