using BimInsight.Revit.Corpus;
using BimInsight.Revit.Core;

var root = Path.Combine(Path.GetTempPath(), "revit65-policy-" + Guid.NewGuid().ToString("N"));
Directory.CreateDirectory(Path.Combine(root, "source"));
var passed = 0;
void Check(bool value) { if (!value) throw new Exception("Policy assertion failed."); passed++; }
void Reject(Action call) { try { call(); } catch (ArgumentException) { passed++; return; } throw new Exception("Unsafe batch config accepted."); }
try
{
    var source = Path.Combine(root, "source", "0.rvt"); File.WriteAllText(source, "original-test-bytes");
    var config = new BatchConfig
    {
        TaskId = Guid.NewGuid().ToString("D"), SourceRoot = Path.Combine(root, "source"), OutputRoot = Path.Combine(root, "output"),
        ProgressRoot = Path.Combine(root, "progress"), RubricPath = Path.Combine(root, "rubric.json"), Models = [new() { ModelId = "model-00", SourcePath = source }]
    };
    config.Validate();
    var configPath = Path.Combine(root, "config.json");
    config.ExportRenders = false;
    JsonFiles.WriteNew(configPath, config);
    var noRenders = JsonFiles.Read<BatchConfig>(configPath);
    noRenders.Validate();
    Check(!noRenders.ExportRenders && noRenders.Models[0].SourcePath == source);
    var legacyPath = Path.Combine(root, "legacy.json");
    File.WriteAllText(legacyPath, File.ReadAllText(configPath).Replace("\"export_renders\": false,", ""));
    Check(JsonFiles.Read<BatchConfig>(legacyPath).ExportRenders);
    var privatePath = Path.Combine(root, "private-original.json");
    File.WriteAllText(privatePath, File.ReadAllText(legacyPath).TrimEnd().TrimEnd('}') + ",\n\"private_original_renders\": true\n}");
    var privateOriginal = JsonFiles.Read<BatchConfig>(privatePath);
    Check(System.Text.Json.JsonSerializer.Serialize(privateOriginal, JsonFiles.Options).Contains("\"private_original_renders\": true"));
    privateOriginal.Validate();
    privateOriginal.ExportRenders = false;
    Reject(privateOriginal.Validate);
    Check(config.RunDirectory(config.Models[0]).StartsWith(Path.Combine(root, "output", "model-00") + Path.DirectorySeparatorChar));
    Check(File.ReadAllText(source) == "original-test-bytes");
    config.Models[0].ModelId = "../escape"; Reject(config.Validate); config.Models[0].ModelId = "model-00";
    config.OutputRoot = config.SourceRoot; Reject(config.Validate); config.OutputRoot = Path.Combine(root, "output");
    config.Models[0].SourcePath = Path.Combine(root, "outside.rvt"); Reject(config.Validate); config.Models[0].SourcePath = source;
    config.Models.Add(new() { ModelId = "model-00", SourcePath = source }); Reject(config.Validate); config.Models.RemoveAt(1);
    config.TaskId = "not-a-guid"; Reject(config.Validate); config.TaskId = Guid.NewGuid().ToString("D");
    config.MaxViewsPerKind = 51; Reject(config.Validate); config.MaxViewsPerKind = 3;
    config.Validate();
    Check(!File.Exists(config.RunDirectory(config.Models[0])));
    Check(!config.ExportPlanExchange && config.BuildingStoryLevelIds.Count == 0 && config.RoofLevelId is null);
    config.ExportPlanExchange = true;
    config.BuildingStoryLevelIds = ["101", "102"]; config.RoofLevelId = "103";
    config.Validate();
    var plan = JsonFiles.Clone(config);
    Check(plan.ExportPlanExchange && plan.BuildingStoryLevelIds.SequenceEqual(["101", "102"]) && plan.RoofLevelId == "103");
    config.RoofLevelId = "102"; Reject(config.Validate); config.RoofLevelId = "103";
    config.BuildingStoryLevelIds = ["101"]; Reject(config.Validate); config.BuildingStoryLevelIds = ["101", "102"];
    config.Models.Add(new() { ModelId = "model-01", SourcePath = source }); Reject(config.Validate); config.Models.RemoveAt(1);
    if(BimInsight.Revit.Corpus.Tests.RoomZonePolicyChecks.Run()!=0)throw new Exception("Room zone regression failed.");
    if(BimInsight.Revit.Corpus.Tests.RoomEditWorkflowChecks.Run()!=0)throw new Exception("Committed room workflow regression failed.");
    if(BimInsight.Revit.Corpus.Tests.RoomIdentityPolicyChecks.Run()!=0)throw new Exception("Level/phase Room lookup regression failed.");
    if(BimInsight.Revit.Corpus.Tests.SupplementRequestPolicyChecks.Run()!=0)throw new Exception("Optional supplement target regression failed.");
    Console.WriteLine($"PASS: {passed} corpus policy checks (no Revit process).");
}
finally { Directory.Delete(root, true); }
