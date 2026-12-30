using System.Text.Json;
using BimInsight.Revit.Corpus;

namespace BimInsight.Revit.Corpus.Tests;

internal static class SupplementRequestPolicyChecks
{
    public static int Run()
    {
        try
        {
            const string hash = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
            using var requests = JsonDocument.Parse("{\"model-61\":{\"expected_input_sha256\":\"" + hash + "\",\"targets\":[]}}");
            // Actual model-81 Room-only job has no targeted diagnostic request.
            if (SupplementRequestPolicy.TrySelect(requests.RootElement, "model-81", hash, out _))
                throw new Exception("An absent target must be reported as not requested, without inventing evidence.");
            if (!SupplementRequestPolicy.TrySelect(requests.RootElement, "model-61", hash, out var selected)
                || selected.GetProperty("targets").GetArrayLength() != 0)
                throw new Exception("An existing targeted request must still be selected.");
            bool rejected = false;
            try { SupplementRequestPolicy.TrySelect(requests.RootElement, "model-61", new string('b', 64), out _); }
            catch (InvalidOperationException) { rejected = true; }
            if (!rejected) throw new Exception("Do not suppress a requested source fingerprint mismatch.");
            using var malformed = JsonDocument.Parse("{\"model-61\":{\"targets\":[]}}");
            rejected = false;
            try { SupplementRequestPolicy.TrySelect(malformed.RootElement, "model-61", hash, out _); }
            catch (InvalidOperationException) { rejected = true; }
            if (!rejected) throw new Exception("A malformed declared target is an error, not an absent optional target.");
            using var invalid = JsonDocument.Parse("[]");
            rejected = false;
            try { SupplementRequestPolicy.TrySelect(invalid.RootElement, "model-81", hash, out _); }
            catch (InvalidOperationException) { rejected = true; }
            if (!rejected) throw new Exception("A malformed request table must fail closed.");
            using var readOnly = JsonDocument.Parse("{\"model-99\":{\"expected_input_sha256\":\"" + hash + "\",\"capture_existing_views_only\":true}}");
            if (!SupplementRequestPolicy.UnmodifiedCaptureRequested(readOnly.RootElement, "model-99", hash))
                throw new Exception("An explicitly source-bound existing-view capture must not enter the new-design branch.");
            if (SupplementRequestPolicy.UnmodifiedCaptureRequested(requests.RootElement, "model-61", hash)
                || SupplementRequestPolicy.UnmodifiedCaptureRequested(requests.RootElement, "model-81", hash))
                throw new Exception("Normal design and Room jobs must keep their declared modes.");
            rejected = false;
            try { SupplementRequestPolicy.UnmodifiedCaptureRequested(readOnly.RootElement, "model-99", new string('b', 64)); }
            catch (InvalidOperationException) { rejected = true; }
            if (!rejected) throw new Exception("Read-only mode must not bypass source verification.");
            Console.WriteLine("PASS: 8 optional supplement/source binding/mode checks; not native Revit.");
            return 0;
        }
        catch (Exception error) { Console.Error.WriteLine(error); return 1; }
    }
}
