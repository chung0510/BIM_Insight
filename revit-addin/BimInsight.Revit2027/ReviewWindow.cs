using System.Globalization;
using System.Diagnostics;
using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Data;
using System.Windows.Media;
using Autodesk.Revit.DB;
using Autodesk.Revit.UI;
using BimInsight.Revit.Core;
using Microsoft.Win32;
using WpfGrid = System.Windows.Controls.Grid;
using ComboBox = System.Windows.Controls.ComboBox;
using TextBox = System.Windows.Controls.TextBox;
using Binding = System.Windows.Data.Binding;

namespace BimInsight.Revit2027;

public sealed class ReviewWindow : Window
{
    public IReadOnlyList<ElementId>? RequestedEvidence { get; private set; }
    private readonly UIDocument document;
    private readonly ReviewReport report;
    private readonly Rubric rubric;
    private readonly ReviewSession? session;
    private readonly DataGrid table = new();
    private readonly ComboBox filter = new();
    private readonly TextBlock statistics = new();
    private readonly TextBlock detail = new() { TextWrapping = TextWrapping.Wrap, Margin = new(0,8,0,8) };

    public ReviewWindow(UIDocument document, ReviewReport report, Rubric rubric, ReviewSession? session = null)
    {
        this.document = document; this.report = report; this.rubric = rubric; this.session = session;
        Title = "BIM Insight — Tự kiểm 65 tiêu chí Revit";
        Width = Math.Min(1360, SystemParameters.WorkArea.Width - 40);
        Height = Math.Min(900, SystemParameters.WorkArea.Height - 50);
        MinWidth = 900; MinHeight = 600; WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = new SolidColorBrush(System.Windows.Media.Color.FromRgb(247,243,232)); FontSize = 14; UseLayoutRounding = true;
        var layout = new WpfGrid { Margin = new(22) };
        foreach (var height in new[] { GridLength.Auto, GridLength.Auto, GridLength.Auto, new GridLength(1,GridUnitType.Star), new GridLength(150), GridLength.Auto })
            layout.RowDefinitions.Add(new() { Height = height });
        Content = layout;
        Closing += (_,args) =>
        {
            if (!report.HasUnexportedManualReviews) return;
            var answer = System.Windows.MessageBox.Show(this,"Có nhận xét chưa xuất JSON. Xuất trước khi đóng? Chọn Không để bỏ các sửa đổi chưa xuất.","BIM Insight — giữ nhận xét",MessageBoxButton.YesNoCancel,MessageBoxImage.Warning);
            if (answer == MessageBoxResult.Cancel || (answer == MessageBoxResult.Yes && !Export(false))) args.Cancel = true;
        };
        void Row(UIElement item, int index) { WpfGrid.SetRow(item,index); layout.Children.Add(item); }
        var heading = new StackPanel();
        heading.Children.Add(new TextBlock { Text = "BIM INSIGHT  /  65 TIÊU CHÍ", FontWeight = FontWeights.Bold, FontSize = 25, Foreground = Brushes.DarkSlateGray });
        heading.Children.Add(new TextBlock { Text = HtmlReports.RubricStatusLabel(rubric.Status) + " · TỰ KIỂM LOCAL · KHÔNG PHẢI ĐIỂM CHÍNH THỨC", TextWrapping = TextWrapping.Wrap, Foreground = Brushes.Sienna, Margin = new(0,8,0,8), FontWeight = FontWeights.SemiBold });
        heading.Children.Add(new TextBlock { Text = (string.IsNullOrWhiteSpace(report.Source.FileName) ? "Mô hình chưa lưu" : report.Source.FileName) + " · Revit " + report.Source.RevitVersion + " · Rubric " + rubric.Version, TextWrapping = TextWrapping.Wrap });
        if (session is not null)
        {
            heading.Children.Add(new TextBlock { Text = "Đã tự chấm và lưu JSON. Mở thư mục kết quả để lấy tệp.", TextWrapping = TextWrapping.Wrap, Foreground = Brushes.DarkGreen, Margin = new(0,8,0,0) });
            heading.Children.Add(new TextBlock { Text = "Chọn chính RVT này cùng JSON trong app: " + session.SourcePath, TextWrapping = TextWrapping.Wrap, FontSize = 12 });
            heading.Children.Add(new TextBlock { Text = "JSON gắn với tệp RVT đang mở. Nếu lưu thêm thay đổi vào RVT sau lượt này, hãy tự kiểm và xuất JSON mới.", TextWrapping = TextWrapping.Wrap, Foreground = Brushes.Sienna, FontSize = 12 });
        }
        Row(heading,0);
        statistics.Margin = new(0,14,0,12); statistics.TextWrapping = TextWrapping.Wrap; Row(statistics,1);
        var toolbar = new WrapPanel { Margin = new(0,0,0,12) };
        filter.ItemsSource = new[] { "Tất cả 65 mục", "Chưa đạt", "Chưa đánh giá được", "Chưa đủ minh chứng", "Đạt", "Đã duyệt theo ủy quyền" };
        filter.SelectedIndex = 0; filter.MinWidth = 190; filter.Margin = new(0,0,10,0);
        System.Windows.Automation.AutomationProperties.SetName(filter, "Lọc trạng thái tiêu chí");
        filter.SelectionChanged += (_,_) => Refresh(); toolbar.Children.Add(filter);
        toolbar.Children.Add(Button("Mở minh chứng (đóng bảng)", ShowEvidence));
        toolbar.Children.Add(Button("Rà soát mục thủ công", ManualReview));
        if (session is not null)
            toolbar.Children.Add(Button("Mở thư mục kết quả", () => Process.Start(new ProcessStartInfo(session.DirectoryPath) { UseShellExecute = true })));
        toolbar.Children.Add(Button("Xuất JSON", () => Export(false)));
        toolbar.Children.Add(Button("Xuất JSON kế hoạch 2.1", () => Export(false, true)));
        toolbar.Children.Add(Button("Xuất báo cáo HTML", () => Export(true)));
        Row(toolbar,2);
        table.AutoGenerateColumns = false; table.IsReadOnly = true; table.CanUserAddRows = false;
        table.SelectionMode = DataGridSelectionMode.Single; table.HeadersVisibility = DataGridHeadersVisibility.Column;
        table.GridLinesVisibility = DataGridGridLinesVisibility.Horizontal; table.RowHeight = 39;
        table.Background = Brushes.White; table.BorderBrush = Brushes.Tan;
        System.Windows.Automation.AutomationProperties.SetName(table, "Kết quả 65 tiêu chí");
        table.Columns.Add(Column("Mã", nameof(CriterionResult.Id),65));
        table.Columns.Add(Column("Tiêu chí", nameof(CriterionResult.Title),new DataGridLength(1,DataGridLengthUnitType.Star)));
        table.Columns.Add(new DataGridTextColumn { Header = "Trạng thái", Binding = new Binding(nameof(CriterionResult.Status)) { Converter = new StatusConverter() }, Width = 170 });
        table.Columns.Add(new DataGridTextColumn { Header = "Điểm", Binding = new Binding(nameof(CriterionResult.Points)) { TargetNullValue = "—", StringFormat = "0.##" }, Width = 70 });
        table.Columns.Add(Column("Tối đa", nameof(CriterionResult.MaxPoints),70));
        table.Columns.Add(new DataGridTextColumn { Header = "Bằng chứng", Binding = new Binding("Evidence.Count"), Width = 100 });
        table.SelectionChanged += (_,_) => Detail(); Row(table,3);
        Row(new ScrollViewer { Content = detail, VerticalScrollBarVisibility = ScrollBarVisibility.Auto },4);
        var footer = new DockPanel();
        var close = Button("Đóng", Close); close.IsCancel = true; DockPanel.SetDock(close,Dock.Right); footer.Children.Add(close);
        footer.Children.Add(new TextBlock { Text = "52 tự động + 13 rà soát theo ủy quyền · Thiếu dữ liệu khác 0 điểm · JSON gắn với chính RVT đang mở", TextWrapping = TextWrapping.Wrap, VerticalAlignment = VerticalAlignment.Center });
        Row(footer,5); Refresh();
    }

