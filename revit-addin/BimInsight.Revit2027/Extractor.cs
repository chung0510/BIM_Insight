using System.IO;
using System.Security.Cryptography;
using Autodesk.Revit.DB;
using Autodesk.Revit.DB.Architecture;
using BimInsight.Revit.Core;

namespace BimInsight.Revit2027;

public sealed record Extraction(SourceInfo Source, Dictionary<string, Fact> Facts);

public static class Extractor
{
    private static EvidenceRef Reference(Element e) => new(e.Id.Value.ToString(), e.Name ?? "", e is View ? "view" : "element");

    public static Extraction Read(Document doc, Rubric rubric)
    {
        var source = new SourceInfo
        {
            FileName = Path.GetFileName(doc.PathName), RevitVersion = doc.Application.VersionNumber,
            IsSaved = !string.IsNullOrWhiteSpace(doc.PathName) && Path.GetExtension(doc.PathName).Equals(".rvt",StringComparison.OrdinalIgnoreCase) && File.Exists(doc.PathName),
            IsModified = doc.IsModified, IsFamilyDocument = doc.IsFamilyDocument
        };
        DateTime? fileStamp = null;
        void VerifyVersion()
        {
            using var current = Document.GetDocumentVersion(doc);
            using var basic = BasicFileInfo.Extract(doc.PathName);
            using var disk = basic.GetDocumentVersion();
            source.DocumentVersionGuid = current.VersionGUID.ToString("D"); source.DocumentSaveNumber = current.NumberOfSaves;
            source.DiskVersionGuid = disk.VersionGUID.ToString("D"); source.DiskSaveNumber = disk.NumberOfSaves;
            source.VersionMatched = current.VersionGUID == disk.VersionGUID && current.NumberOfSaves == disk.NumberOfSaves;
        }
        if (source.IsSaved)
        {
            try
            {
                var before = new FileInfo(doc.PathName);
                var stamp = before.LastWriteTimeUtc; fileStamp = stamp;
                var size = before.Length;
                VerifyVersion();
                using var stream = new FileStream(doc.PathName, FileMode.Open, FileAccess.Read, FileShare.ReadWrite);
                source.Sha256 = Convert.ToHexStringLower(SHA256.HashData(stream));
                source.SizeBytes = size;
                var after = new FileInfo(doc.PathName);
                if (after.Length != size || after.LastWriteTimeUtc != stamp)
                {
                    source.Sha256 = null;
                    source.Issues.Add("Tệp RVT thay đổi khi lấy fingerprint; lưu và chạy lại.");
                }
            }
            catch (IOException) { source.Issues.Add("Không đọc được fingerprint của RVT đang mở."); }
            catch (UnauthorizedAccessException) { source.Issues.Add("Không có quyền đọc fingerprint của RVT."); }
            catch (Exception ex) when (ex is not OutOfMemoryException) { source.VersionMatched = false; source.Issues.Add("Chưa đối chiếu được phiên bản RVT đang mở với tệp đã lưu: " + ex.GetType().Name); }
        }
        else source.Issues.Add("Mô hình chưa lưu thành RVT local; chưa gắn được bằng chứng với tệp nguồn.");
        if (source.IsModified) source.Issues.Add("Mô hình có thay đổi chưa lưu. Không tính điểm tự động trên fingerprint cũ.");

        var facts = new Dictionary<string, Fact>();
        List<Element> Class<T>() where T : Element => new FilteredElementCollector(doc).OfClass(typeof(T)).WhereElementIsNotElementType().ToElements().ToList();
        List<Element> Category(BuiltInCategory category) => new FilteredElementCollector(doc).OfCategory(category).WhereElementIsNotElementType().ToElements().ToList();
        void Count(string key, IEnumerable<Element> rows, string detail = "")
        {
            var items = rows.ToList();
            facts[key] = new() { Value = items.Count, Population = 1, Detail = detail + (items.Count > 200 ? " Chỉ kèm 200 minh chứng đầu; số đếm dùng toàn bộ đối tượng." : ""), Evidence = items.Take(200).Select(Reference).ToList() };
        }
        void Invalid(string key, List<Element> population, Func<Element, bool> invalid)
        {
            try
            {
                var bad = population.Where(invalid).ToList();
                facts[key] = new() { Value = bad.Count, Population = population.Count, Evidence = bad.Take(200).Select(Reference).ToList(),
                    Detail = $"Đã kiểm {population.Count} đối tượng; danh sách minh chứng tối đa 200 đối tượng bị gắn cờ." };
            }
            catch (Exception ex) when (ex is not OutOfMemoryException)
            {
                facts[key] = new() { Complete = false, Value = null, Population = population.Count, Detail = "Không đọc đủ dữ liệu: " + ex.GetType().Name };
                source.Issues.Add("Metric chưa đọc đủ: " + key);
            }
        }
        void Capture(string key, Action read)
        {
            try { read(); }
            catch (Exception ex) when (ex is not OutOfMemoryException)
            {
                facts[key] = new() { Complete = false, Detail = "Không đọc đủ dữ liệu: " + ex.GetType().Name };
                source.Issues.Add("Metric chưa đọc đủ: " + key);
            }
        }
        static string Normalize(string? s) => string.Join(" ", (s ?? "").Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries)).ToUpperInvariant();

