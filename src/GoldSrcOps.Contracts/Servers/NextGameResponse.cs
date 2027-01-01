using System.Text.Json.Serialization;

namespace GoldSrcOps.Contracts.Servers;

public sealed record NextGameResponse(
    [property: JsonRequired] long Revision,
    [property: JsonRequired] DateTimeOffset? StartsAtUtc,
    [property: JsonRequired] Guid? LastChangeId,
    [property: JsonRequired] bool IsPublicTarget,
    [property: JsonRequired] bool MonitoringEnabled);