    private static DataGridTextColumn Column(string title, string name, DataGridLength width) => new() { Header = title, Binding = new Binding(name), Width = width };
    private static Button Button(string title, Action action)
    {
        var button = new Button { Content = title, Padding = new(12,7,12,7), Margin = new(0,0,8,0), MinHeight = 34 };
        button.Click += (_,_) => action(); return button;
    }

    private void Refresh()
    {
        var status = filter.SelectedIndex switch { 1 => "failed", 2 => "not_assessable", 3 => "manual_pending", 4 => "passed", 5 => "manual_reviewed", _ => null };
        table.ItemsSource = report.Results.Where(x => status is null || x.Status == status).ToList();
        var assessed = report.Results.Count(x => x.Mode == "automatic" && x.Points.HasValue);
        statistics.Text = report.AutomaticSummary + $" · Đã đánh giá {assessed}/52 mục · Thiếu minh chứng {report.Results.Count(x => x.Status == "manual_pending")}/13 mục rà soát"
            + (report.TotalPoints is decimal total ? $" · Tổng tham khảo local: {total:0.##}/100" : " · Chưa đủ điều kiện có tổng điểm")
            + (report.Source.Issues.Count > 0 ? "\n" + string.Join("\n",report.Source.Issues) : "");
        Detail();
    }

