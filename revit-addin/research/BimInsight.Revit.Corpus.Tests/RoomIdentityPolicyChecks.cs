using BimInsight.Revit.Corpus;

namespace BimInsight.Revit.Corpus.Tests;

internal static class RoomIdentityPolicyChecks
{
    public static int Run()
    {
        try
        {
            void Equal(string? expected,RoomPointCandidate[] rows,string level="upper",string phase="new")
            {
                var actual=RoomIdentityPolicy.SelectUnique(rows,level,phase);
                if(actual!=expected)throw new Exception("Expected Room "+expected+" on Level "+level+"; got "+actual);
            }
            Equal("upper-room",[new("lower-room","lower","new",true),new("upper-room","upper","new",true)]);
            Equal("new-room",[new("old-room","upper","old",true),new("new-room","upper","new",true)]);
            Equal(null,[new("lower-room","lower","new",true)]);
            Equal(null,[new("outside","upper","new",false)]);
            bool ambiguous=false;
            try{RoomIdentityPolicy.SelectUnique([new("A","upper","new",true),new("B","upper","new",true)],"upper","new");}
            catch(InvalidOperationException){ambiguous=true;}
            if(!ambiguous)throw new Exception("Multiple matching rooms on one Level/phase must not select the first silently.");
            Console.WriteLine("PASS: 5 level/phase Room lookup policy checks; not native Revit.");
            return 0;
        }
        catch(Exception error){Console.Error.WriteLine(error);return 1;}
    }
}
