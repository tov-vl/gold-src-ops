using GoldSrcOps.Api.Hosting;
using GoldSrcOps.Api.Security;
using GoldSrcOps.Application.Servers;
using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.Contracts.Servers;
using GoldSrcOps.Domain.Servers;
using Microsoft.AspNetCore.Http.HttpResults;

namespace GoldSrcOps.Api.Endpoints;

internal static class NextGameEndpoints
{
    internal static void MapNextGameEndpoints(this IEndpointRouteBuilder endpoints)
    {
        var group = endpoints.MapGroup("/api/servers/{id:guid}/next-game").WithTags("Servers");

        group.MapGet("", GetAsync)
            .WithName("GetNextGame")
            .RequireAuthorization(GoldSrcOpsSecurity.ReaderPolicy);
        group.MapPost("", ChangeAsync)
            .WithName("ChangeNextGame")
            .RequireAuthorization(GoldSrcOpsSecurity.OperatorPolicy);
    }

    private static async Task<Results<Ok<NextGameResponse>, NotFound>> GetAsync(
        Guid id,
        NextGameService games,
        PublicServerJoinOptions options,
        HttpResponse response,
        CancellationToken cancellationToken)
    {
        response.Headers.CacheControl = "no-store";
        var snapshot = await games.ReadAsync(id, cancellationToken).ConfigureAwait(false);
        return snapshot is null
            ? TypedResults.NotFound()
            : TypedResults.Ok(Map(snapshot, options.Enabled && options.ServerId == id));
    }

    private static async Task<Results<Ok<NextGameResponse>, BadRequest, NotFound, Conflict>> ChangeAsync(
        Guid id,
        NextGameRequest request,
        NextGameService games,
        PublicServerJoinOptions options,
        HttpResponse response,
        CancellationToken cancellationToken)
    {
        response.Headers.CacheControl = "no-store";
        if (!request.Confirmed || request.ExpectedRevision < 0 || request.ChangeId == Guid.Empty)
        {
            return TypedResults.BadRequest();
        }

        DateTimeOffset? start;
        if (string.Equals(request.Action, "publish", StringComparison.Ordinal) && NextGameTimestamp.TryParse(request.StartsAtUtc, out var time))
        {
            start = time;
        }
        else if (request is { Action: "cancel", StartsAtUtc: null })
        {
            start = null;
        }
        else
        {
            return TypedResults.BadRequest();
        }

        var target = options.Enabled && options.ServerId == id;
        var result = await games.ChangeAsync(id, target, request.ExpectedRevision, request.ChangeId, start, cancellationToken).ConfigureAwait(false);
        return result switch
        {
            null => TypedResults.NotFound(),
            { Result: NextGameResult.Invalid } => TypedResults.BadRequest(),
            { Result: NextGameResult.Conflict } => TypedResults.Conflict(),
            { Result: NextGameResult.Saved, Saved: { } state } => TypedResults.Ok(Map(state, target)),
            _ => throw new InvalidOperationException("Unexpected next game outcome.")
        };
    }

    private static NextGameResponse Map(NextGameSnapshot state, bool target) =>
        new(state.Revision, state.StartsAtUtc, state.LastChangeId, target, state.MonitoringEnabled);
}
