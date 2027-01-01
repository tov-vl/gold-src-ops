using System.Net;
using System.Text.Json;
using GoldSrcOps.Contracts.Servers;
using GoldSrcOps.Web.Security;

namespace GoldSrcOps.Web.Services;

internal sealed class NextGameClient(HttpClient client)
{
    private readonly HttpClient _client = client;

    private static string Path(Guid id) => $"api/servers/{id:D}/next-game";

    internal async Task<NextGameResponse?> ReadAsync(Guid id, CancellationToken cancellationToken)
    {
        using var response = await _client.GetAsync(Path(id), cancellationToken).ConfigureAwait(false);
        if (response.StatusCode == HttpStatusCode.NotFound)
        {
            return null;
        }

        response.EnsureSuccessStatusCode();
        return await SnapshotAsync(response, cancellationToken).ConfigureAwait(false);
    }

    internal async Task<NextGameOutcome> ApplyAsync(NextGameDraft draft, CancellationToken cancellationToken)
    {
        using var response = await _client.PostAsJsonAsync(Path(draft.ServerId), draft.ConfirmedRequest(), cancellationToken).ConfigureAwait(false);
        return response.StatusCode switch
        {
            HttpStatusCode.OK when draft.Matches(await SnapshotAsync(response, cancellationToken).ConfigureAwait(false)) => NextGameOutcome.Saved,
            HttpStatusCode.Conflict => NextGameOutcome.Conflict,
            HttpStatusCode.BadRequest or HttpStatusCode.Forbidden or HttpStatusCode.NotFound => NextGameOutcome.Rejected,
            _ => NextGameOutcome.Unknown
        };
    }

    private static async Task<NextGameResponse> SnapshotAsync(HttpResponseMessage response, CancellationToken cancellationToken)
    {
        var state = await response.Content.ReadFromJsonAsync<NextGameResponse>(cancellationToken).ConfigureAwait(false);
        if (state is null || state.Revision < 0 ||
            (state.Revision == 0 && (state.StartsAtUtc.HasValue || state.LastChangeId.HasValue)) ||
            (state.Revision > 0 && (state.LastChangeId is null || state.LastChangeId == Guid.Empty)) ||
            (state.StartsAtUtc is { } time && (time.Offset != TimeSpan.Zero || time.Ticks % TimeSpan.TicksPerMinute != 0)))
        {
            throw new InvalidDataException("Invalid next game state.");
        }

        return state;
    }

    internal static bool IsReadFailure(Exception error) =>
        error is HttpRequestException or OperationCanceledException or InvalidDataException or JsonException or NotSupportedException;
}
