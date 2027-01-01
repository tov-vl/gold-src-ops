using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.Contracts.Servers;

namespace GoldSrcOps.Web.Security;

internal sealed record NextGameDraft(
    Guid ServerId, Guid ChangeId, long Revision, DateTimeOffset Start, bool Cancelling)
{
    internal NextGameRequest ConfirmedRequest() =>
        new(Cancelling ? "cancel" : "publish", Revision, ChangeId,
            Cancelling ? null : NextGameTimestamp.Serialize(Start), Confirmed: true);

    internal bool Matches(NextGameResponse snapshot) =>
        snapshot.Revision > 0 && snapshot.Revision - 1 == Revision && snapshot.LastChangeId == ChangeId &&
        snapshot.StartsAtUtc == (Cancelling ? null : Start);
}
