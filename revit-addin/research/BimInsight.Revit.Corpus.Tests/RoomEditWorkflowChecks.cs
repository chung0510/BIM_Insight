using BimInsight.Revit.Corpus;

namespace BimInsight.Revit.Corpus.Tests;

internal static class RoomEditWorkflowChecks
{
    public static int Run()
    {
        try
        {
            int committedCells=1,pendingCells=1;bool bound=false;
            void Commit(string name,Action edit){edit();committedCells=pendingCells;}
            RoomEditWorkflow.Execute(Commit,()=>{},()=>
            {
                return new Action[]{()=>pendingCells=2};
            },()=>
            {
                if(committedCells!=2)throw new Exception("Both function seeds still resolve to the old Room before boundary commit.");
                bound=true;
            });
            if(!bound)throw new Exception("The two distinct committed rooms were never bound.");

            committedCells=pendingCells=1;bound=false;
            RoomEditWorkflow.Execute(Commit,()=>{},()=>new Action[]{
                ()=>pendingCells=2,
                ()=>{if(committedCells!=2)throw new Exception("The next cut read stale topology from the previous cut.");pendingCells=3;}
            },()=>{if(committedCells!=3)throw new Exception("Three function regions were not committed separately.");bound=true;});
            if(!bound)throw new Exception("Three-room binding did not finish.");

            bound=false;bool failed=false;
            try{RoomEditWorkflow.Execute(Commit,()=>{},()=>new Action[]{()=>throw new InvalidOperationException("invalid native divider")},()=>bound=true);}
            catch(InvalidOperationException error)when(error.Message=="invalid native divider"){failed=true;}
            if(!failed||bound)throw new Exception("A failed native edit must stop before producing functional evidence.");

            bound=false;int edits=0;
            void FailingCommit(string stage,Action edit){edits++;if(edits==2)throw new InvalidOperationException("native commit rolled back");edit();}
            failed=false;
            try{RoomEditWorkflow.Execute(FailingCommit,()=>{},()=>new Action[]{()=>{}},()=>bound=true);}
            catch(InvalidOperationException error)when(error.Message=="native commit rolled back"){failed=true;}
            if(!failed||bound)throw new Exception("A failed native transaction cannot be reported as a bound room.");
            Console.WriteLine("PASS: 4 committed-room workflow checks; delayed-topology boundary double, not native Revit.");
            return 0;
        }
        catch(Exception error){Console.Error.WriteLine(error);return 1;}
    }
}
