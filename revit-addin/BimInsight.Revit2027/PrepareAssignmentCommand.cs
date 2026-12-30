using System.IO;
using System.Windows;
using System.Windows.Controls;
using Autodesk.Revit.Attributes;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using Microsoft.Win32;
using ComboBox = System.Windows.Controls.ComboBox;

namespace BimInsight.Revit2027;

[Transaction(TransactionMode.Manual)]
public sealed class PrepareAssignmentCommand : IExternalCommand
{
    public Result Execute(ExternalCommandData commandData, ref string message, ElementSet elements)
    {
        var ui = commandData.Application;
        var doc = ui.ActiveUIDocument?.Document;
        if (doc is null || doc.IsFamilyDocument || doc.Application.VersionNumber != "2027") return Result.Cancelled;
        var window = new AssignmentLevelsWindow(doc);
        new System.Windows.Interop.WindowInteropHelper(window).Owner = ui.MainWindowHandle;
        if (window.ShowDialog() != true) return Result.Cancelled;
        var target = new SaveFileDialog { Title = "Lưu bản làm việc theo template — chọn tên RVT mới", Filter = "Revit project|*.rvt",
            DefaultExt = ".rvt", FileName = "BIMInsight-TwoStory-WorkingCopy.rvt", OverwritePrompt = true };
        if (target.ShowDialog() != true) return Result.Cancelled;
        try
        {
            AssignmentMarker.PrepareWorkingCopy(doc, target.FileName, window.StoryIds!, window.RoofId!);
            TaskDialog.Show("BIM Insight", "Đã tạo bản làm việc và ghi vai trò Level đã chọn:\n" + Path.GetFullPath(target.FileName)
                + "\nPhiên hiện tại đang ở bản sao này. Template không đổi cờ Building Story hoặc hình học và không xác nhận mô hình đạt đề. Chạy Tự kiểm 65 tiêu chí để lấy báo cáo.");
            return Result.Succeeded;
        }
        catch (Exception error) when (error is not OutOfMemoryException)
        {
            message = "Chưa chuẩn bị được bản làm việc: " + error.Message;
            TaskDialog.Show("BIM Insight", message); return Result.Failed;
        }
    }
}

sealed class AssignmentLevelsWindow : Window
{
    sealed record Choice(string Id, string Label) { public override string ToString() => Label; }
    public string[]? StoryIds { get; private set; }
    public string? RoofId { get; private set; }
    public AssignmentLevelsWindow(Document doc)
    {
        Title = "BIM Insight — chọn Level cho bản làm việc"; Width = 580; Height = 400; ResizeMode = ResizeMode.NoResize;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        var panel = new StackPanel { Margin = new(24) }; Content = panel;
        panel.Children.Add(new TextBlock { Text = "Chọn rõ hai tầng sử dụng theo thứ tự cao độ và Level mái. Thao tác chỉ ghi marker trên RVT mới; giữ nguyên cờ Building Story, hình học và điểm. Lựa chọn này không xác nhận chất lượng hoặc đủ hai tầng vật lý.", TextWrapping = TextWrapping.Wrap, Margin = new(0,0,0,16) });
        var choices = new FilteredElementCollector(doc).OfClass(typeof(Level)).Cast<Level>().OrderBy(level => level.Elevation)
            .Select(level => new Choice(level.Id.Value.ToString(), $"{level.Name} · ID {level.Id.Value} · {UnitUtils.ConvertFromInternalUnits(level.Elevation, UnitTypeId.Meters):0.###} m")).ToList();
        ComboBox Select(string label)
        {
            panel.Children.Add(new TextBlock { Text = label });
            var input = new ComboBox { ItemsSource = choices, Margin = new(0,4,0,12), MinHeight = 30 };
            System.Windows.Automation.AutomationProperties.SetName(input, label);
            panel.Children.Add(input); return input;
        }
        var lower = Select("Tầng sử dụng thứ nhất"); var upper = Select("Tầng sử dụng thứ hai"); var roof = Select("Level mái");
        var create = new Button { Content = "Chọn nơi lưu bản sao và ghi template", Padding = new(12,8,12,8), IsDefault = true };
        create.Click += (_,_) =>
        {
            if (lower.SelectedItem is not Choice first || upper.SelectedItem is not Choice second || roof.SelectedItem is not Choice top)
            { System.Windows.MessageBox.Show(this, "Hãy chọn đủ ba vai trò Level."); return; }
            try
            {
                var (template, hash) = BimInsight.Revit.Core.AssignmentTemplates.Read(AssignmentMarker.TemplatePath);
                _ = BimInsight.Revit.Core.AssignmentTemplates.Bind(template, hash, [first.Id, second.Id], top.Id, AssignmentMarker.Levels(doc), new string('0',64));
                StoryIds = [first.Id, second.Id]; RoofId = top.Id; DialogResult = true;
            }
            catch (ArgumentException error) { System.Windows.MessageBox.Show(this, error.Message); }
        };
        panel.Children.Add(create);
    }
}
