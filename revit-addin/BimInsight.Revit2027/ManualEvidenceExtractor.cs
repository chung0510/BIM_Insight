using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using BimInsight.Revit.Core;

namespace BimInsight.Revit2027;

/// <summary>Read-only, bounded evidence. Native relationships are evidence, never a manual grade.</summary>
public static class ManualEvidenceExtractor
{
    const int Limit = 40;
    static string? Id(ElementId? id) => id is null || id == ElementId.InvalidElementId ? null : id.Value.ToString(CultureInfo.InvariantCulture);
    static object? Safe(Func<object?> read) { try { return read(); } catch (Exception error) when (error is not OutOfMemoryException) { return null; } }
    static double? Mm(double value) => double.IsFinite(value) ? Math.Round(UnitUtils.ConvertFromInternalUnits(value, UnitTypeId.Millimeters), 3) : null;
    static double? Number(Parameter? parameter) => parameter?.HasValue == true && parameter.StorageType == StorageType.Double && double.IsFinite(parameter.AsDouble()) ? parameter.AsDouble() : null;
    static double? Length(Element element, BuiltInParameter key, bool typeFallback = false)
    {
        var value = Number(element.get_Parameter(key));
        if (value is null && typeFallback) value = Number(element.Document.GetElement(element.GetTypeId())?.get_Parameter(key));
        return value is double number ? Mm(number) : null;
    }
    static string? ParameterId(Element element, BuiltInParameter key) => Id(element.get_Parameter(key)?.AsElementId());
    static double? Flag(Element element, BuiltInParameter key)
    {
        var p = element.get_Parameter(key);
        return p?.HasValue == true && p.StorageType == StorageType.Integer ? p.AsInteger() : null;
    }
    static double? Area(double value) => double.IsFinite(value) ? Math.Round(UnitUtils.ConvertFromInternalUnits(value, UnitTypeId.SquareMeters), 4) : null;
    static double?[] Point(XYZ value) => [Mm(value.X), Mm(value.Y), Mm(value.Z)];
    static double[] Direction(XYZ value) => [Math.Round(value.X, 6), Math.Round(value.Y, 6), Math.Round(value.Z, 6)];
    static Dictionary<string, object?> Row(Element e) => new()
    {
        ["element_id"] = Id(e.Id), ["unique_id"] = e.UniqueId, ["category_id"] = Id(e.Category?.Id),
        ["type_id"] = Id(e.GetTypeId()), ["level_id"] = Id(e.LevelId), ["owner_view_id"] = Id(e.OwnerViewId)
    };
    static object? Box(BoundingBoxXYZ? box) => box is null ? null : new Dictionary<string, object?>
    {
        ["min_mm"] = Point(box.Min), ["max_mm"] = Point(box.Max), ["origin_mm"] = Point(box.Transform.Origin),
        ["basis_x"] = Direction(box.Transform.BasisX), ["basis_y"] = Direction(box.Transform.BasisY), ["basis_z"] = Direction(box.Transform.BasisZ)
    };
    static object Refs(IEnumerable<ElementId> values)
    {
        var ids = values.Where(x => x != ElementId.InvalidElementId).Distinct().OrderBy(x => x.Value).ToList();
        return new { population_count = ids.Count, omitted_count = Math.Max(0, ids.Count - Limit), element_ids = ids.Take(Limit).Select(Id).ToArray() };
    }
    static string Hash(IEnumerable<string> values)
    {
        using var hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        foreach (var value in values.Order(StringComparer.Ordinal)) hash.AppendData(Encoding.UTF8.GetBytes(value + "\n"));
        return Convert.ToHexStringLower(hash.GetHashAndReset());
    }
    static string Token(string value) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(value)));
    static List<T> Elements<T>(Document doc) where T : Element => new FilteredElementCollector(doc).OfClass(typeof(T)).WhereElementIsNotElementType().Cast<T>().OrderBy(x => x.Id.Value).ToList();
    static List<Element> Category(Document doc, BuiltInCategory category) => new FilteredElementCollector(doc).OfCategory(category).WhereElementIsNotElementType().OrderBy(x => x.Id.Value).ToList();
    static List<Element> Physical(Document doc) => new FilteredElementCollector(doc).WhereElementIsNotElementType()
        .Where(e => !e.ViewSpecific && e.Category?.CategoryType == CategoryType.Model
            && e is not (SpatialElement or Level or Grid or ReferencePlane or BasePoint))
        .OrderBy(e => e.Id.Value).ToList();
    static Dictionary<string, object?> PhysicalRow(Element e)
    {
        var row = Row(e);
        row["unique_id_sha256"] = Token(e.UniqueId);
        row["bounds_mm"] = Safe(() => Box(e.get_BoundingBox(null)));
        row["placement_mm"] = Safe(() => e.Location is LocationPoint point ? Point(point.Point) : e.Location is LocationCurve line
            ? new[] { Point(line.Curve.GetEndPoint(0)), Point(line.Curve.GetEndPoint(1)) } : null);
        row["rotation_rad"] = Safe(() => e.Location is LocationPoint p ? Math.Round(p.Rotation, 6) : null);
        return row;
    }
    static string GeometryDescriptor(Element e)
    {
        // A coarse placement signature detects reset-GUID copies; it does not establish geometric equivalence.
        var box = e.get_BoundingBox(null);
        var coords = box is null ? "unavailable" : string.Join(",", Point(box.Min).Concat(Point(box.Max)).Select(v => v?.ToString("0.###", CultureInfo.InvariantCulture) ?? "null"));
        return Id(e.Category?.Id) + "|" + e.GetType().Name + "|" + coords;
    }

    public static ManualEvidence Read(Document doc)
    {
        var result = new ManualEvidence
        {
            CriterionSections = new()
            {
                ["D25"] = ["sheets", "viewports"], ["D26"] = ["dimensions", "annotations", "views"],
                ["D27"] = ["tags", "text_notes", "annotations"], ["D28"] = ["views", "types", "envelope"],
                ["D29"] = ["views", "levels", "doors", "stairs"], ["D30"] = ["schedules", "doors", "rooms"],
                ["D31"] = ["sheets", "views", "schedules"], ["M29"] = ["levels", "rooms", "views"],
                ["M30"] = ["envelope", "warnings"], ["M31"] = ["doors", "rooms"], ["M32"] = ["stairs", "warnings"],
                ["M33"] = ["types", "envelope", "doors"], ["M34"] = ["views", "warnings"]
            },
            Limitations =
            [
                "Evidence supports review; it does not award manual points or establish compliance with an assignment.",
                "Fields ending _mm use millimetres, _m2 square metres; value_internal retains native dimension units and must not be interpreted as millimetres. Directions are unit vectors; bounds are coarse extents, not verified clashes.",
                "Complete refers to the section population successfully read. Every bounded nested list gives its own omissions.",
                "A null optional attribute is unavailable or unsupported; a captured row does not imply every API attribute is available.",
                "Door width/height are nominal native parameters. Clear opening and a swing swept volume are not inferred.",
                "Viewport rectangle overlaps are layout candidates; graphical content, labels and intentional overlaps need rendered review.",
                "Names, text content, author and project information are excluded from this evidence block. Raw inventory is private."
            ]
        };
        void Capture<T>(string key, Func<List<T>> population, Func<T, Dictionary<string, object?>> read)
        {
            try { result.Sections[key] = ManualEvidenceSection.Capture(population(), read, Limit); }
            catch (Exception error) when (error is not OutOfMemoryException)
            {
                result.Sections[key] = new() { Complete = false, ReadErrorCount = 1, SampleLimit = Limit, Errors = [error.GetType().Name], Summary = new() { ["population_available"] = false } };
            }
        }
        var views = Elements<View>(doc).Where(v => !v.IsTemplate).ToList();
        var viewports = Elements<Viewport>(doc);
        var dimensions = Elements<Dimension>(doc);
        var texts = Elements<TextNote>(doc);
        var tags = Elements<IndependentTag>(doc);
        var schedules = views.OfType<ViewSchedule>().Where(v => !v.IsTitleblockRevisionSchedule).ToList();
        var warnings = doc.GetWarnings().ToList();
        var physical = Physical(doc);
        result.Identity = ReadPhysicalIdentity(doc, physical);

        Capture("sheets", () => views.OfType<ViewSheet>().Where(s => !s.IsPlaceholder).ToList(), sheet =>
        {
            var row = Row(sheet);
            var outline = sheet.Outline;
            var placed = viewports.Where(v => v.SheetId == sheet.Id).ToList();
            var boxes = placed.Select(v => v.GetBoxOutline()).ToList();
            var overlap = 0; var outside = 0;
            for (var i = 0; i < boxes.Count; i++)
            {
                var a = boxes[i];
                if (a.MinimumPoint.X < outline.Min.U || a.MinimumPoint.Y < outline.Min.V || a.MaximumPoint.X > outline.Max.U || a.MaximumPoint.Y > outline.Max.V) outside++;
                for (var j = i + 1; j < boxes.Count; j++)
                {
                    var b = boxes[j];
                    if (Math.Min(a.MaximumPoint.X, b.MaximumPoint.X) > Math.Max(a.MinimumPoint.X, b.MinimumPoint.X) + 1e-6
                        && Math.Min(a.MaximumPoint.Y, b.MaximumPoint.Y) > Math.Max(a.MinimumPoint.Y, b.MinimumPoint.Y) + 1e-6) overlap++;
                }
            }
            row["width_mm"] = Mm(outline.Max.U - outline.Min.U); row["height_mm"] = Mm(outline.Max.V - outline.Min.V);
            row["outline_mm"] = new[] { new[] { Mm(outline.Min.U), Mm(outline.Min.V) }, new[] { Mm(outline.Max.U), Mm(outline.Max.V) } };
            row["viewport_ids"] = Refs(placed.Select(v => v.Id)); row["viewport_overlap_pair_count"] = overlap; row["viewport_outside_sheet_count"] = outside;
            var blocks = new FilteredElementCollector(doc, sheet.Id).OfCategory(BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().ToList();
            row["titleblock_count"] = blocks.Count;
            row["titleblocks"] = ManualEvidenceSection.Capture(blocks, e => { var b = Row(e); b["bounds_mm"] = Box(e.get_BoundingBox(sheet)); return b; }, Limit);
            row["schedule_instance_ids"] = Refs(new FilteredElementCollector(doc, sheet.Id).OfClass(typeof(ScheduleSheetInstance)).Select(x => x.Id));
            return row;
        });
        Capture("viewports", () => viewports, viewport =>
        {
            var row = Row(viewport); row["sheet_id"] = Id(viewport.SheetId); row["view_id"] = Id(viewport.ViewId);
            var box = viewport.GetBoxOutline();
            row["box_min_mm"] = Point(box.MinimumPoint); row["box_max_mm"] = Point(box.MaximumPoint);
            row["label_bounds_mm"] = Safe(() =>
            {
                var b = viewport.GetLabelOutline(); var min = b.MinimumPoint; var max = b.MaximumPoint;
                return min.X <= max.X && min.Y <= max.Y && min.Z <= max.Z
                    ? new[] { Point(min), Point(max) } : null;
            });
            row["rotation"] = viewport.Rotation.ToString(); return row;
        });
        Capture("views", () => views.Where(v => v is not ViewSheet && v is not ViewSchedule).ToList(), view =>
        {
            var row = Row(view); row["view_type"] = view.ViewType.ToString(); row["scale"] = view.Scale;
            row["generating_level_id"] = Id(view.GenLevel?.Id); row["template_id"] = Id(view.ViewTemplateId);
            row["primary_view_id"] = Id(view.GetPrimaryViewId()); row["dependent_view_ids"] = Refs(view.GetDependentViewIds());
            row["crop_active"] = Safe(() => view.CropBoxActive); row["crop_bounds_mm"] = Safe(() => Box(view.CropBox));
            row["view_direction"] = Safe(() => Direction(view.ViewDirection)); row["origin_mm"] = Safe(() => Point(view.Origin));
            row["phase_id"] = Safe(() => ParameterId(view, BuiltInParameter.VIEW_PHASE));
            row["section_reference_ids"] = Safe(() => Refs(view.GetReferenceSections()));
            row["elevation_reference_ids"] = Safe(() => Refs(view.GetReferenceElevations()));
            row["callout_reference_ids"] = Safe(() => Refs(view.GetReferenceCallouts()));
            row["placed_sheet_ids"] = Refs(viewports.Where(v => v.ViewId == view.Id).Select(v => v.SheetId));
            if (view is ViewPlan plan)
                row["view_range"] = Safe(() => { using var range = plan.GetViewRange(); return new[] { PlanViewPlane.TopClipPlane, PlanViewPlane.CutPlane, PlanViewPlane.BottomClipPlane, PlanViewPlane.ViewDepthPlane }.Select(p => new { plane = p.ToString(), level_id = Id(range.GetLevelId(p)), offset_mm = Mm(range.GetOffset(p)) }).ToArray(); });
            return row;
        });
        Capture("annotations", () => views.Where(v => v is not ViewSchedule).ToList(), view =>
        {
            var row = Row(view); row["dimension_count"] = dimensions.Count(e => e.OwnerViewId == view.Id);
            row["text_note_count"] = texts.Count(e => e.OwnerViewId == view.Id); row["tag_count"] = tags.Count(e => e.OwnerViewId == view.Id);
            row["orphan_tag_count"] = tags.Count(e => e.OwnerViewId == view.Id && e.IsOrphaned); return row;
        });
        Capture("dimensions", () => dimensions, dimension =>
        {
            var row = Row(dimension); row["segment_count"] = dimension.NumberOfSegments;
            row["value_internal"] = Safe(() => dimension.Value); row["has_value_override"] = Safe(() => !string.IsNullOrEmpty(dimension.ValueOverride));
            row["has_prefix_suffix"] = Safe(() => !string.IsNullOrEmpty(dimension.Prefix) || !string.IsNullOrEmpty(dimension.Suffix));
            row["segment_override_count"] = dimension.Segments.Cast<DimensionSegment>().Count(s => !string.IsNullOrEmpty(s.ValueOverride));
            row["referenced_element_ids"] = Refs(dimension.References.Cast<Reference>().Select(r => r.ElementId));
            row["bounds_mm"] = Safe(() => Box(dimension.get_BoundingBox(doc.GetElement(dimension.OwnerViewId) as View))); return row;
        });
        Capture("tags", () => tags, tag =>
        {
            var row = Row(tag); row["is_orphaned"] = tag.IsOrphaned; row["has_leader"] = tag.HasLeader;
            row["tagged_element_ids"] = Refs(tag.GetTaggedLocalElementIds()); row["position_mm"] = Point(tag.TagHeadPosition);
            row["orientation"] = tag.TagOrientation.ToString(); return row;
        });
        Capture("text_notes", () => texts, text =>
        {
            var row = Row(text); row["character_count"] = text.Text?.Length ?? 0; row["width_mm"] = Mm(text.Width);
            row["position_mm"] = Point(text.Coord); row["bounds_mm"] = Safe(() => Box(text.get_BoundingBox(doc.GetElement(text.OwnerViewId) as View)));
            row["text_size_mm"] = Length(doc.GetElement(text.GetTypeId()), BuiltInParameter.TEXT_SIZE); return row;
        });
        Capture("schedules", () => schedules, schedule =>
        {
            var row = Row(schedule); var definition = schedule.Definition; using var table = schedule.GetTableData();
            using var body = table.GetSectionData(SectionType.Body);
            row["category_id"] = Id(definition.CategoryId); row["field_count"] = definition.GetFieldCount();
            row["filter_count"] = definition.GetFilterCount(); row["body_row_count"] = body.NumberOfRows; row["body_column_count"] = body.NumberOfColumns;
            row["is_itemized"] = definition.IsItemized;
            row["fields"] = ManualEvidenceSection.Capture(definition.GetFieldOrder().ToList(), fieldId =>
            {
                using var field = definition.GetField(fieldId);
                return new() { ["field_id"] = fieldId.IntegerValue, ["parameter_id"] = Id(field.ParameterId), ["field_type"] = field.FieldType.ToString(), ["hidden"] = field.IsHidden, ["calculated"] = field.IsCalculatedField };
            }, Limit);
            var cells = Math.Max(0, body.NumberOfRows) * (long)Math.Max(0, body.NumberOfColumns);
            var cellLimit = Math.Min(cells, 4000); var populated = 0;
            for (long i = 0; i < cellLimit && body.NumberOfColumns > 0; i++)
                if (!string.IsNullOrWhiteSpace(schedule.GetCellText(SectionType.Body, body.FirstRowNumber + (int)(i / body.NumberOfColumns), body.FirstColumnNumber + (int)(i % body.NumberOfColumns)))) populated++;
            row["body_cell_population"] = cells; row["body_cells_scanned"] = cellLimit; row["populated_cells_in_scanned_scope"] = populated;
            row["body_cells_omitted"] = cells - cellLimit;
            row["placed_sheet_ids"] = Refs(Elements<ScheduleSheetInstance>(doc).Where(s => s.ScheduleId == schedule.Id).Select(s => s.OwnerViewId)); return row;
        });
        Capture("levels", () => Elements<Level>(doc), level =>
        {
            var row = Row(level); row["elevation_mm"] = Mm(level.Elevation); row["project_elevation_mm"] = Mm(level.ProjectElevation);
            row["is_building_story"] = Flag(level, BuiltInParameter.LEVEL_IS_BUILDING_STORY); return row;
        });
        Capture("rooms", () => Category(doc, BuiltInCategory.OST_Rooms).OfType<Room>().ToList(), room =>
        {
            var row = Row(room); row["area_m2"] = Area(room.Area); row["has_name"] = !string.IsNullOrWhiteSpace(room.Name);
            row["has_number"] = !string.IsNullOrWhiteSpace(room.Number); row["bounds_mm"] = Box(room.get_BoundingBox(null));
            row["phase_id"] = Safe(() => ParameterId(room, BuiltInParameter.ROOM_PHASE));
            row["boundary_element_ids"] = Safe(() => { using var options = new SpatialElementBoundaryOptions(); return Refs(room.GetBoundarySegments(options)?.SelectMany(x => x).Select(s => s.ElementId) ?? []); }); return row;
        });
        Capture("doors", () => Category(doc, BuiltInCategory.OST_Doors).OfType<FamilyInstance>().ToList(), door =>
        {
            var row = Row(door); row["host_id"] = Id(door.Host?.Id); row["width_mm"] = Length(door, BuiltInParameter.DOOR_WIDTH, true);
            row["height_mm"] = Length(door, BuiltInParameter.DOOR_HEIGHT, true); row["sill_height_mm"] = Length(door, BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM);
            row["clear_opening_width_mm"] = null; row["clear_opening_status"] = "not_exposed_by_builtin_parameter";
            row["hand_flipped"] = door.HandFlipped; row["facing_flipped"] = door.FacingFlipped; row["mirrored"] = door.Mirrored;
            row["hand_direction"] = Direction(door.HandOrientation); row["facing_direction"] = Direction(door.FacingOrientation);
            row["swing_evidence"] = "orientation_only_swing_arc_not_measured";
            row["from_room_id"] = Safe(() => Id(door.FromRoom?.Id)); row["to_room_id"] = Safe(() => Id(door.ToRoom?.Id));
            row["created_phase_id"] = Id(door.CreatedPhaseId); row["demolished_phase_id"] = Id(door.DemolishedPhaseId);
            row["design_option_id"] = Id(door.DesignOption?.Id); row["bounds_mm"] = Box(door.get_BoundingBox(null)); return row;
        });
        Capture("stairs", () => Category(doc, BuiltInCategory.OST_Stairs), element =>
        {
            var row = Row(element); row["base_level_id"] = ParameterId(element, BuiltInParameter.STAIRS_BASE_LEVEL_PARAM);
            row["top_level_id"] = ParameterId(element, BuiltInParameter.STAIRS_TOP_LEVEL_PARAM);
            row["base_offset_mm"] = Length(element, BuiltInParameter.STAIRS_BASE_OFFSET); row["top_offset_mm"] = Length(element, BuiltInParameter.STAIRS_TOP_OFFSET);
            row["bounds_mm"] = Box(element.get_BoundingBox(null));
            if (element is Stairs stairs)
            {
                row["base_elevation_mm"] = Mm(stairs.BaseElevation); row["top_elevation_mm"] = Mm(stairs.TopElevation);
                row["actual_riser_count"] = stairs.ActualRisersNumber; row["desired_riser_count"] = stairs.DesiredRisersNumber;
                row["riser_height_mm"] = Mm(stairs.ActualRiserHeight); row["tread_depth_mm"] = Mm(stairs.ActualTreadDepth);
                row["landing_ids"] = Refs(stairs.GetStairsLandings()); row["railing_ids"] = Refs(stairs.GetAssociatedRailings());
                row["runs"] = ManualEvidenceSection.Capture(stairs.GetStairsRuns().Select(doc.GetElement).OfType<StairsRun>().ToList(), run =>
                {
                    var r = Row(run); r["base_elevation_mm"] = Mm(run.BaseElevation); r["top_elevation_mm"] = Mm(run.TopElevation);
                    r["riser_count"] = run.ActualRisersNumber; r["tread_count"] = run.ActualTreadsNumber; r["width_mm"] = Mm(run.ActualRunWidth); return r;
                }, Limit);
            }
            else row["native_stairs_api_available"] = false;
            row["warning_element_ids"] = Refs(warnings.Where(w => w.GetFailingElements().Contains(element.Id)).SelectMany(w => w.GetFailingElements())); return row;
        });
        var envelope = physical.Where(e => e is Wall or Floor or RoofBase).ToList();
        Capture("envelope", () => envelope, element =>
        {
            var row = Row(element); row["native_class"] = element.GetType().Name; row["bounds_mm"] = Box(element.get_BoundingBox(null));
            row["joined_element_ids"] = Safe(() => Refs(JoinGeometryUtils.GetJoinedElements(doc, element)));
            row["material_ids"] = Refs(element.GetMaterialIds(false));
            row["warning_element_ids"] = Refs(warnings.Where(w => w.GetFailingElements().Contains(element.Id)).SelectMany(w => w.GetFailingElements()));
            row["geometry_gap_check"] = "not_performed_bbox_is_not_clash_or_contact_evidence";
            if (element is Wall wall) { row["width_mm"] = Mm(wall.Width); row["join_allowed_start"] = WallUtils.IsWallJoinAllowedAtEnd(wall, 0); row["join_allowed_end"] = WallUtils.IsWallJoinAllowedAtEnd(wall, 1); }
            row["has_geometry"] = Safe(() => { using var options = new Options { DetailLevel = ViewDetailLevel.Coarse }; using var geometry = element.get_Geometry(options); return geometry?.Any() == true; }); return row;
        });
        Capture("types", () => physical.Select(e => e.GetTypeId()).Where(id => id != ElementId.InvalidElementId).Distinct().Select(doc.GetElement).Where(e => e is not null).ToList(), type =>
        {
            var row = Row(type); row["native_class"] = type.GetType().Name; row["instance_count"] = physical.Count(e => e.GetTypeId() == type.Id);
            row["material_ids"] = Refs(type.GetMaterialIds(false));
            if (type is FamilySymbol symbol) { row["family_id"] = Id(symbol.Family.Id); row["is_in_place"] = symbol.Family.IsInPlace; row["family_category_id"] = Id(symbol.Family.FamilyCategory?.Id); }
            if (type is HostObjAttributes host)
            {
                using var structure = host.GetCompoundStructure();
                row["compound_layers"] = structure is null ? null : ManualEvidenceSection.Capture(structure.GetLayers().ToList(), layer => new()
                { ["function"] = layer.Function.ToString(), ["width_mm"] = Mm(layer.Width), ["material_id"] = Id(layer.MaterialId) }, Limit);
            }
            return row;
        });
        Capture("warnings", () => warnings, warning => new()
        {
            ["failure_definition_guid"] = warning.GetFailureDefinitionId().Guid.ToString("D"), ["severity"] = warning.GetSeverity().ToString(),
            ["failing_element_ids"] = Refs(warning.GetFailingElements()), ["additional_element_ids"] = Refs(warning.GetAdditionalElements())
        });
        foreach (var kind in views.GroupBy(v => v.ViewType.ToString())) result.Sections["views"].Summary["count_" + kind.Key] = kind.Count();
        result.Sections["annotations"].Summary = new() { ["dimension_count"] = dimensions.Count, ["text_note_count"] = texts.Count, ["tag_count"] = tags.Count };
        return result;
    }

    public static Dictionary<string, object?> ReadPhysicalIdentity(Document doc) => ReadPhysicalIdentity(doc, Physical(doc));
    static Dictionary<string, object?> ReadPhysicalIdentity(Document doc, List<Element> physical)
    {
        var geometryRows = new List<string>(); var geometryErrors = 0;
        foreach (var e in physical)
        {
            try { geometryRows.Add(GeometryDescriptor(e)); }
            catch (Exception error) when (error is not OutOfMemoryException) { geometryErrors++; }
        }
        using var version = Document.GetDocumentVersion(doc);
        return new()
        {
            ["document_version_guid"] = version.VersionGUID.ToString("D"), ["document_save_number"] = version.NumberOfSaves,
            ["physical_element_count"] = physical.Count, ["physical_unique_id_sha256"] = Hash(physical.Select(e => e.UniqueId)),
            ["geometry_placement_sha256"] = Hash(geometryRows), ["geometry_descriptor_count"] = geometryRows.Count,
            ["geometry_read_error_count"] = geometryErrors, ["geometry_signature_kind"] = "category_class_bbox_mm_rounded_0.001_v1",
            ["category_counts"] = physical.GroupBy(e => Id(e.Category?.Id) ?? "none").ToDictionary(g => g.Key, g => g.Count()),
            ["type_counts"] = physical.GroupBy(e => Id(e.GetTypeId()) ?? "none").ToDictionary(g => g.Key, g => g.Count())
        };
    }

    public static object ReadPrivateInventory(Document doc)
    {
        var physical = Physical(doc);
        var captured = ManualEvidenceSection.Capture(physical.Take(100_000).ToList(), PhysicalRow, 200);
        // Private inventories are streamed separately from the bounded ML samples so near-copy detection can compare GUID sets.
        var descriptors = new List<object>(); var errors = 0;
        foreach (var e in physical.Take(100_000))
        {
            try { descriptors.Add(new { element_id = Id(e.Id), unique_id_sha256 = Token(e.UniqueId), geometry_descriptor = GeometryDescriptor(e), category_id = Id(e.Category?.Id), type_id = Id(e.GetTypeId()) }); }
            catch (Exception error) when (error is not OutOfMemoryException) { errors++; }
        }
        return new
        {
            schema = "bim_insight_revit65_private_inventory_v1", privacy = "private_raw_research_do_not_train_or_publish",
            source_path = doc.PathName, title = doc.Title, physical_population_count = physical.Count,
            physical_descriptor_count = descriptors.Count, physical_omitted_count = physical.Count - descriptors.Count,
            physical_read_error_count = errors, physical_descriptor_limit = 100_000, physical_descriptors = descriptors,
            bounded_physical_details = captured,
            views = Elements<View>(doc).Select(v => new { element_id = Id(v.Id), unique_id = v.UniqueId, name = v.Name, view_type = v.ViewType.ToString(), is_template = v.IsTemplate }),
            warnings = doc.GetWarnings().Select(w => new { guid = w.GetFailureDefinitionId().Guid, description = w.GetDescriptionText(), ids = w.GetFailingElements().Select(Id).ToArray() })
        };
    }
}