        var views = Class<View>().Cast<View>().Where(x => !x.IsTemplate).ToList();
        var sheets = views.OfType<ViewSheet>().Where(x => !x.IsPlaceholder).Cast<Element>().ToList();
        var sheetIds = sheets.Select(x => x.Id).ToHashSet();
        var drawingViews = views.Where(x => x.ViewType is ViewType.FloorPlan or ViewType.CeilingPlan or ViewType.Elevation or ViewType.Section or ViewType.Detail).ToList();
        var drawingIds = drawingViews.Select(x => x.Id).ToHashSet();
        var viewKinds = new Dictionary<string, ViewType>
        {
            ["floor_plans"] = ViewType.FloorPlan, ["ceiling_plans"] = ViewType.CeilingPlan,
            ["elevations"] = ViewType.Elevation, ["sections"] = ViewType.Section,
            ["three_d"] = ViewType.ThreeD, ["details"] = ViewType.Detail
        };
        foreach (var kind in viewKinds) Count("views." + kind.Key, views.Where(x => x.ViewType == kind.Value));
        Count("sheets.count", sheets);
        var blocks = Category(BuiltInCategory.OST_TitleBlocks).Select(x => x.OwnerViewId).ToHashSet();
        Invalid("sheets.without_titleblock", sheets, x => !blocks.Contains(x.Id));
        Invalid("sheets.blank_labels", sheets, x => string.IsNullOrWhiteSpace(x.Name) || string.IsNullOrWhiteSpace(((ViewSheet)x).SheetNumber));
        var duplicateSheetNames = sheets.GroupBy(x => Normalize(x.Name)).Where(x => x.Count() > 1).SelectMany(x => x).Select(x => x.Id).ToHashSet();
        Invalid("sheets.duplicate_names", sheets, x => duplicateSheetNames.Contains(x.Id));
        var placed = Class<Viewport>().Cast<Viewport>().Where(x => sheetIds.Contains(x.SheetId)).Select(x => x.ViewId).ToHashSet();
        foreach (var kind in viewKinds.Where(x => x.Key is "floor_plans" or "elevations" or "sections" or "details"))
            Count("placed." + kind.Key, views.Where(x => x.ViewType == kind.Value && placed.Contains(x.Id)));

