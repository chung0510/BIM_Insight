using System.Text.Json;

namespace BimInsight.Revit.Corpus;

internal static class SupplementRequestPolicy
{
    public static bool UnmodifiedCaptureRequested(JsonElement requests, string modelId, string expectedInputSha256)
    {
        if (!TrySelect(requests, modelId, expectedInputSha256, out var request)) return false;
        return request.TryGetProperty("capture_existing_views_only", out var value) && value.GetBoolean();
    }

    public static bool TrySelect(JsonElement requests, string modelId, string expectedInputSha256, out JsonElement request)
    {
        // New Room-only jobs intentionally have no targeted diagnostic request.
        // A declared but invalid request must still stop the run.
        if (!requests.TryGetProperty(modelId, out request)) return false;
        if (!request.TryGetProperty("expected_input_sha256", out var hash)
            || hash.ValueKind != JsonValueKind.String)
            throw new InvalidOperationException("Declared supplement target has no source fingerprint.");
        if (hash.GetString() != expectedInputSha256)
            throw new InvalidOperationException("Supplement target source hash mismatch.");
        return true;
    }
}
