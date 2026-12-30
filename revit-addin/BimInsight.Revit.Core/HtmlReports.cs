using System.Globalization;
using System.Net;
using System.Text;

namespace BimInsight.Revit.Core;

public static class HtmlReports
{
    public static string RubricStatusLabel(string status) => status switch
    {
        "project_baseline" => "BỘ TIÊU CHÍ ĐÃ CHỐT CHO NGHIÊN CỨU",
        "draft_for_review" => "DỰ THẢO CHỜ DUYỆT",
        _ => "TRẠNG THÁI RUBRIC CHƯA XÁC MINH"
    };

    public static string StatusLabel(string status) => status switch
    {
        "passed" => "Đạt", "failed" => "Chưa đạt", "manual_pending" => "Chưa đủ minh chứng",
        "manual_reviewed" => "Đã duyệt theo ủy quyền", _ => "Chưa đánh giá được"
    };

    public static string Render(ReviewReport report)
    {
        static string E(string? text) => WebUtility.HtmlEncode(text ?? "");
        static string N(decimal value) => value.ToString("0.##",CultureInfo.GetCultureInfo("vi-VN"));
        var html = new StringBuilder("<!doctype html><html lang=\"vi\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width\"><title>BIM Insight — 65 tiêu chí</title><style>body{font:14px/1.5 system-ui,sans-serif;color:#203f35;background:#fffdf7;margin:32px}h1{font-size:27px}.notice{padding:16px;border:1px solid #ad4c2f;background:#fff0e3}table{border-collapse:collapse;width:100%;margin-top:20px}th,td{border:1px solid #cfc8b6;padding:9px;text-align:left;vertical-align:top}th{background:#e9eddf}small{display:block;color:#5a6259}thead{display:table-header-group}tr{break-inside:avoid}@media print{body{margin:0;background:white;font-size:10pt}@page{size:A4 landscape;margin:12mm}}</style></head><body>");
        html.Append("<h1>BIM INSIGHT — Tự kiểm 65 tiêu chí</h1><p class=\"notice\"><strong>")
            .Append(E(RubricStatusLabel(report.RubricStatus))).Append(" / KẾT QUẢ LOCAL CHƯA XÁC THỰC</strong><br>")
            .Append(E(report.Disclaimer)).Append("</p><p>Mô hình: ").Append(E(report.Source.FileName))
            .Append("<br>Rubric: ").Append(E(report.RubricId)).Append(" · ").Append(E(report.RubricVersion))
            .Append("<br>SHA-256 RVT: ").Append(E(report.Source.Sha256 ?? "Chưa xác minh"))
            .Append("<br>SHA-256 rubric: ").Append(E(report.RubricSha256))
            .Append("<br>").Append(E(report.AutomaticSummary))
            .Append("<br>Tổng tham khảo local: ").Append(report.TotalPoints is decimal total ? N(total) + "/100" : "Chưa đủ điều kiện có tổng điểm")
            .Append("</p><p>").Append(E(report.ScoringPolicy)).Append("</p>");
        foreach (var issue in report.Source.Issues) html.Append("<p class=\"notice\">").Append(E(issue)).Append("</p>");
        if (report.AssignmentBrief.Count > 0)
        {
            html.Append("<details><summary>Phạm vi bài thực hành đã chốt</summary><ol>");
            foreach (var requirement in report.AssignmentBrief) html.Append("<li>").Append(E(requirement)).Append("</li>");
            html.Append("</ol></details>");
        }
        html.Append("<table><thead><tr><th>Mã</th><th>Tiêu chí</th><th>Trạng thái</th><th>Điểm</th><th>Yêu cầu và bằng chứng</th></tr></thead><tbody>");
        foreach (var row in report.Results)
        {
            html.Append("<tr><td>").Append(E(row.Id)).Append("</td><td>").Append(E(row.Title))
                .Append("<small>").Append(row.Group == "drawing" ? "Bản vẽ" : "Mô hình").Append("</small></td><td>")
                .Append(E(StatusLabel(row.Status))).Append("</td><td>").Append(row.Points is decimal points ? N(points) : "—")
                .Append('/').Append(N(row.MaxPoints)).Append("</td><td>").Append(E(row.Requirement)).Append("<small>")
                .Append(E(row.Explanation)).Append("</small><small>Element / View ID: ")
                .Append(E(string.Join(", ",row.Evidence.Select(x => x.ElementId)))).Append("</small>");
            if (!string.IsNullOrWhiteSpace(row.Rationale)) html.Append("<small>Lý do: ").Append(E(row.Rationale)).Append("</small>");
            if (!string.IsNullOrWhiteSpace(row.Limitation)) html.Append("<small>Giới hạn: ").Append(E(row.Limitation)).Append("</small>");
            foreach (var level in row.ScoringLevels)
                html.Append("<small>Mức ").Append(N(level.Fraction * row.MaxPoints)).Append(" điểm: ").Append(E(level.Description)).Append("</small>");
            if (row.SourceIds.Count > 0) html.Append("<small>Nguồn: ").Append(E(string.Join(", ",row.SourceIds))).Append("</small>");
            if (row.ReviewNote is not null) html.Append("<small>Rà soát local: ").Append(E(row.Reviewer)).Append(" — ").Append(E(row.ReviewNote)).Append("</small>");
            html.Append("</td></tr>");
        }
        html.Append("</tbody></table>");
        if (report.Sources.Count > 0)
        {
            html.Append("<h2>Căn cứ tham khảo</h2><ul>");
            foreach (var source in report.Sources)
            {
                html.Append("<li>").Append(E(source.Id)).Append(" · ").Append(E(source.Title)).Append(" · ").Append(E(source.Publisher))
                    .Append("<br>");
                if (Uri.TryCreate(source.Url, UriKind.Absolute, out var uri) && uri.Scheme == "https")
                    html.Append("<a rel=\"noreferrer\" href=\"").Append(E(source.Url)).Append("\">").Append(E(source.Url)).Append("</a>");
                else html.Append(E(source.Url));
                html.Append("<small>Truy cập: ").Append(E(source.AccessedOn)).Append(". ").Append(E(source.Supports))
                    .Append(" Giới hạn: ").Append(E(source.Limitation)).Append("</small></li>");
            }
            html.Append("</ul>");
        }
        return html.Append("<p>Thời điểm UTC: ").Append(E(report.CreatedAt.ToString("O")))
            .Append(" · Mã lượt: ").Append(E(report.Id)).Append(". Điểm chính thức cần giảng viên xác thực và công bố trong hệ thống đào tạo.</p></body></html>").ToString();
    }
}
