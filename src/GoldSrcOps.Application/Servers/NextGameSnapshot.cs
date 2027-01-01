namespace GoldSrcOps.Application.Servers;

public sealed record NextGameSnapshot(bool MonitoringEnabled, long Revision, DateTimeOffset? StartsAtUtc, Guid? LastChangeId);