        var schedules = views.OfType<ViewSchedule>().Where(x => !x.IsTitleblockRevisionSchedule).ToList();
        foreach (var category in new[] { ("doors", BuiltInCategory.OST_Doors), ("windows", BuiltInCategory.OST_Windows), ("rooms", BuiltInCategory.OST_Rooms) })
            Capture("schedules." + category.Item1, () => Count("schedules." + category.Item1, schedules.Where(x => x.Definition.CategoryId == new ElementId(category.Item2))));
        var placedScheduleIds = Class<ScheduleSheetInstance>().Cast<ScheduleSheetInstance>().Where(x => sheetIds.Contains(x.OwnerViewId)).Select(x => x.ScheduleId).ToHashSet();
        Count("placed.schedules", schedules.Where(x => placedScheduleIds.Contains(x.Id)));
        Count("annotations.dimensions", Class<Dimension>().Where(x => drawingIds.Contains(x.OwnerViewId)));
        Count("annotations.text_notes", Class<TextNote>().Where(x => drawingIds.Contains(x.OwnerViewId)));
        var tags = Class<IndependentTag>().Where(x => drawingIds.Contains(x.OwnerViewId)).ToList();
        Count("annotations.tags", tags);
        Invalid("annotations.orphan_tags", tags, x => ((IndependentTag)x).IsOrphaned);
        Invalid("views.plans_without_level", drawingViews.Where(x => x is ViewPlan).Cast<Element>().ToList(), x => ((ViewPlan)x).GenLevel is null);
        Invalid("views.invalid_scales", drawingViews.Cast<Element>().ToList(), x => !rubric.AllowedDrawingScales.Contains(((View)x).Scale));

