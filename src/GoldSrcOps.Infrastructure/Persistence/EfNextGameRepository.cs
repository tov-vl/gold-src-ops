using GoldSrcOps.Application.Servers;
using GoldSrcOps.Domain.Servers;
using Microsoft.EntityFrameworkCore;
using Npgsql;

namespace GoldSrcOps.Infrastructure.Persistence;

internal sealed class EfNextGameRepository(GoldSrcOpsDbContext db) : INextGameRepository
{
    internal const string PrimaryKey = "pk_server_next_games";

    public Task<NextGameSnapshot?> ReadAsync(Guid serverId, CancellationToken cancellationToken) =>
        (from server in db.Servers.AsNoTracking()
         where server.Id == serverId
         join game in db.NextGames on server.Id equals game.ServerId into games
         from game in games.DefaultIfEmpty()
         select new NextGameSnapshot(
             server.IsEnabled,
             game == null ? 0 : game.Revision,
             game == null ? null : game.StartsAtUtc,
             game == null ? null : game.LastChangeId))
            .SingleOrDefaultAsync(cancellationToken);

    public Task<DateTimeOffset?> ReadStartAsync(Guid serverId, CancellationToken cancellationToken) =>
        db.NextGames.Where(game => game.ServerId == serverId)
            .Select(game => game.StartsAtUtc)
            .SingleOrDefaultAsync(cancellationToken);

    public async Task<NextGameWrite?> ChangeAsync(
        Guid serverId,
        Func<NextGame, bool, NextGameResult> change,
        CancellationToken cancellationToken)
    {
        if (!db.Database.IsRelational())
        {
            var enabled = await db.Servers.Where(server => server.Id == serverId)
                .Select(server => (bool?)server.IsEnabled).SingleOrDefaultAsync(cancellationToken).ConfigureAwait(false);
            return await SaveAsync(serverId, enabled, change, cancellationToken).ConfigureAwait(false);
        }

        // Lock only the target's eligibility against a concurrent monitoring change.
        // Concurrent editors of the announcement still compete on its own revision.
        var transaction = await db.Database.BeginTransactionAsync(cancellationToken).ConfigureAwait(false);
        await using var lifetime = transaction.ConfigureAwait(false);
        var monitoring = await db.Database.SqlQuery<bool?>(
            $"""SELECT "IsEnabled" AS "Value" FROM goldsrcops.servers WHERE "Id" = {serverId} FOR SHARE""")
            .SingleOrDefaultAsync(cancellationToken).ConfigureAwait(false);
        var outcome = await SaveAsync(serverId, monitoring, change, cancellationToken).ConfigureAwait(false);
        if (outcome?.Result == NextGameResult.Saved)
        {
            await transaction.CommitAsync(cancellationToken).ConfigureAwait(false);
        }

        return outcome;
    }

    private async Task<NextGameWrite?> SaveAsync(
        Guid serverId,
        bool? enabled,
        Func<NextGame, bool, NextGameResult> change,
        CancellationToken cancellationToken)
    {
        if (!enabled.HasValue)
        {
            return null;
        }

        var game = await db.NextGames.SingleOrDefaultAsync(item => item.ServerId == serverId, cancellationToken)
            .ConfigureAwait(false)
            ?? new NextGame(serverId);
        var first = game.Revision == 0;
        var result = change(game, enabled.Value);
        if (result != NextGameResult.Saved)
        {
            return new NextGameWrite(result);
        }

        if (first)
        {
            db.NextGames.Add(game);
        }

        try
        {
            await db.SaveChangesAsync(cancellationToken).ConfigureAwait(false);
        }
        catch (DbUpdateConcurrencyException)
        {
            return new NextGameWrite(NextGameResult.Conflict);
        }
        catch (DbUpdateException exception) when (first &&
            exception.InnerException is PostgresException { SqlState: PostgresErrorCodes.UniqueViolation, ConstraintName: PrimaryKey })
        {
            return new NextGameWrite(NextGameResult.Conflict);
        }

        return new NextGameWrite(result, new NextGameSnapshot(enabled.Value, game.Revision, game.StartsAtUtc, game.LastChangeId));
    }
}