    private void Detail()
    {
        if (table.SelectedItem is not CriterionResult row) { detail.Text = report.Disclaimer + "\n" + report.ScoringPolicy + "\nChọn một tiêu chí để xem yêu cầu và minh chứng."; return; }
        detail.Text = $"{row.Id}. {row.Title}\nYêu cầu: {row.Requirement}\nKết quả: {row.Explanation}"
            + (row.Rationale.Length == 0 ? "" : "\nLý do: " + row.Rationale + "\nGiới hạn: " + row.Limitation)
            + string.Concat(row.ScoringLevels.Select(x => $"\n{x.Fraction * row.MaxPoints:0.##} điểm: {x.Description}"))
            + string.Concat(report.Sources.Where(x => row.SourceIds.Contains(x.Id)).Select(x => "\nNguồn " + x.Id + ": " + x.Url))
            + (row.ReviewNote is null ? "" : $"\nRà soát local: {row.Reviewer} — {row.ReviewNote}")
            + (row.Evidence.Count > 0 ? "\nElement ID / View ID: " + string.Join(", ",row.Evidence.Take(12).Select(x => x.ElementId)) : "\nChưa có đối tượng minh chứng để chọn trong mô hình.");
    }

    private void ShowEvidence()
    {
        if (table.SelectedItem is not CriterionResult row || row.Evidence.Count == 0) { TaskDialog.Show("BIM Insight", "Chọn tiêu chí có đối tượng minh chứng."); return; }
        try
        {
            var targets = row.Evidence.Select(x => long.TryParse(x.ElementId,out var id) ? new ElementId(id) : ElementId.InvalidElementId)
                .Where(x => document.Document.GetElement(x) is not null).ToList();
            if (targets.Count == 0) return;
            RequestedEvidence = targets;
            Close();
            if (IsVisible) RequestedEvidence = null;
        }
        catch (Exception ex) when (ex is not OutOfMemoryException) { TaskDialog.Show("BIM Insight", "Chưa chuyển được tới minh chứng. Có thể tìm Element ID trong Revit. " + ex.GetType().Name); }
    }

    private void ManualReview()
    {
        if (table.SelectedItem is not CriterionResult row || row.Mode != "manual") { TaskDialog.Show("BIM Insight", "Chọn một trong 13 mục rà soát theo ủy quyền."); return; }
        var dialog = new ManualReviewWindow(row) { Owner = this };
        if (dialog.ShowDialog() != true || dialog.Value is null) return;
        try { RubricEngine.ApplyManualScores(report,[dialog.Value]); Refresh(); }
        catch (ArgumentException ex) { TaskDialog.Show("BIM Insight",ex.Message); }
    }

    private bool Export(bool html, bool plan21 = false)
    {
        if (!html && !ReviewPolicy.SourceReady(report.Source))
        {
            TaskDialog.Show("BIM Insight", "RVT đang mở chưa được lưu và đối chiếu đầy đủ. Lưu chính tệp này rồi chạy Tự kiểm 65 tiêu chí lại trước khi xuất JSON.");
            return false;
        }
        var dialog = new SaveFileDialog
        {
            Title = html ? "Lưu báo cáo tự kiểm" : "Lưu gói dữ liệu cho BIM Insight",
            Filter = html ? "HTML report|*.html" : "JSON report|*.json",
            DefaultExt = html ? ".html" : ".json",
            FileName = $"BIMInsight-{report.Id[..8]}" + (plan21 ? "-plan-2.1" : "") + (html ? ".html" : ".json"), OverwritePrompt = true
        };
        if (dialog.ShowDialog(this) != true) return false;
        try
        {
            if (!html) session?.VerifySource(document.Document);
            if (html) JsonFiles.WriteTextNew(dialog.FileName,HtmlReports.Render(report));
            else if (plan21) { JsonFiles.WriteNew(dialog.FileName, PlanExchange.Export21(report)); report.MarkJsonExported(); }
            else JsonFiles.WriteNew(dialog.FileName,report);
            TaskDialog.Show("BIM Insight", "Đã lưu bản tự kiểm local:\n" + dialog.FileName);
            return true;
        }
        catch (IOException error) { TaskDialog.Show("BIM Insight", "Chưa xuất được báo cáo: " + error.Message); }
        catch (UnauthorizedAccessException) { TaskDialog.Show("BIM Insight", "Không có quyền ghi tại thư mục đã chọn."); }
        return false;
    }