        var levels = Class<Level>();
        Count("levels.count", levels);
        Capture("levels.building_story_count", () => Count("levels.building_story_count", levels.Where(x =>
        {
            var p = x.get_Parameter(BuiltInParameter.LEVEL_IS_BUILDING_STORY);
            return MeasuredValue.Flag(p is not null && p.HasValue && p.StorageType == StorageType.Integer ? p.AsInteger() : null);
        })));
        Capture("units.length_mm", () => facts["units.length_mm"] = new()
        {
            Value = doc.GetUnits().GetFormatOptions(SpecTypeId.Length).GetUnitTypeId() == UnitTypeId.Millimeters ? 1 : 0,
            Unit = "boolean", Detail = "Định dạng hiển thị chiều dài; tọa độ nội bộ Revit không được suy là mm."
        });
        Count("grids.count", Class<Grid>());
        var walls = Class<Wall>(); var floors = Class<Floor>(); var roofs = Class<RoofBase>();
        var doors = Category(BuiltInCategory.OST_Doors).OfType<FamilyInstance>().Cast<Element>().ToList();
        var windows = Category(BuiltInCategory.OST_Windows).OfType<FamilyInstance>().Cast<Element>().ToList();
        var rooms = Category(BuiltInCategory.OST_Rooms).OfType<Room>().Cast<Element>().ToList();
        Count("walls.count", walls); Count("floors.count", floors); Count("roofs.count", roofs);
        Count("doors.count", doors); Count("windows.count", windows);
        Count("stairs.count", Category(BuiltInCategory.OST_Stairs)); Count("rooms.count", rooms);
        Count("ceilings.count", Class<Ceiling>());
        Invalid("walls.invalid_base_level", walls, x => doc.GetElement(x.LevelId) is not Level);
        Invalid("walls.nonpositive_height", walls, x =>
        {
            var box = x.get_BoundingBox(null) ?? throw new InvalidOperationException("Missing wall bounds");
            return MeasuredValue.Finite(box.Max.Z - box.Min.Z) <= 0;
        });
        Invalid("walls.nonpositive_width", walls, x => MeasuredValue.Finite(((Wall)x).Width) <= 0);
        Invalid("floors.nonpositive_area", floors, x =>
        {
            var parameter = x.get_Parameter(BuiltInParameter.HOST_AREA_COMPUTED) ?? throw new InvalidOperationException("Missing floor area");
            if (!parameter.HasValue || parameter.StorageType != StorageType.Double) throw new InvalidOperationException("Unreadable floor area");
            return MeasuredValue.Finite(parameter.AsDouble()) <= 0;
        });
        Invalid("rooms.nonpositive_area", rooms, x => MeasuredValue.Finite(((Room)x).Area) <= 0);
        Invalid("rooms.blank_numbers", rooms, x => string.IsNullOrWhiteSpace(((Room)x).Number));
        var duplicateRooms = rooms.GroupBy(x => Normalize(((Room)x).Number)).Where(x => x.Count() > 1).SelectMany(x => x).Select(x => x.Id).ToHashSet();
        Invalid("rooms.duplicate_numbers", rooms, x => duplicateRooms.Contains(x.Id));
        Invalid("doors.invalid_host", doors, x => ((FamilyInstance)x).Host is null);
        Invalid("windows.invalid_host", windows, x => ((FamilyInstance)x).Host is null);
        Invalid("openings.nonpositive_sizes", [..doors, ..windows], x =>
        {
            var door = x.Category.Id == new ElementId(BuiltInCategory.OST_Doors);
            var widthKey = door ? BuiltInParameter.DOOR_WIDTH : BuiltInParameter.WINDOW_WIDTH;
            var heightKey = door ? BuiltInParameter.DOOR_HEIGHT : BuiltInParameter.WINDOW_HEIGHT;
            double Value(BuiltInParameter key)
            {
                var p = x.get_Parameter(key);
                if (p is null || !p.HasValue) p = doc.GetElement(x.GetTypeId())?.get_Parameter(key);
                if (p is null || !p.HasValue || p.StorageType != StorageType.Double) throw new InvalidOperationException("Missing opening dimension");
            return MeasuredValue.Finite(p.AsDouble());
            }
            var width = Value(widthKey); var height = Value(heightKey);
            return width <= 0 || height <= 0;
        });
        Invalid("elements.unassigned_materials", [..walls, ..floors, ..roofs], x => x.GetMaterialIds(false).Count == 0);
        Count("links.revit_instances", Class<RevitLinkInstance>());
        Count("links.cad_instances", Class<ImportInstance>());
        Capture("warnings.count", () =>
        {
            var warnings = doc.GetWarnings();
            facts["warnings.count"] = new() { Value = warnings.Count, Evidence = warnings.SelectMany(x => x.GetFailingElements()).Distinct()
                .Take(200).Select(x => doc.GetElement(x)).Where(x => x is not null).Select(Reference).ToList(), Detail = "Chỉ thống kê warning hiện tại; rà soát theo ủy quyền để phân biệt lỗi với ý đồ dựng mô hình." };
        });
        Invalid("families.in_place", Class<FamilyInstance>(), x => ((FamilyInstance)x).Symbol.Family.IsInPlace);
        Capture("levels.duplicate_elevations", () =>
        {
            var elevations = levels.ToDictionary(x => x.Id,x => MeasuredValue.Finite(((Level)x).ProjectElevation));
            Invalid("levels.duplicate_elevations", levels, x => levels.Any(y => y.Id != x.Id
                && MeasuredValue.Finite(Math.Abs(UnitUtils.ConvertFromInternalUnits(elevations[x.Id] - elevations[y.Id], UnitTypeId.Millimeters))) <= rubric.LevelElevationToleranceMm));
        });
        source.IsModified |= doc.IsModified;
        if (source.IsSaved)
        {
            try
            {
                VerifyVersion();
                var final = new FileInfo(doc.PathName);
                if (final.Length != source.SizeBytes || final.LastWriteTimeUtc != fileStamp) { source.Sha256 = null; source.VersionMatched = false; }
            }
            catch (Exception ex) when (ex is not OutOfMemoryException) { source.VersionMatched = false; source.Issues.Add("Chưa xác minh được phiên bản cuối lượt: " + ex.GetType().Name); }
            if (!source.VersionMatched) source.Issues.Add("Phiên bản RVT trên đĩa chưa khớp mô hình đang mở. Chưa tính điểm tự động.");
        }
        return new(source, facts);
    }
}
