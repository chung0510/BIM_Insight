namespace BimInsight.Revit.Core;

public static class ReviewPolicy
{
    public const string Authority = "user_delegated_review_v1";
    public const string Disclaimer = "Bộ 65 tiêu chí được duyệt theo ủy quyền của người dùng. AI rà soát và duyệt dựa trên minh chứng; không cần chờ giảng viên. Thiếu minh chứng giữ chưa đánh giá. Ngưỡng và trọng số phục vụ bài thực hành, không phải quy chuẩn xây dựng.";
    public const string ScoringPolicy = "52 mục tính bằng dữ kiện; 13 mục rà soát theo ủy quyền với mốc 0%, 50% hoặc 100% và căn cứ riêng. Chỉ có tổng /100 khi đủ 65 điểm thành phần. Điểm tự kiểm cá nhân và kết quả công bố của lớp được ghi riêng.";

    public static bool SourceReady(SourceInfo source) => source.IsSaved && source.VersionMatched && !source.IsModified
        && !source.IsFamilyDocument && source.RevitVersion == "2027" && source.Sha256 is { Length: 64 } hash
        && hash.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f');
}
