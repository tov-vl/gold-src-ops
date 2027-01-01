using System.Text.Json.Serialization;

namespace GoldSrcOps.Contracts.Monitoring;

public sealed record PublicServerJoinResponse(
    string Name,
    string Host,
    int Port,
    string State,
    string? Map,
    int? Players,
    int? MaxPlayers,
    DateTimeOffset? LastObservedAtUtc,
    int? Bots = null)
{
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    [JsonConverter(typeof(NextGameTimestamp))]
    public DateTimeOffset? NextGameStartsAtUtc { get; init; }

    // A2S players includes bots. Older servers can omit the bot count.
    public int? FreeSlots => string.Equals(State, "online", StringComparison.Ordinal)
        && Players is >= 0 && MaxPlayers is > 0 and <= byte.MaxValue
        && Players <= MaxPlayers && (Bots is null || Bots >= 0 && Bots <= Players)
        ? MaxPlayers - Players
        : null;

    public int? HumanPlayers => FreeSlots.HasValue ? Players - Bots : null;
}
