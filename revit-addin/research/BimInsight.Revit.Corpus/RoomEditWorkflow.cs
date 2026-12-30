namespace BimInsight.Revit.Corpus;

// Boundary-dependent lookups must run after the preceding native edit commits.
internal static class RoomEditWorkflow
{
    public static void Execute(Action<string,Action> commitStage,Action prepareRooms,
        Func<IEnumerable<Action>> planPartitions,Action bindProgramme)
    {
        commitStage("prepare-native-rooms",prepareRooms);
        var number=0;
        foreach(var partition in planPartitions())
            commitStage("partition-native-room-"+(++number),partition);
        commitStage("bind-authored-programme",bindProgramme);
    }
}
