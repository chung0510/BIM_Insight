using System.Globalization;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;

namespace BimInsight.Revit.Corpus;

/// <summary>Private native observations for a separate calculator; never includes grades.</summary>
public static class AuditInputs
{
    const int Limit = 100_000;
    static string? Id(ElementId? id) => id is null || id == ElementId.InvalidElementId ? null : id.Value.ToString(CultureInfo.InvariantCulture);
    static double Finite(double number) => double.IsFinite(number) ? number : throw new InvalidOperationException("Nonfinite native measurement.");
    static double[] Point(XYZ p) => [Finite(p.X),Finite(p.Y),Finite(p.Z)];
    static object? Bounds(Element e)
    {
        var b=e.get_BoundingBox(null);
        return b is null ? null : new {min_internal=Point(b.Min),max_internal=Point(b.Max)};
    }
    static double Area(Element e)
    {
        var p = e.get_Parameter(BuiltInParameter.HOST_AREA_COMPUTED);
        return p?.HasValue == true && p.StorageType == StorageType.Double ? Finite(p.AsDouble()) : throw new InvalidOperationException("Floor area unavailable.");
    }
    static double Dimension(Document doc, Element e, BuiltInParameter key)
    {
        var p = e.get_Parameter(key);
        if (p?.HasValue != true) p = doc.GetElement(e.GetTypeId())?.get_Parameter(key);
        return p?.HasValue == true && p.StorageType == StorageType.Double ? Finite(p.AsDouble()) : throw new InvalidOperationException("Opening dimension unavailable.");
    }

