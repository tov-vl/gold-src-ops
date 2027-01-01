using GoldSrcOps.Domain.Servers;

namespace GoldSrcOps.Application.Servers;

public interface INextGameRepository
{
    Task<NextGameSnapshot?> ReadAsync(Guid serverId, CancellationToken cancellationToken);

    Task<DateTimeOffset?> ReadStartAsync(Guid serverId, CancellationToken cancellationToken);

    Task<NextGameWrite?> ChangeAsync(
        Guid serverId,
        Func<NextGame, bool, NextGameResult> change,
        CancellationToken cancellationToken);
}
