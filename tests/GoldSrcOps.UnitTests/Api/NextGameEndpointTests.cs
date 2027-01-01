using System.Net;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using GoldSrcOps.Api.Hosting;
using GoldSrcOps.Application.Common;
using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.Contracts.Servers;
using GoldSrcOps.Domain.Servers;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;

namespace GoldSrcOps.UnitTests.Api;

public sealed class NextGameEndpointTests
{
    internal static readonly DateTimeOffset Start = new(2027, 1, 9, 16, 0, 0, TimeSpan.Zero);

    internal static Server Target() =>
        new("Inventory only", GameServerKind.GoldSrc, new ServerEndpoint("internal.example.test", 27015, rconPort: null),
            30, "private note", Start.AddDays(-1));

    internal static void Configure(IServiceCollection services, Guid id, IClock clock)
    {
        services.AddSingleton(clock);
        services.AddSingleton(new PublicServerJoinOptions
        {
            Enabled = true,
            ServerId = id,
            Name = "Open server",
            Host = "play.example.test",
            Port = 27015,
        });
    }

    internal static NextGameRequest Publish(long revision = 0) =>
        new("publish", revision, Guid.NewGuid(), NextGameTimestamp.Serialize(Start), Confirmed: true);

    internal static NextGameRequest Cancel(long revision) =>
        new("cancel", revision, Guid.NewGuid(), StartsAtUtc: null, Confirmed: true);

    [Theory]
    [InlineData(true, HttpStatusCode.OK, HttpStatusCode.Forbidden)]
    [InlineData(false, HttpStatusCode.Unauthorized, HttpStatusCode.Unauthorized)]
    public async Task Private_routes_enforce_roles(bool reader, HttpStatusCode read, HttpStatusCode write)
    {
        var server = Target();
        await using var api = new GoldSrcOpsApiFactory(
            services => Configure(services, server.Id, new Clock()),
            reader ? TestApiPrincipal.Reader() : TestApiPrincipal.Anonymous);
        using var client = api.CreateClient();
        await api.ExecuteDbContextAsync(async db =>
        {
            db.Servers.Add(server);
            await db.SaveChangesAsync().ConfigureAwait(false);
        });

        var path = $"/api/servers/{server.Id}/next-game";
        using var response = await client.GetAsync(path);
        Assert.Equal(read, response.StatusCode);
        using var forbidden = await client.PostAsJsonAsync(path, Publish());
        Assert.Equal(write, forbidden.StatusCode);
        var hasSchedule = await api.ExecuteDbContextAsync(db => db.NextGames.AnyAsync());
        Assert.False(hasSchedule);
    }

    [Fact]
    public async Task Missing_fields_invalid_times_and_ambiguous_commands_do_not_write()
    {
        var server = Target();
        await using var api = new GoldSrcOpsApiFactory(services => Configure(services, server.Id, new Clock()));
        using var client = api.CreateClient();
        await api.ExecuteDbContextAsync(async db =>
        {
            db.Servers.Add(server);
            await db.SaveChangesAsync().ConfigureAwait(false);
        });

        var path = $"/api/servers/{server.Id}/next-game";
        var command = Publish();
        foreach (var invalid in new[]
        {
            command with { Action = "replace" },
            command with { Confirmed = false },
            command with { ExpectedRevision = -1 },
            command with { ChangeId = Guid.Empty },
            command with { StartsAtUtc = null },
            command with { StartsAtUtc = "2027-01-09T16:00:00" },
            command with { StartsAtUtc = "2027-01-09T19:00:00+03:00" },
            command with { StartsAtUtc = "2027-01-09T16:00:00.001Z" },
            command with { StartsAtUtc = "2027-01-09T15:40:00Z" },
            command with { Action = "cancel" },
        })
        {
            using var invalidResponse = await client.PostAsJsonAsync(path, invalid);
            Assert.Equal(HttpStatusCode.BadRequest, invalidResponse.StatusCode);
        }

        var body = JsonSerializer.Serialize(command, JsonSerializerOptions.Web);
        foreach (var json in new[]
        {
            body.Replace("\"expectedRevision\":0,", "", StringComparison.Ordinal),
            body.Replace("\"expectedRevision\":0", "\"expectedRevision\":\"0\"", StringComparison.Ordinal),
            body.Replace("\"action\"", "\"extra\":1,\"action\"", StringComparison.Ordinal),
            JsonSerializer.Serialize(Cancel(1), JsonSerializerOptions.Web).Replace("\"startsAtUtc\":null,", "", StringComparison.Ordinal),
        })
        {
            using var content = new StringContent(json, Encoding.UTF8, "application/json");
            using var invalidResponse = await client.PostAsync(path, content);
            Assert.Equal(HttpStatusCode.BadRequest, invalidResponse.StatusCode);
        }

        using var missing = await client.PostAsJsonAsync($"/api/servers/{Guid.NewGuid()}/next-game", command);
        Assert.Equal(HttpStatusCode.NotFound, missing.StatusCode);
        var state = await client.GetFromJsonAsync<NextGameResponse>(path);
        Assert.Equal(new NextGameResponse(0, StartsAtUtc: null, LastChangeId: null, IsPublicTarget: true, MonitoringEnabled: true), state);
    }

    [Fact]
    public async Task Only_the_eligible_server_can_publish_but_a_paused_game_can_still_be_cancelled()
    {
        var server = Target();
        var other = new Server("Other", GameServerKind.GoldSrc, new ServerEndpoint("other.example.test", 27015, rconPort: null),
            30, notes: null, Start.AddDays(-1));
        await using var api = new GoldSrcOpsApiFactory(services => Configure(services, server.Id, new Clock()));
        using var client = api.CreateClient();
        await api.ExecuteDbContextAsync(async db =>
        {
            db.Servers.AddRange(server, other);
            await db.SaveChangesAsync().ConfigureAwait(false);
        });

        var path = $"/api/servers/{server.Id}/next-game";
        using var wrong = await client.PostAsJsonAsync($"/api/servers/{other.Id}/next-game", Publish());
        Assert.Equal(HttpStatusCode.Conflict, wrong.StatusCode);
        using var saved = await client.PostAsJsonAsync(path, Publish());
        Assert.Equal(HttpStatusCode.OK, saved.StatusCode);
        await api.ExecuteDbContextAsync(async db =>
        {
            (await db.Servers.FindAsync(server.Id).ConfigureAwait(false))!.Disable();
            await db.SaveChangesAsync().ConfigureAwait(false);
        });
        using var publicRead = await client.GetAsync("/api/public/server");
        Assert.Equal(HttpStatusCode.NotFound, publicRead.StatusCode);
        using var cancelled = await client.PostAsJsonAsync(path, Cancel(1));
        Assert.Equal(HttpStatusCode.OK, cancelled.StatusCode);
        using var paused = await client.PostAsJsonAsync(path, Publish(2));
        Assert.Equal(HttpStatusCode.Conflict, paused.StatusCode);
    }

    internal sealed class Clock : IClock
    {
        public DateTimeOffset UtcNow { get; set; } = Start.AddMinutes(-20);
    }
}
