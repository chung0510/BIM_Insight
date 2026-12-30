using BimInsight.Revit.Corpus;

namespace BimInsight.Revit.Corpus.Tests;

internal static class RoomZonePolicyChecks
{
    public static int Run()
    {
try
{
var passed=0;
void Expect(string name, RoomZoneCandidate[] zones, params string[] expected)
{
    var actual=RoomZonePartitionPolicy.BoundariesRequired(zones);
    if(!actual.Order().SequenceEqual(expected.Order()))
        throw new Exception(name+": expected "+string.Join(',',expected)+"; got "+string.Join(',',actual));
    passed++;
}
void Reject(string name, RoomZoneCandidate[] zones)
{
    try{RoomZonePartitionPolicy.BoundariesRequired(zones);}
    catch(ArgumentException){passed++;return;}
    throw new Exception(name+": invalid programme was accepted");
}
// The real failure: two explicit functional regions in one already enclosed Room.
Expect("CAL004 kitchen and living need a real separator despite non-null room lookup",
    [new("AI-101","shared-room",false,4,6.105),new("AI-102","shared-room",false,4,25.44)],"AI-101");
Expect("distinct native rooms do not need duplicate wall outlines",
    [new("bedroom","R1",false,20,17.7),new("bathroom","R2",false,6,3.2)]);
Expect("a declared parent Room is kept while an authored region is split",
    [new("parent","R1",true,12,40),new("new-zone","R1",false,4,6)],"new-zone");
Expect("missing enclosure still requires its explicit authored boundary",
    [new("missing",null,false,4,8),new("existing","R2",true,4,12)],"missing");
Expect("three functions require two independent splits",
    [new("kitchen","R1",false,4,6),new("living","R1",false,4,25),new("dining","R1",false,4,9)],"kitchen","dining");
Expect("equal native IDs on different levels must be scoped before policy",
    [new("lower","355:R1",false,4,10),new("upper","2607:R1",false,4,10)]);
Expect("an empty programme authors no rooms",[]);
Reject("two explicitly bound functions cannot silently split the same parent ID",
    [new("A","R1",true,4,8),new("B","R1",true,4,10)]);
Reject("a missing explicit parent binding is invalid",[new("parent",null,true,4,8)]);
Reject("duplicate programme numbers cannot conceal a lost function",
    [new("A","R1",false,4,8),new("A","R2",false,4,9)]);
var kitchen=new[]{new[]{1.65,2.45},new[]{1.65,4.3},new[]{-1.65,4.3},new[]{-1.65,2.45}};
var cuts=RoomZonePartitionPolicy.SeparatingEdges(kitchen,[0,3.375],[[0,-1.725]],1e-6);
if(!cuts.SequenceEqual(new[]{3}))throw new Exception("CAL004 needs only the bottom kitchen divider, not duplicated perimeter walls.");
passed++;
if(RoomZonePartitionPolicy.SeparatingEdges(kitchen,[0,3.375],[[.2,3.5]],1e-6).Count!=0)
    throw new Exception("A polygon that contains both seeds cannot pretend to split them.");
passed++;
Console.WriteLine($"PASS: {passed} Room zoning policy checks; no Revit runtime claim.");
return 0;
}
catch(Exception error){Console.Error.WriteLine(error);return 1;}

    }
}
