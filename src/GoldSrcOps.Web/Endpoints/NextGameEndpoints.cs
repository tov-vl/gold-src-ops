using System.Globalization;
using GoldSrcOps.Contracts.Servers;
using GoldSrcOps.Web.Security;
using GoldSrcOps.Web.Services;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.WebUtilities;

namespace GoldSrcOps.Web.Endpoints;

internal static class NextGameEndpoints
{
    internal static void MapNextGameEndpoints(this IEndpointRouteBuilder endpoints)
    {
        var group = endpoints.MapGroup("/operator/servers/{serverId:guid}/next-game")
            .RequireAuthorization(WebSecurity.OperatorPolicy);
        group.MapPost("/review", ReviewAsync);
        group.MapPost("/apply", ApplyAsync);
    }

    private static async Task<IResult> ReviewAsync(
        Guid serverId,
        HttpContext context,
        IAntiforgery antiforgery,
        NextGameConfirmations confirmations,
        NextGameClient client,
        TimeProvider time,
        CancellationToken cancellationToken)
    {
        var form = await ReadFormAsync(context, antiforgery, cancellationToken).ConfigureAwait(false);
        var subject = WebSecurity.GetSubject(context.User);
        if (form is null || subject is null || form.Count != (string.Equals(form["Action"], "cancel", StringComparison.Ordinal) ? 3 : 5) ||
            !long.TryParse(form["Revision"], NumberStyles.None, CultureInfo.InvariantCulture, out var revision))
        {
            return Results.BadRequest();
        }

        NextGameResponse? snapshot;
        try
        {
            snapshot = await client.ReadAsync(serverId, cancellationToken).ConfigureAwait(false);
        }
        catch (Exception exception) when (NextGameClient.IsReadFailure(exception) && !cancellationToken.IsCancellationRequested)
        {
            return Return(serverId, "unavailable");
        }

        if (snapshot is null || revision != snapshot.Revision)
        {
            return Return(serverId, "changed");
        }

        var now = time.GetUtcNow();
        var current = NextGameTime.IsCurrent(snapshot.StartsAtUtc, now);
        var cancel = string.Equals(form["Action"], "cancel", StringComparison.Ordinal);
        DateTimeOffset start;
        if (cancel && current && snapshot.StartsAtUtc is { } stored)
        {
            start = stored;
        }
        else if (!current && snapshot is { IsPublicTarget: true, MonitoringEnabled: true } &&
            string.Equals(form["Action"], "publish", StringComparison.Ordinal))
        {
            if (!NextGameTime.TryParseMoscow(form["Date"].ToString(), form["Time"].ToString(), now, out start))
            {
                return Return(serverId, "time");
            }
        }
        else
        {
            return Return(serverId, "changed");
        }

        var draft = new NextGameDraft(serverId, Guid.NewGuid(), revision, start, cancel);
        return confirmations.Issue(subject, draft)
            ? Return(serverId, "review", draft.ChangeId)
            : Return(serverId, "unavailable");
    }

    private static async Task<IResult> ApplyAsync(
        Guid serverId,
        HttpContext context,
        IAntiforgery antiforgery,
        NextGameConfirmations confirmations,
        NextGameClient client,
        CancellationToken cancellationToken)
    {
        var form = await ReadFormAsync(context, antiforgery, cancellationToken).ConfigureAwait(false);
        var subject = WebSecurity.GetSubject(context.User);
        if (form is null || subject is null || form.Count != 3 ||
            !string.Equals(form["Confirmed"], "true", StringComparison.Ordinal))
        {
            return Results.BadRequest();
        }

        var draft = confirmations.Consume(form["ConfirmationToken"].ToString(), subject, serverId);
        if (draft is null)
        {
            return Return(serverId, "expired");
        }

        try
        {
            var result = await client.ApplyAsync(draft, cancellationToken).ConfigureAwait(false);
            return result switch
            {
                NextGameOutcome.Conflict => Return(serverId, "changed"),
                NextGameOutcome.Rejected => Return(serverId, "rejected"),
                _ => Return(serverId, "check", draft.ChangeId)
            };
        }
        catch (Exception exception) when (NextGameClient.IsReadFailure(exception) && !cancellationToken.IsCancellationRequested)
        {
            return Return(serverId, "check", draft.ChangeId);
        }
    }

    private static async Task<IFormCollection?> ReadFormAsync(
        HttpContext context, IAntiforgery antiforgery, CancellationToken cancellationToken)
    {
        try
        {
            if (context.Request.HasFormContentType && await antiforgery.IsRequestValidAsync(context).ConfigureAwait(false))
            {
                var form = await context.Request.ReadFormAsync(cancellationToken).ConfigureAwait(false);
                return form.Files.Count == 0 && form.All(static field => field.Value.Count == 1) ? form : null;
            }
        }
        catch (InvalidDataException)
        {
            return null;
        }

        return null;
    }

    private static IResult Return(Guid serverId, string result, Guid? change = null)
    {
        var url = QueryHelpers.AddQueryString($"/operator/servers/{serverId:D}/next-game", "result", result);
        return Results.LocalRedirect(change.HasValue ? QueryHelpers.AddQueryString(url, "change", change.Value.ToString("D")) : url);
    }
}
