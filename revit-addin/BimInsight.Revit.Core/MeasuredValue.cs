namespace BimInsight.Revit.Core;

public static class MeasuredValue
{
    public static double Finite(double value) => double.IsFinite(value) ? value : throw new ArgumentException("Giá trị đo không hữu hạn.");
    public static bool Flag(int? value) => value switch { 0 => false, 1 => true, _ => throw new ArgumentException("Cờ trạng thái không đọc được.") };
}
