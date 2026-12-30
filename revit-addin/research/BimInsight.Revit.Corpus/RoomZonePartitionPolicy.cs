namespace BimInsight.Revit.Corpus;

// Selection only: native Room placement, area and phase still require Revit.
internal sealed record RoomZoneCandidate(string Number, string? NativeRoomId,
    bool ExplicitParentRoom, int BoundaryVertices, double ConceptArea);

internal static class RoomZonePartitionPolicy
{
    public static IReadOnlyList<int> SeparatingEdges(double[][] polygon,double[] seed,double[][] otherSeeds,double tolerance)
    {
        var result=new List<int>();
        for(int i=0;i<polygon.Length;i++)
        {
            var a=polygon[i];var b=polygon[(i+1)%polygon.Length];
            var length=Math.Sqrt(Math.Pow(b[0]-a[0],2)+Math.Pow(b[1]-a[1],2));
            if(length<=tolerance)continue;
            double Side(double[] p)=>((b[0]-a[0])*(p[1]-a[1])-(b[1]-a[1])*(p[0]-a[0]))/length;
            var side=Side(seed);
            if(Math.Abs(side)>tolerance && otherSeeds.Any(p=>side*Side(p)<0 && Math.Abs(Side(p))>tolerance))result.Add(i);
        }
        return result;
    }
    public static IReadOnlyList<string> BoundariesRequired(IReadOnlyList<RoomZoneCandidate> zones)
    {
        if(zones.Any(z=>string.IsNullOrWhiteSpace(z.Number)) ||
           zones.Select(z=>z.Number).Distinct().Count()!=zones.Count ||
           zones.Any(z=>z.ExplicitParentRoom&&z.NativeRoomId is null))
            throw new ArgumentException("Programme numbers and explicit parent Room bindings must be unique and present.");
        var selected=zones.Where(z=>z.NativeRoomId is null).ToList();
        foreach(var group in zones.Where(z=>z.NativeRoomId is not null).GroupBy(z=>z.NativeRoomId))
        {
            if(group.Count()<2)continue;
            if(group.Count(z=>z.ExplicitParentRoom)>1)
                throw new ArgumentException("Two explicit functions refer to the same parent Room; revise the authored programme.");
            // Leave one native region intact. Split only new regions, preferring
            // small simple polygons over source wall outlines with short edges.
            var choices=group.Where(z=>!z.ExplicitParentRoom)
                .OrderBy(z=>z.BoundaryVertices).ThenBy(z=>z.ConceptArea).ThenBy(z=>z.Number,StringComparer.Ordinal)
                .Take(group.Count()-1);
            selected.AddRange(choices);
        }
        return selected.Select(z=>z.Number).ToArray();
    }
}
