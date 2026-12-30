using System.Globalization;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;

namespace BimInsight.Revit.Corpus;

/// <summary>Full private population, read-only; phase validity is separate from grades.</summary>
public static class ScopeEvidence
{
    static string? Id(ElementId? id) => id is null || id == ElementId.InvalidElementId ? null : id.Value.ToString(CultureInfo.InvariantCulture);
    static double? Mm(double value) => double.IsFinite(value) ? Math.Round(UnitUtils.ConvertFromInternalUnits(value, UnitTypeId.Millimeters), 3) : null;
    static double?[] Point(XYZ p) => [Mm(p.X), Mm(p.Y), Mm(p.Z)];
    static string? RoomPhase(Room room)
    {
        foreach (var key in new[] { BuiltInParameter.ROOM_PHASE_ID, BuiltInParameter.ROOM_PHASE })
        {
            var p = room.get_Parameter(key);
            if (p?.HasValue == true && p.StorageType == StorageType.ElementId)
            {
                var phase = Id(p.AsElementId());
                if (phase is not null) return phase;
            }
        }
        throw new InvalidOperationException("No native room phase reference was readable.");
    }

    public static object Read(Document doc, string sourceSha256)
    {
        var errors = new List<string>();
        var phases = new List<object>();
        var phaseIds = new List<ElementId>();
        var options = new List<object>();
        try
        {
            foreach (Phase phase in doc.Phases)
            {
                phases.Add(new { id = Id(phase.Id), name = phase.Name, order = phases.Count });
                phaseIds.Add(phase.Id);
            }
        }
        catch (Exception error) when (error is not OutOfMemoryException) { errors.Add("phases:" + error.GetType().Name); }
        try
        {
            foreach (DesignOption option in new FilteredElementCollector(doc).OfClass(typeof(DesignOption)))
                options.Add(new { id = Id(option.Id), name = option.Name, is_primary = option.IsPrimary });
        }
        catch (Exception error) when (error is not OutOfMemoryException) { errors.Add("design_options:" + error.GetType().Name); }

        var population = new FilteredElementCollector(doc).WhereElementIsNotElementType()
            .Where(e => e is Room || (!e.ViewSpecific && e.Category?.CategoryType == CategoryType.Model
                && e is not (SpatialElement or Level or Grid or ReferencePlane or BasePoint)))
            .OrderBy(e => e.Id.Value).ToList();
        var elements = new List<Dictionary<string, object?>>();
        var rooms = new List<Dictionary<string, object?>>();
        foreach (var element in population)
        {
            var rowErrors = new List<string>();
            object? Get(string key, Func<object?> read)
            {
                try { return read(); }
                catch (Exception error) when (error is not OutOfMemoryException) { rowErrors.Add(key + ":" + error.GetType().Name); return null; }
            }
            var hasPhases = Get("has_phases", () => element.HasPhases());
            var row = new Dictionary<string, object?>
            {
                ["element_id"] = Id(element.Id), ["unique_id"] = element.UniqueId,
                ["category_id"] = Id(element.Category?.Id), ["category"] = element.Category?.Name,
                ["class"] = element.GetType().Name, ["level_id"] = Id(element.LevelId),
                ["has_phases"] = hasPhases,
                ["created_phase_id"] = Equals(hasPhases, true) ? Get("created_phase_id", () => Id(element.CreatedPhaseId)) : null,
                ["demolished_phase_id"] = Equals(hasPhases, true) ? Get("demolished_phase_id", () => Id(element.DemolishedPhaseId)) : null,
                ["design_option_id"] = Get("design_option_id", () => Id(element.DesignOption?.Id)),
                ["room_phase_id"] = element is Room room ? Get("room_phase_id", () => RoomPhase(room)) : null,
                ["errors"] = rowErrors
            };
            if (Equals(hasPhases, true))
            {
                var statuses = new Dictionary<string, object?>();
                foreach (var phaseId in phaseIds)
                    statuses[Id(phaseId)!] = Get("phase_status_" + Id(phaseId), () => element.GetPhaseStatus(phaseId).ToString());
                row["status_by_phase_id"] = statuses;
            }
            elements.Add(row);
            if (element is Room r)
            {
                var roomRow = new Dictionary<string, object?>(row)
                {
                    ["name"] = Get("room_name", () => r.Name), ["number"] = Get("room_number", () => r.Number),
                    ["area_m2"] = Get("room_area", () => double.IsFinite(r.Area) ? Math.Round(UnitUtils.ConvertFromInternalUnits(r.Area, UnitTypeId.SquareMeters), 4) : null),
                    ["location_mm"] = Get("room_location", () => r.Location is LocationPoint p ? Point(p.Point) : null)
                };
                rooms.Add(roomRow);
            }
        }
        var levels = new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>().OrderBy(l => l.Elevation)
            .Select(l => new { id = Id(l.Id), name = l.Name, elevation_mm = Mm(l.Elevation),
                building_story = l.get_Parameter(BuiltInParameter.LEVEL_IS_BUILDING_STORY)?.AsInteger() }).ToList();
        var views = new List<object>();
        foreach (View view in new FilteredElementCollector(doc).OfClass(typeof(View)).Cast<View>().Where(v => !v.IsTemplate))
        {
            try
            {
                views.Add(new { id = Id(view.Id), name = view.Name, view_type = view.ViewType.ToString(),
                    level_id = Id(view.GenLevel?.Id), phase_id = Id(view.get_Parameter(BuiltInParameter.VIEW_PHASE)?.AsElementId()),
                    phase_filter_id = Id(view.get_Parameter(BuiltInParameter.VIEW_PHASE_FILTER)?.AsElementId()) });
            }
            catch (Exception error) when (error is not OutOfMemoryException) { errors.Add("view_" + Id(view.Id) + ":" + error.GetType().Name); }
        }
        return new { schema = "bim_insight_revit65_scope_evidence_v1", source_sha256 = sourceSha256,
            population_count = population.Count, scanned_count = elements.Count, read_errors = errors,
            phases, design_options = options, elements, rooms, levels, views,
            private_original_metadata = true, grades_produced = false,
            population_definition = "All non-view-specific model-category instances excluding spatial/datum/base points, plus all native Rooms; no sampling.",
            limitation = "Phase/option population is evidence, not confirmation of room purpose, correct detailing, student explanation or full brief compliance." };
    }
}
