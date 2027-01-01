using System.Globalization;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace GoldSrcOps.Contracts.Monitoring;

public sealed class NextGameTimestamp : JsonConverter<DateTimeOffset?>
{
    private const string Format = "yyyy-MM-dd'T'HH:mm':00Z'";

    public static string Serialize(DateTimeOffset value) =>
        value.ToUniversalTime().ToString(Format, CultureInfo.InvariantCulture);

    public static bool TryParse(string? value, out DateTimeOffset utc)
    {
        utc = default;
        if (value is not { Length: >= 20 and <= 29 } ||
            (!value.EndsWith('Z') && !value.EndsWith("+00:00", StringComparison.Ordinal)))
        {
            return false;
        }

        return DateTimeOffset.TryParseExact(
            value,
            ["yyyy-MM-dd'T'HH:mm:ssK", "yyyy-MM-dd'T'HH:mm:ss.fffK"],
            CultureInfo.InvariantCulture,
            DateTimeStyles.None,
            out utc) && utc.Offset == TimeSpan.Zero && utc.Ticks % TimeSpan.TicksPerMinute == 0;
    }

    public override DateTimeOffset? Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options)
    {
        // Only this optional property may be dropped when an otherwise valid join response has bad data.
        if (reader.TokenType == JsonTokenType.String && TryParse(reader.GetString(), out var utc))
        {
            return utc;
        }

        reader.Skip();
        return null;
    }

    public override void Write(Utf8JsonWriter writer, DateTimeOffset? value, JsonSerializerOptions options)
    {
        ArgumentNullException.ThrowIfNull(writer);
        if (value.HasValue)
        {
            writer.WriteStringValue(Serialize(value.Value));
        }
        else
        {
            writer.WriteNullValue();
        }
    }
}
