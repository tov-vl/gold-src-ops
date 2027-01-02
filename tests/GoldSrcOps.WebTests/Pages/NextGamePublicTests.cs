using System.Globalization;
using System.Net;
using System.Text.Json;
using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.Web.Services;

namespace GoldSrcOps.WebTests.Pages;

public sealed class NextGamePublicTests
{
    [Theory]
    [InlineData("/play", "Ближайшая игра", "МСК (UTC+3)")]
    [InlineData("/play?lang=en", "Next game", "MSK (UTC+3)")]
    public async Task Schedule_is_rendered_in_the_public_join_request_only(string path, string title, string zone)
    {
        var start = AtMinute(10);
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: Join(start, 0));
        using var client = factory.CreateClient();
        using var response = await client.GetAsync(path);
        response.EnsureSuccessStatusCode();
        Assert.True(response.Headers.CacheControl?.NoStore);
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());
        Assert.Equal(["/api/public/server"], factory.Handler.RequestedPaths.ToArray());
        Assert.Contains($">{title}</span>", body, StringComparison.Ordinal);
        Assert.Contains($">{zone}</span>", body, StringComparison.Ordinal);
        Assert.Contains($"href=\"{path}#next-game\"", body, StringComparison.Ordinal);
        Assert.Contains("id=\"next-game\"", body, StringComparison.Ordinal);
        var lead = body.Split("class=\"play-lede\"")[1].Split("</p>")[0];
        var moscow = start.AddHours(3);
        Assert.Contains(moscow.ToString("HH:mm", CultureInfo.InvariantCulture), lead, StringComparison.Ordinal);
        var range = body.Split("data-game-range")[1].Split("</time>")[0];
        var expected = string.Create(CultureInfo.InvariantCulture, $"{moscow:HH:mm} - {moscow.AddMinutes(30):HH:mm}");
        Assert.Contains(expected, range, StringComparison.Ordinal);
        Assert.Contains("steam://connect/play.example.test:27015", body, StringComparison.Ordinal);
        Assert.DoesNotContain("lastChangeId", body, StringComparison.Ordinal);
        Assert.DoesNotContain("/operator/", body, StringComparison.Ordinal);
        Assert.DoesNotContain("data-next-game", await client.GetStringAsync("/"), StringComparison.Ordinal);
        Assert.DoesNotContain("data-next-game", await client.GetStringAsync("/leaderboard"), StringComparison.Ordinal);
    }

    [Theory]
    [InlineData(0, 3, "online", "Двое договорились", true)]
    [InlineData(30, 3, "online", "Двое договорились", true)]
    [InlineData(31, 3, "online", "Проверь статус", true)]
    [InlineData(32, 3, "online", "Проверь статус", false)]
    [InlineData(33, 3, "online", "Проверь статус", false)]
    [InlineData(0, 181, "online", "Проверь статус", false)]
    [InlineData(0, 3, "offline", "Проверь статус", false)]
    public async Task Invitation_needs_two_fresh_slots_without_changing_normal_sharing(
        int players, int seconds, string state, string expected, bool sharing)
    {
        var server = Join(AtMinute(15), players) with { State = state, LastObservedAtUtc = DateTimeOffset.UtcNow.AddSeconds(-seconds) };
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server);
        using var client = factory.CreateClient();
        var html = WebUtility.HtmlDecode(await client.GetStringAsync("/play"));
        var message = html.Split("data-game-message")[1].Split("</p>")[0];
        Assert.Contains(expected, message, StringComparison.Ordinal);
        Assert.Contains("data-copy-invite", html, StringComparison.Ordinal);
        Assert.Equal(!sharing, html.Contains("class=\"play-share\" aria-labelledby=\"invite-title\" hidden", StringComparison.Ordinal));
    }

    [Theory]
    [InlineData(-30, false)]
    [InlineData(-20, true)]
    [InlineData(0, true)]
    [InlineData(10081, false)]
    public async Task Server_render_respects_active_and_expired_windows(int minutes, bool current)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: Join(AtMinute(minutes), 0));
        using var client = factory.CreateClient();
        var body = WebUtility.HtmlDecode(await client.GetStringAsync("/play"));
        Assert.Equal(current, body.Contains("data-next-start-ms=", StringComparison.Ordinal));
        Assert.Equal(current, body.Contains(">Время встречи</span>", StringComparison.Ordinal));
        var lead = body.Split("class=\"play-lede\"")[1].Split("</p>")[0];
        Assert.Equal(current, lead.Contains(">Встреча до ", StringComparison.Ordinal));
        Assert.Equal(!current, lead.Contains("data-game-link hidden", StringComparison.Ordinal));
        Assert.Contains("connect play.example.test:27015", body, StringComparison.Ordinal);
    }

    [Fact]
    public void Moscow_date_crosses_the_year_without_changing_the_machine_timezone()
    {
        var start = new DateTimeOffset(2027, 12, 31, 20, 45, 0, TimeSpan.Zero);
        Assert.True(NextGameTime.TryParseMoscow("2027-12-31", "23:45", start.AddDays(-7), out var utc));
        Assert.Equal(start, utc);
        Assert.Equal("31 декабря 2027 - 1 января 2028", NextGameTime.DateLabel(utc, "ru"));
        Assert.Equal("31 December 2027 - 1 January 2028", NextGameTime.DateLabel(utc, "en"));
        Assert.False(NextGameTime.TryParseMoscow("2027-12-31", "23:45", start, out _));
        Assert.False(NextGameTime.TryParseMoscow("2027-12-31", "23:46", start.AddDays(-7), out _));
        Assert.False(NextGameTime.TryParseMoscow("2027-12-31", "23:45:01", start.AddHours(-1), out _));
    }

    [Theory]
    [InlineData("null", false)]
    [InlineData("123", false)]
    [InlineData("\"wrong\"", false)]
    [InlineData("{\"injected\":[1,2]}", false)]
    [InlineData("[{\"html\":\"<script>\"}]", false)]
    [InlineData("\"2027-01-01T10:00:00+03:00\"", false)]
    [InlineData("\"2027-01-01T07:00:00.001Z\"", false)]
    [InlineData("\"2027-01-01T07:00:00.000+00:00\"", true)]
    [InlineData("\"2027-01-01T07:00:00Z\"", true)]
    public void Bad_optional_value_does_not_break_the_join_response(string value, bool valid)
    {
        var json = $$"""
            {"name":"Fixture","nextGameStartsAtUtc":{{value}},"host":"play.example.test","port":27015,"state":"online"}
            """;
        var join = JsonSerializer.Deserialize<PublicServerJoinResponse>(json, JsonSerializerOptions.Web);
        Assert.NotNull(join);
        Assert.Equal(valid, join.NextGameStartsAtUtc.HasValue);
        Assert.Equal("play.example.test", join.Host);
        Assert.Equal(27015, join.Port);
        Assert.Equal(valid, JsonSerializer.Serialize(join, JsonSerializerOptions.Web).Contains("nextGameStartsAtUtc", StringComparison.Ordinal));
    }

    private static PublicServerJoinResponse Join(DateTimeOffset start, int count) =>
        new("Open game", "play.example.test", 27015, "online", "de_train", count, 32, DateTimeOffset.UtcNow.AddSeconds(-2), 0)
        { NextGameStartsAtUtc = start };

    private static DateTimeOffset AtMinute(int offset) =>
        DateTimeOffset.FromUnixTimeSeconds((DateTimeOffset.UtcNow.ToUnixTimeSeconds() / 60 + offset) * 60);
}