    private sealed class StatusConverter : IValueConverter
    {
        public object Convert(object value, Type targetType, object parameter, CultureInfo culture) => HtmlReports.StatusLabel(value?.ToString() ?? "");
        public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => throw new NotSupportedException();
    }
}

internal sealed class ManualReviewWindow : Window
{
    public ManualScore? Value { get; private set; }
    public ManualReviewWindow(CriterionResult criterion)
    {
        Title = "Rà soát theo ủy quyền"; Width = 680; Height = Math.Min(730, SystemParameters.WorkArea.Height - 60); MinWidth = 550; MinHeight = 450;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        var panel = new StackPanel { Margin = new(22) }; Content = new ScrollViewer { Content = panel, VerticalScrollBarVisibility = ScrollBarVisibility.Auto };
        panel.Children.Add(new TextBlock { Text = criterion.Id + ". " + criterion.Title, TextWrapping = TextWrapping.Wrap, FontWeight = FontWeights.Bold, FontSize = 17 });
        panel.Children.Add(new TextBlock { Text = "Duyệt trong phạm vi dự án theo ủy quyền; ghi rõ người/AI rà soát và căn cứ. Không cần chờ giảng viên duyệt lại để tự kiểm.", TextWrapping = TextWrapping.Wrap, Margin = new(0,8,0,8), Foreground = Brushes.Sienna });
        var reviewer = new TextBox { Text = criterion.Reviewer ?? "", MaxLength = 120 };
        var points = new TextBox { Text = criterion.Points?.ToString(CultureInfo.CurrentCulture) ?? "" };
        if (criterion.ScoringLevels.Count > 0)
            panel.Children.Add(new TextBlock { Text = string.Join("\n",criterion.ScoringLevels.Select(x => $"{x.Fraction * criterion.MaxPoints:0.##} điểm: {x.Description}")), TextWrapping = TextWrapping.Wrap, Margin = new(0,0,0,10) });
        var note = new TextBox { Text = criterion.ReviewNote ?? "", MaxLength = 2000, AcceptsReturn = true, Height = 115, TextWrapping = TextWrapping.Wrap, VerticalScrollBarVisibility = ScrollBarVisibility.Auto };
        void Field(string name, TextBox box) { panel.Children.Add(new Label { Content = name, Target = box }); panel.Children.Add(box); }
        Field("_Người rà soát",reviewer);
        Field(criterion.ScoringLevels.Count == 0 ? $"_Điểm (0 đến {criterion.MaxPoints:0.##})" : "_Điểm (chọn đúng một mốc phía trên)",points);
        Field("_Căn cứ / nhận xét",note);
        var error = new TextBlock { Foreground = Brushes.Firebrick, TextWrapping = TextWrapping.Wrap, Margin = new(0,8,0,8) }; panel.Children.Add(error);
        var save = new Button { Content = "Áp dụng nhận xét — xuất JSON để giữ lại", Padding = new(10,7,10,7), IsDefault = true };
        save.Click += (_,_) =>
        {
            if (!decimal.TryParse(points.Text,NumberStyles.Number,CultureInfo.CurrentCulture,out var number) || number < 0 || number > criterion.MaxPoints
                || (criterion.ScoringLevels.Count > 0 && !criterion.ScoringLevels.Any(x => number == x.Fraction * criterion.MaxPoints))
                || string.IsNullOrWhiteSpace(reviewer.Text) || string.IsNullOrWhiteSpace(note.Text)) { error.Text = "Nhập điểm đúng mốc/giới hạn, người rà soát và căn cứ quan sát."; return; }
            Value = new(criterion.Id,number,reviewer.Text,note.Text); DialogResult = true;
        };
        panel.Children.Add(save);
    }
}
