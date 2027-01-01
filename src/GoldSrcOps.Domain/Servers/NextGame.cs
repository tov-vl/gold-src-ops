namespace GoldSrcOps.Domain.Servers;

public sealed class NextGame
{
    public static readonly TimeSpan Duration = TimeSpan.FromMinutes(30);
    public static readonly TimeSpan Horizon = TimeSpan.FromDays(7);

    public NextGame(Guid serverId)
    {
        if (serverId == Guid.Empty)
        {
            throw new ArgumentException("Server ID is required.", nameof(serverId));
        }

        ServerId = serverId;
    }

    public Guid ServerId { get; }

    public DateTimeOffset? StartsAtUtc { get; private set; }

    public long Revision { get; private set; }

    public Guid LastChangeId { get; private set; }

    public static bool IsVisible(DateTimeOffset start, DateTimeOffset now) =>
        start.Offset == TimeSpan.Zero &&
        start.Ticks % TimeSpan.TicksPerMinute == 0 &&
        start - now > -Duration && start - now <= Horizon;

    public NextGameResult Change(long expectedRevision, Guid changeId, DateTimeOffset? start, DateTimeOffset now)
    {
        if (expectedRevision < 0 || changeId == Guid.Empty ||
            (start.HasValue && (start.Value <= now || !IsVisible(start.Value, now))))
        {
            return NextGameResult.Invalid;
        }

        // Expiry does not change the stored revision. A cancellation keeps the row
        // so an old first-publish request cannot become valid again.
        var scheduled = StartsAtUtc.HasValue && StartsAtUtc.Value - now > -Duration;
        if (expectedRevision != Revision || LastChangeId == changeId || scheduled == start.HasValue)
        {
            return NextGameResult.Conflict;
        }

        Revision = checked(Revision + 1);
        StartsAtUtc = start;
        LastChangeId = changeId;
        return NextGameResult.Saved;
    }
}
