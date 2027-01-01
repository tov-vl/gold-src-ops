using System.Data.Common;
using GoldSrcOps.Application.Common;
using GoldSrcOps.Domain.Servers;
using Microsoft.Extensions.Logging;

namespace GoldSrcOps.Application.Servers;

public sealed partial class NextGameService(INextGameRepository repository, IClock clock, ILogger<NextGameService> logger)
{
    private readonly INextGameRepository _repository = repository;
    private readonly IClock _clock = clock;
    private readonly ILogger<NextGameService> _logger = logger;

    public Task<NextGameSnapshot?> ReadAsync(Guid serverId, CancellationToken cancellationToken) =>
        _repository.ReadAsync(serverId, cancellationToken);

    public Task<NextGameWrite?> ChangeAsync(
        Guid serverId,
        bool isPublicTarget,
        long expectedRevision,
        Guid changeId,
        DateTimeOffset? start,
        CancellationToken cancellationToken) =>
        _repository.ChangeAsync(
            serverId,
            (game, enabled) => start.HasValue && (!isPublicTarget || !enabled)
                ? NextGameResult.Conflict
                : game.Change(expectedRevision, changeId, start, _clock.UtcNow),
            cancellationToken);

    public async Task<DateTimeOffset?> ReadPublicStartAsync(Guid serverId, CancellationToken cancellationToken)
    {
        // An optional announcement must not replace a usable join projection with a failed page.
        using var budget = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        budget.CancelAfter(TimeSpan.FromMilliseconds(250));
        try
        {
            var start = await _repository.ReadStartAsync(serverId, budget.Token).ConfigureAwait(false);
            budget.Token.ThrowIfCancellationRequested();
            return start.HasValue && NextGame.IsVisible(start.Value, _clock.UtcNow) ? start : null;
        }
        catch (Exception exception) when (exception is DbException or TimeoutException or
            InvalidOperationException { InnerException: DbException or TimeoutException } ||
            (exception is OperationCanceledException && budget.IsCancellationRequested))
        {
            cancellationToken.ThrowIfCancellationRequested();
            LogUnavailable(_logger);
            return null;
        }
    }

    [LoggerMessage(1, LogLevel.Warning, "Optional next game lookup is unavailable.")]
    private static partial void LogUnavailable(ILogger logger);
}
