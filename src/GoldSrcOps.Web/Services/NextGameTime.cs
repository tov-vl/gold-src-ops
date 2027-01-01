using System.Globalization;

namespace GoldSrcOps.Web.Services;

internal static class NextGameTime
{
    internal static readonly TimeSpan Moscow = TimeSpan.FromHours(3);
    internal static readonly TimeSpan Duration = TimeSpan.FromMinutes(30);
    internal static readonly TimeSpan Horizon = TimeSpan.FromDays(7);

    internal static bool IsCurrent(DateTimeOffset? start, DateTimeOffset now) =>
        start.HasValue && start.Value - now > -Duration && start.Value - now <= Horizon;

    internal static bool TryParseMoscow(string date, string time, DateTimeOffset now, out DateTimeOffset start)
    {
        start = default;
        if (date.Length != 10 || time.Length != 5 ||
            !DateTimeOffset.TryParseExact($"{date}T{time}+03:00", "yyyy-MM-dd'T'HH:mmzzz",
                CultureInfo.InvariantCulture, DateTimeStyles.None, out var value))
        {
            return false;
        }

        start = value.ToUniversalTime();
        return start > now && start - now <= Horizon;
    }

    internal static string Range(DateTimeOffset start, TimeSpan offset)
    {
        var local = start.ToOffset(offset);
        var end = local + Duration;
        return local.Date == end.Date
            ? string.Create(CultureInfo.InvariantCulture, $"{local:yyyy-MM-dd HH:mm} - {end:HH:mm}")
            : string.Create(CultureInfo.InvariantCulture, $"{local:yyyy-MM-dd HH:mm} - {end:yyyy-MM-dd HH:mm}");
    }

    internal static string DateLabel(DateTimeOffset start, string language)
    {
        var local = start.ToOffset(Moscow);
        var end = local + Duration;
        var culture = CultureInfo.GetCultureInfo(language);
        var first = local.ToString("d MMMM yyyy", culture);
        return local.Date == end.Date ? first : first + " - " + end.ToString("d MMMM yyyy", culture);
    }
}
