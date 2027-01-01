using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using GoldSrcOps.Contracts.Servers;
using Microsoft.EntityFrameworkCore;
using static GoldSrcOps.UnitTests.Api.NextGameEndpointTests;

namespace GoldSrcOps.UnitTests.Api;

public sealed class PostgreSqlNextGameTests(PostgreSqlDatabaseFixture database) : IClassFixture<PostgreSqlDatabaseFixture>
{
    [Fact]
    public async Task Two_editors_have_one_winner_and_one_public_time_without_changing_server_state()
    {
        var server = Target();
        var clock = new Clock();
        await using var api = await PostgreSqlGoldSrcOpsApiFactory.CreateAsync(
            services => Configure(services, server.Id, clock), databaseFixture: database);
        using var client = api.CreateClient();
        await api.ExecuteDbContextAsync(async db =>
        {
            db.Servers.Add(server);
            await db.SaveChangesAsync().ConfigureAwait(false);
        });

        var path = $"/api/servers/{server.Id}/next-game";
        var empty = await client.GetFromJsonAsync<NextGameResponse>(path);
        Assert.Equal(new NextGameResponse(0, StartsAtUtc: null, LastChangeId: null, IsPublicTarget: true, MonitoringEnabled: true), empty);
        var publish = await RaceAsync(client, path, Publish(), Publish());
        Assert.Equal(Start, publish.StartsAtUtc);
        Assert.Equal(1, publish.Revision);

        // A fresh cache key is not needed. This is the first anonymous read.
        using var anonymous = await client.GetFromJsonAsync<JsonDocument>("/api/public/server");
        var projection = anonymous!.RootElement;
        Assert.Equal(Start, projection.GetProperty("nextGameStartsAtUtc").GetDateTimeOffset());
        Assert.Equal("play.example.test", projection.GetProperty("host").GetString());
        Assert.Equal(12, projection.EnumerateObject().Count());
        Assert.False(projection.TryGetProperty("lastChangeId", out _));
        Assert.False(projection.TryGetProperty("revision", out _));
        Assert.DoesNotContain("private note", projection.GetRawText(), StringComparison.Ordinal);

        var cancel = await RaceAsync(client, path, Cancel(1), Cancel(1));
        Assert.Null(cancel.StartsAtUtc);
        Assert.Equal(2, cancel.Revision);
        using var stale = await client.PostAsJsonAsync(path, Publish());
        Assert.Equal(HttpStatusCode.Conflict, stale.StatusCode);
        using var reschedule = await client.PostAsJsonAsync(path, Publish(2));
        Assert.Equal(HttpStatusCode.OK, reschedule.StatusCode);
        clock.UtcNow = Start.AddMinutes(30);
        using var expired = await client.PostAsJsonAsync(path, Cancel(3));
        Assert.Equal(HttpStatusCode.Conflict, expired.StatusCode);
        using var after = await client.PostAsJsonAsync(path, Publish(3) with { StartsAtUtc = "2027-01-09T17:00:00Z" });
        Assert.Equal(HttpStatusCode.OK, after.StatusCode);
        await api.ExecuteDbContextAsync(async db =>
        {
            var stored = await db.Servers.AsNoTracking().SingleAsync().ConfigureAwait(false);
            Assert.True(stored.IsEnabled);
            Assert.Equal(server.Revision, stored.Revision);
            Assert.Equal("private note", stored.Notes);
            Assert.Equal(4, (await db.NextGames.AsNoTracking().SingleAsync().ConfigureAwait(false)).Revision);
            Assert.Empty(await db.CommandExecutions.ToListAsync().ConfigureAwait(false));
        });
    }

    [Fact]
    public async Task Locked_schedule_times_out_independently_of_the_join_card()
    {
        var server = Target();
        await using var api = await PostgreSqlGoldSrcOpsApiFactory.CreateAsync(
            services => Configure(services, server.Id, new Clock()), databaseFixture: database);
        using var client = api.CreateClient();
        await api.ExecuteDbContextAsync(async db =>
        {
            db.Servers.Add(server);
            await db.SaveChangesAsync().ConfigureAwait(false);
            var path = $"/api/servers/{server.Id}/next-game";
            using var publish = await client.PostAsJsonAsync(path, Publish()).ConfigureAwait(false);
            Assert.Equal(HttpStatusCode.OK, publish.StatusCode);

            var transaction = await db.Database.BeginTransactionAsync().ConfigureAwait(false);
            await using var lifetime = transaction.ConfigureAwait(false);
            await db.Database.ExecuteSqlRawAsync("LOCK TABLE goldsrcops.server_next_games IN ACCESS EXCLUSIVE MODE").ConfigureAwait(false);
            using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5));
            using var join = await client.GetFromJsonAsync<JsonDocument>("/api/public/server", timeout.Token).ConfigureAwait(false);
            Assert.Equal("play.example.test", join!.RootElement.GetProperty("host").GetString());
            Assert.False(join.RootElement.TryGetProperty("nextGameStartsAtUtc", out _));
            await transaction.RollbackAsync(timeout.Token).ConfigureAwait(false);

            var state = await client.GetFromJsonAsync<NextGameResponse>(path, timeout.Token).ConfigureAwait(false);
            Assert.Equal(Start, state!.StartsAtUtc);
            Assert.Equal(1, state.Revision);
        });
    }

    private static async Task<NextGameResponse> RaceAsync(
        HttpClient client, string path, NextGameRequest one, NextGameRequest two)
    {
        var results = await Task.WhenAll(client.PostAsJsonAsync(path, one), client.PostAsJsonAsync(path, two)).ConfigureAwait(false);
        using var first = results[0];
        using var second = results[1];
        var winner = Assert.Single(results, response => response.StatusCode == HttpStatusCode.OK);
        Assert.Single(results, response => response.StatusCode == HttpStatusCode.Conflict);
        var snapshot = await winner.Content.ReadFromJsonAsync<NextGameResponse>().ConfigureAwait(false);
        Assert.NotNull(snapshot);
        Assert.Equal(first == winner ? one.ChangeId : two.ChangeId, snapshot.LastChangeId);
        using var read = await client.GetAsync(path).ConfigureAwait(false);
        Assert.True(read.Headers.CacheControl?.NoStore);
        Assert.Equal(snapshot, await read.Content.ReadFromJsonAsync<NextGameResponse>().ConfigureAwait(false));
        return snapshot;
    }
}
