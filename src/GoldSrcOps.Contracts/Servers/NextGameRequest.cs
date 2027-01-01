using System.Text.Json.Serialization;

namespace GoldSrcOps.Contracts.Servers;

[JsonUnmappedMemberHandling(JsonUnmappedMemberHandling.Disallow)]
public sealed record NextGameRequest(
    [property: JsonRequired] string Action,
    [property: JsonRequired, JsonNumberHandling(JsonNumberHandling.Strict)] long ExpectedRevision,
    [property: JsonRequired] Guid ChangeId,
    [property: JsonRequired] string? StartsAtUtc,
    [property: JsonRequired] bool Confirmed);
