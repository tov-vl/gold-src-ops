using System.Net;
using AwesomeAssertions;
using GoldSrcOps.Contracts.Monitoring;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PlayerGuideIntegrationTests
{
    [Fact]
    public async Task Player_guide_is_anonymous_and_uses_only_the_public_join_projection()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();

        using var response = await client.GetAsync("/play");
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        factory.Handler.RequestedPaths.Should().Equal("/api/public/server");
        body.Should().Contain("lang=\"ru\"");
        body.Should().Contain("Сервер отвечает");
        body.Should().Contain("de_dust2");
        body.Should().Contain("4 / 20");
        body.Should().Contain("steam://connect/play.example.test:27015");
        body.Should().Contain("connect play.example.test:27015");
        body.Should().Contain("/menu").And.Contain("/guns").And.Contain("/profile").And.Contain("/settings");
        body.Should().Contain("при следующем возрождении");
        body.Should().NotContain(PublicDashboardWebApplicationFactory.PrivateDataSentinel);
        body.Should().NotContain("/operator/");
    }

    [Theory]
    [InlineData("ru", "Правила, возрождение", "Время до смены карты")]
    [InlineData("en", "Rules, respawns", "Time left on the map")]
    public async Task Player_guide_explains_rules_and_map_time_even_when_server_is_unavailable(
        string language,
        string rulesHint,
        string timeHint)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(
            serverJoinFailureStatus: HttpStatusCode.ServiceUnavailable);
        using var client = factory.CreateClient();

        var body = WebUtility.HtmlDecode(await client.GetStringAsync($"/play?lang={language}"));

        body.Should().Contain("/rules").And.Contain(rulesHint);
        body.Should().Contain("/timeleft").And.Contain(timeHint);
    }

    [Theory]
    [InlineData("offline", "Сервер не отвечает")]
    [InlineData("unknown", "Статус неизвестен")]
    [InlineData("unexpected", "Статус неизвестен")]
    public async Task Player_guide_does_not_present_old_map_and_population_as_current(
        string state,
        string expectedLabel)
    {
        var server = Server(state);
        await using var factory = new PublicDashboardWebApplicationFactory(
            serverJoinResponse: server);
        using var client = factory.CreateClient();

        var body = WebUtility.HtmlDecode(await client.GetStringAsync("/play"));

        body.Should().Contain(expectedLabel);
        body.Should().Contain("Нет свежих данных");
        body.Should().NotContain("stale-map-must-not-render");
        body.Should().NotContain("17 / 31");
        body.Should().Contain("Попробовать подключиться");
        body.Should().Contain("connect play.example.test:27015");
        body.Should().Contain(server.LastObservedAtUtc!.Value.ToString("O"));
    }

    [Theory]
    [InlineData(HttpStatusCode.NotFound)]
    [InlineData(HttpStatusCode.ServiceUnavailable)]
    public async Task Player_guide_retains_instructions_without_inventing_a_connection_address(
        HttpStatusCode failureStatus)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(
            serverJoinFailureStatus: failureStatus);
        using var client = factory.CreateClient();

        using var response = await client.GetAsync("/play");
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        body.Should().Contain("Адрес сервера недоступен");
        body.Should().Contain("Что делать в игре");
        body.Should().Contain("/profile");
        body.Should().NotContain("steam://connect/");
        body.Should().NotContain("data-copy-connect");
        body.Should().NotContain(PublicDashboardWebApplicationFactory.PrivateDataSentinel);
    }

    [Fact]
    public async Task Player_guide_encodes_advertised_name_and_map_instead_of_rendering_markup()
    {
        const string name = "<script>window.nameInjected=true</script>";
        const string map = "<img src=x onerror=window.mapInjected=true>";
        var server = Server("online") with { Name = name, Map = map };
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server);
        using var client = factory.CreateClient();

        var body = await client.GetStringAsync("/play");

        body.Should().Contain("&lt;script&gt;");
        body.Should().Contain("&lt;img");
        body.Should().NotContain(server.Name);
        body.Should().NotContain(server.Map);
    }

    [Theory]
    [InlineData("online")]
    [InlineData("offline")]
    public async Task Player_status_expired_observations_are_not_presented_as_current(string state)
    {
        var server = Server(state) with { LastObservedAtUtc = DateTimeOffset.UtcNow.AddMinutes(-4) };
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server);
        using var client = factory.CreateClient();

        var body = WebUtility.HtmlDecode(await client.GetStringAsync("/play"));

        body.Should().Contain("Статус неизвестен");
        body.Should().NotContain("stale-map-must-not-render");
        body.Should().NotContain("17 / 31");
        body.Should().Contain("Проверено 4 мин назад").And.NotContain("Возраст:");
        body.Should().Contain("data-play-age");
        body.Should().Contain("data-play-refresh");
        body.Should().Contain("connect play.example.test:27015");
    }

    [Fact]
    public async Task Player_status_without_observation_cannot_claim_online()
    {
        await using var factory = new PublicDashboardWebApplicationFactory(
            serverJoinResponse: Server("online") with { LastObservedAtUtc = null });
        using var client = factory.CreateClient();

        var body = WebUtility.HtmlDecode(await client.GetStringAsync("/play"));

        body.Should().Contain("Статус неизвестен");
        body.Should().Contain("Время проверки неизвестно");
        body.Should().NotContain("data-play-age");
        body.Should().NotContain("17 / 31");
    }

    [Theory]
    [InlineData("online", 0, 4, 10, "empty")]
    [InlineData("online", 1, 4, 10, "partial")]
    [InlineData("online", 4, 4, 10, "full")]
    [InlineData("online", 0, 4, 181, "unknown")]
    [InlineData("online", 0, 4, -120, "unknown")]
    [InlineData("online", 0, null, 10, "unknown")]
    [InlineData("online", 0, 0, 10, "unknown")]
    [InlineData("online", null, 4, 10, "unknown")]
    [InlineData("online", 5, 4, 10, "unknown")]
    [InlineData("offline", 0, 4, 10, "unknown")]
    [InlineData("unknown", 0, 4, 10, "unknown")]
    public async Task Player_guide_only_suggests_sharing_for_fresh_available_slots(
        string state, int? players, int? capacity, int seconds, string occupancy)
    {
        var observed = DateTimeOffset.UtcNow.AddSeconds(-seconds);
        var server = Server(state) with { Players = players, MaxPlayers = capacity, LastObservedAtUtc = observed };
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server);
        using var client = factory.CreateClient();

        var body = await client.GetStringAsync("/play");

        body.Should().Contain($"data-occupancy=\"{occupancy}\"");
        body.Contains("class=\"play-share\" aria-labelledby=\"invite-title\" hidden", StringComparison.Ordinal)
            .Should().Be(occupancy is "unknown" or "full");
    }

    [Theory]
    [InlineData("ru", "Занято", "Игроки", "Боты", "Свободно")]
    [InlineData("en", "Slots used", "Players", "Bots", "Free slots")]
    public async Task Public_pages_distinguish_occupied_slots_from_humans(
        string language, string occupied, string humans, string bots, string free)
    {
        var server = Server("online") with { Players = 2, MaxPlayers = 32, Bots = 1 };
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server);
        using var client = factory.CreateClient();

        foreach (var path in new[] { "/", "/play" })
        {
            var body = WebUtility.HtmlDecode(await client.GetStringAsync($"{path}?lang={language}"));
            body.Should().Contain(occupied).And.Contain("2 / 32");
            body.Should().Contain($"{humans} 1");
            body.Should().Contain($"{bots} 1");
            body.Should().MatchRegex($"<dt[^>]*>{free}</dt>\\s*<dd[^>]*>30</dd>");
        }
    }

    [Theory]
    [InlineData("online", 10, null, "?", "?")]
    [InlineData("online", 10, 0, "2", "0")]
    [InlineData("online", 10, 2, "0", "2")]
    [InlineData("online", 10, 3, null, null)]
    [InlineData("online", 10, -1, null, null)]
    [InlineData("online", 181, 1, null, null)]
    [InlineData("online", -120, 1, null, null)]
    [InlineData("offline", 10, 1, null, null)]
    public async Task Public_pages_only_show_supported_counts(
        string state, int age, int? bots, string? humanLabel, string? botLabel)
    {
        var server = Server(state) with
        {
            Players = 2,
            MaxPlayers = 32,
            Bots = bots,
            LastObservedAtUtc = DateTimeOffset.UtcNow.AddSeconds(-age),
        };
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server);
        using var client = factory.CreateClient();

        foreach (var path in new[] { "/", "/play" })
        {
            var body = WebUtility.HtmlDecode(await client.GetStringAsync($"{path}?lang=en"));
            if (humanLabel is null)
            {
                body.Should().NotContain("data-population").And.NotContain("data-bots=").And.NotContain("2 / 32");
                continue;
            }

            body.Should().Contain("2 / 32").And.MatchRegex("<dt[^>]*>Free slots</dt>\\s*<dd[^>]*>30</dd>");
            switch (bots)
            {
                case null:
                    body.Should().Contain("Player breakdown unavailable").And.NotContain("data-bots=")
                        .And.NotContain("Players 2").And.NotContain("Bots 0");
                    break;
                case 0:
                    body.Should().Contain("data-bots=\"0\"").And.NotContain("data-population")
                        .And.NotContain("Bots 0").And.NotContain("Players 2");
                    break;
                default:
                    body.Should().Contain($"data-bots=\"{botLabel}\"").And.Contain($"Players {humanLabel}").And.Contain($"Bots {botLabel}");
                    break;
            }
        }
    }

    internal static PublicServerJoinResponse Server(string state) => new(
        "GoldSrcOps CS 1.6",
        "play.example.test",
        27015,
        state,
        "stale-map-must-not-render",
        17,
        31,
        DateTimeOffset.UtcNow);
}