    public static object Read(Document doc, string sourceSha256)
    {
        var tables = new Dictionary<string, object>();
        IEnumerable<Element> Class<T>() where T : Element => new FilteredElementCollector(doc).OfClass(typeof(T)).WhereElementIsNotElementType();
        IEnumerable<Element> Category(BuiltInCategory category) => new FilteredElementCollector(doc).OfCategory(category).WhereElementIsNotElementType();
        void Capture(string name, Func<IEnumerable<Element>> collect, Action<Element, Dictionary<string, object?>, Func<string, Func<object?>, object?>>? fields = null)
        {
            var rows = new List<Dictionary<string, object?>>();
            int? population = null; string? collectionError = null;
            try
            {
                var items = collect().OrderBy(e => e.Id.Value).ToList(); population = items.Count;
                foreach (var e in items.Take(Limit))
                {
                    var errors = new Dictionary<string, string>();
                    object? Get(string key, Func<object?> read)
                    {
                        try { return read(); }
                        catch (Exception error) when (error is not OutOfMemoryException) { errors[key] = error.GetType().Name; return null; }
                    }
                    var row = new Dictionary<string, object?> { ["element_id"] = Id(e.Id), ["errors"] = errors };
                    fields?.Invoke(e, row, Get); rows.Add(row);
                }
            }
            catch (Exception error) when (error is not OutOfMemoryException) { collectionError = error.GetType().Name; }
            tables[name] = new { population_count = population, scanned_count = rows.Count,
                omitted_count = population.HasValue ? Math.Max(0, population.Value - rows.Count) : (int?)null, read_error = collectionError, rows };
        }
        Capture("views", () => Class<View>().Cast<View>().Where(v => !v.IsTemplate), (e,r,g) =>
        {
            var view = (View)e;
            r["view_type"] = view.ViewType.ToString(); r["name"] = g("name", () => view.Name);
            r["generating_level_id"] = g("generating_level_id", () => Id(view.GenLevel?.Id));
            r["scale"] = new[] { ViewType.FloorPlan,ViewType.CeilingPlan,ViewType.Elevation,ViewType.Section,ViewType.Detail }.Contains(view.ViewType)
                ? g("scale", () => view.Scale) : null;
        });
        Capture("sheets", () => Class<ViewSheet>().Cast<ViewSheet>().Where(s => !s.IsPlaceholder), (e,r,g) =>
        {
            var sheet = (ViewSheet)e;
            r["name"] = g("name", () => sheet.Name); r["number"] = g("number", () => sheet.SheetNumber);
            r["titleblock_count"] = g("titleblock_count", () => new FilteredElementCollector(doc,sheet.Id).OfCategory(BuiltInCategory.OST_TitleBlocks).WhereElementIsNotElementType().GetElementCount());
        });
        Capture("viewports", () => Class<Viewport>(), (e,r,g) =>
        {
            var v=(Viewport)e;r["sheet_id"]=Id(v.SheetId);r["view_id"]=Id(v.ViewId);
            r["bounds_internal"]=g("bounds_internal",()=>{var b=v.GetBoxOutline();return new {min_internal=Point(b.MinimumPoint),max_internal=Point(b.MaximumPoint)};});
            r["label_bounds_internal"]=g("label_bounds_internal",()=>{var b=v.GetLabelOutline();return new {min_internal=Point(b.MinimumPoint),max_internal=Point(b.MaximumPoint)};});
            r["label_line_length_internal"]=g("label_line_length_internal",()=>Finite(v.LabelLineLength));
            r["label_offset_internal"]=g("label_offset_internal",()=>Point(v.LabelOffset));
        });
        Capture("schedules", () => Class<ViewSchedule>().Cast<ViewSchedule>().Where(s => !s.IsTemplate && !s.IsTitleblockRevisionSchedule),
            (e,r,g) => r["category_id"]=g("category_id",()=>Id(((ViewSchedule)e).Definition.CategoryId)));
        Capture("schedule_placements", () => Class<ScheduleSheetInstance>(), (e,r,g) =>
        { r["owner_view_id"]=Id(e.OwnerViewId);r["schedule_id"]=g("schedule_id",()=>Id(((ScheduleSheetInstance)e).ScheduleId)); });
        Capture("dimensions", () => Class<Autodesk.Revit.DB.Dimension>(), (e,r,g) =>
        {
            var d=(Autodesk.Revit.DB.Dimension)e;r["owner_view_id"]=Id(e.OwnerViewId);r["type_id"]=Id(e.GetTypeId());
            r["value_internal"]=g("value_internal",()=>d.Value is double v?Finite(v):null);
            r["value_override"]=g("value_override",()=>d.ValueOverride);
            r["references_available"]=g("references_available",()=>d.AreReferencesAvailable);
            r["reference_element_ids"]=g("reference_element_ids",()=>d.References.Cast<Reference>().Select(x=>Id(x.ElementId)).ToArray());
            r["segments"]=g("segments",()=>d.Segments.Cast<DimensionSegment>().Select(s=>new {value_internal=s.Value is double v?(double?)Finite(v):null,value_override=s.ValueOverride}).ToArray());
        });
        Capture("text_notes", () => Class<TextNote>(), (e,r,g) =>
        {
            r["owner_view_id"]=Id(e.OwnerViewId);r["type_id"]=Id(e.GetTypeId());
            r["paper_text_size_internal"]=g("paper_text_size_internal",()=>{var p=doc.GetElement(e.GetTypeId())?.get_Parameter(BuiltInParameter.TEXT_SIZE);return p?.HasValue==true?(double?)Finite(p.AsDouble()):null;});
        });
        Capture("tags", () => Class<IndependentTag>(), (e,r,g) =>
        { r["owner_view_id"]=Id(e.OwnerViewId);r["is_orphaned"]=g("is_orphaned",()=>((IndependentTag)e).IsOrphaned); });
        Capture("levels", () => Class<Level>(), (e,r,g) =>
        {
            var level=(Level)e;
            r["project_elevation_internal"]=g("project_elevation_internal",()=>Finite(level.ProjectElevation));
            r["is_building_story"]=g("is_building_story",()=>
            { var p=level.get_Parameter(BuiltInParameter.LEVEL_IS_BUILDING_STORY);return p?.HasValue==true && p.StorageType==StorageType.Integer?p.AsInteger():null; });
        });
        Capture("grids", () => Class<Grid>());
        void Materials(Element e, Dictionary<string,object?> r, Func<string,Func<object?>,object?> g)
        {
            r["material_ids"]=g("material_ids",()=>e.GetMaterialIds(false).Select(Id).ToArray());r["type_id"]=Id(e.GetTypeId());
            r["bounds_internal"]=g("bounds_internal",()=>Bounds(e));
            r["joined_element_ids"]=g("joined_element_ids",()=>JoinGeometryUtils.GetJoinedElements(doc,e).Select(Id).ToArray());
        }
        Capture("walls", () => Class<Wall>(), (e,r,g) =>
        {
            Materials(e,r,g);r["base_level_id"]=Id(e.LevelId);
            r["base_is_level"]=g("base_is_level",()=>doc.GetElement(e.LevelId) is Level);
            r["width_internal"]=g("width_internal",()=>Finite(((Wall)e).Width));
            r["z_span_internal"]=g("z_span_internal",()=>{var b=e.get_BoundingBox(null)??throw new InvalidOperationException("Missing wall bounds.");return Finite(b.Max.Z-b.Min.Z);});
        });
        Capture("floors", () => Class<Floor>(), (e,r,g) => {Materials(e,r,g);r["area_internal"]=g("area_internal",()=>Area(e));});
        Capture("roofs", () => Class<RoofBase>(), Materials);
        void Opening(Element e, Dictionary<string,object?> r, Func<string,Func<object?>,object?> g)
        {
            var f=(FamilyInstance)e;var door=e.Category.Id==new ElementId(BuiltInCategory.OST_Doors);
            r["host_id"]=g("host_id",()=>Id(f.Host?.Id));r["type_id"]=Id(e.GetTypeId());r["level_id"]=Id(e.LevelId);
            r["width_internal"]=g("width_internal",()=>Dimension(doc,e,door?BuiltInParameter.DOOR_WIDTH:BuiltInParameter.WINDOW_WIDTH));
            r["height_internal"]=g("height_internal",()=>Dimension(doc,e,door?BuiltInParameter.DOOR_HEIGHT:BuiltInParameter.WINDOW_HEIGHT));
            r["from_room_id"]=g("from_room_id",()=>Id(f.FromRoom?.Id));r["to_room_id"]=g("to_room_id",()=>Id(f.ToRoom?.Id));
            r["hand_flipped"]=g("hand_flipped",()=>f.HandFlipped);r["facing_flipped"]=g("facing_flipped",()=>f.FacingFlipped);
            r["bounds_internal"]=g("bounds_internal",()=>Bounds(e));r["facing_direction"]=g("facing_direction",()=>Point(f.FacingOrientation));
            r["location_internal"]=g("location_internal",()=>f.Location is LocationPoint p?Point(p.Point):null);
        }
        Capture("doors", () => Category(BuiltInCategory.OST_Doors).OfType<FamilyInstance>(), Opening);
        Capture("windows", () => Category(BuiltInCategory.OST_Windows).OfType<FamilyInstance>(), Opening);
        Capture("stairs", () => Category(BuiltInCategory.OST_Stairs));
        Capture("rooms", () => Category(BuiltInCategory.OST_Rooms).OfType<Room>(), (e,r,g) =>
        { var room=(Room)e;r["area_internal"]=g("area_internal",()=>Finite(room.Area));r["number"]=g("number",()=>room.Number);r["name"]=g("name",()=>room.Name);r["level_id"]=Id(room.LevelId); });
        Capture("ceilings", () => Class<Ceiling>());
        Capture("revit_links", () => Class<RevitLinkInstance>());
        Capture("cad_links", () => Class<ImportInstance>());
        Capture("family_instances", () => Class<FamilyInstance>(), (e,r,g) => r["is_in_place"]=g("is_in_place",()=>((FamilyInstance)e).Symbol.Family.IsInPlace));
        var neededTypes=Class<Wall>().Concat(Class<Floor>()).Concat(Class<RoofBase>()).Concat(Class<Ceiling>())
            .Concat(Category(BuiltInCategory.OST_Doors).OfType<FamilyInstance>()).Concat(Category(BuiltInCategory.OST_Windows).OfType<FamilyInstance>())
            .Select(e=>e.GetTypeId()).Where(id=>id!=ElementId.InvalidElementId).Distinct().ToList();
        Capture("used_envelope_and_opening_types",()=>neededTypes.Select(doc.GetElement).Where(e=>e is not null)!, (e,r,g)=>
        {
            r["name"]=g("name",()=>e.Name);r["native_class"]=e.GetType().Name;r["category_id"]=Id(e.Category?.Id);
            r["compound_layers"]=g("compound_layers",()=>
            {
                if(e is not HostObjAttributes host)return null;
                using var structure=host.GetCompoundStructure();
                return structure?.GetLayers().Select(l=>new {width_internal=Finite(l.Width),material_id=Id(l.MaterialId),function=l.Function.ToString()}).ToArray();
            });
        });
        try
        {
            var warnings=doc.GetWarnings();
            tables["warnings"]=new {population_count=warnings.Count,scanned_count=warnings.Count,omitted_count=0,read_error=(string?)null,
                rows=warnings.Select((w,i)=>new {element_id=i.ToString(CultureInfo.InvariantCulture),identity_kind="warning_record_index_not_element_id",errors=new Dictionary<string,string>(),
                    failure_definition_guid=w.GetFailureDefinitionId().Guid,failing_element_ids=w.GetFailingElements().Select(Id).ToArray()}).ToList()};
        }
        catch(Exception error) when(error is not OutOfMemoryException)
        { tables["warnings"]=new {population_count=(int?)null,scanned_count=0,omitted_count=(int?)null,read_error=error.GetType().Name,rows=Array.Empty<object>()}; }
        string? units=null,unitsError=null;
        try {using var u=doc.GetUnits();using var f=u.GetFormatOptions(SpecTypeId.Length);units=f.GetUnitTypeId().TypeId;}
        catch(Exception error) when(error is not OutOfMemoryException){unitsError=error.GetType().Name;}
        return new {schema="bim_insight_revit65_private_audit_inputs_v1",source_sha256=sourceSha256,
            length_unit_type_id=units,millimeters_unit_type_id=UnitTypeId.Millimeters.TypeId,units_read_error=unitsError,
            category_ids=new {doors=Id(new ElementId(BuiltInCategory.OST_Doors)),windows=Id(new ElementId(BuiltInCategory.OST_Windows)),rooms=Id(new ElementId(BuiltInCategory.OST_Rooms))},
            tables,private_original_metadata=true,grades_produced=false,
            limitation="Read-only native inputs for a separate reference calculation, not independent human ground truth. Raw names/numbers remain private. Warning row IDs are indexes, not Revit elements."};
    }
}
