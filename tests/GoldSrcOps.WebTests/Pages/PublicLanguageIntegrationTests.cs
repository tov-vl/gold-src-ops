using System.Net;
using AwesomeAssertions;
using GoldSrcOps.Web.Localization;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PublicLanguageIntegrationTests
{
    [Theory]
    [InlineData("ru", 4.9, "Проверено только что", "Обновлено только что")]
    [InlineData("ru", 5, "Проверено 5 сек. назад", "Обновлено 5 сек. назад")]
    [InlineData("ru", 59.9, "Проверено 59 сек. назад", "Обновлено 59 сек. назад")]
    [InlineData("ru", 60, "Проверено 1 мин назад", "Обновлено 1 мин назад")]
    [InlineData("en", 0, "Just checked", "Just updated")]
    [InlineData("en", 5, "Checked 5s ago", "Updated 5s ago")]
    [InlineData("en", 60, "Checked 1 min ago", "Updated 1 min ago")]
    [InlineData("en", 120, "Checked 2 min ago", "Updated 2 min ago")]
    public void Freshness_is_localized_and_rounded_down(string language, double seconds, string observation, string ranking)
    {
        var text = PublicPageText.For(language);

        text.Age(seconds).Should().Be(observation);
        text.Age(seconds, ranking: true).Should().Be(ranking);
    }

    [Theory]
    [InlineData("en", "en", "Server online", "Legend")]
    [InlineData("EN", "en", "Server online", "Legend")]
    [InlineData("ru", "ru", "Сервер отвечает", "Легенда")]
    [InlineData("de", "ru", "Сервер отвечает", "Легенда")]
    [InlineData("en&lang=ru", "en", "Server online", "Legend")]
    public async Task Language_is_bounded_and_preserved_in_public_navigation(string query, string language, string status, string rank)
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();
        client.DefaultRequestHeaders.AcceptLanguage.ParseAdd("en-US");
        var play = WebUtility.HtmlDecode(await client.GetStringAsync($"/play?lang={query}"));
        var leaderboard = WebUtility.HtmlDecode(await client.GetStringAsync($"/leaderboard?lang={query}"));
        var suffix = string.Equals(language, "en", StringComparison.Ordinal) ? "?lang=en" : string.Empty;

        play.Should().Contain($"class=\"play-page\" lang=\"{language}\"").And.Contain(status);
        leaderboard.Should().Contain($"class=\"leaderboard-page\" lang=\"{language}\"").And.Contain(rank);
        foreach (var body in new[] { play, leaderboard })
        {
            body.Should().Contain($"href=\"/play{suffix}\"").And.Contain($"href=\"/leaderboard{suffix}\"");
            body.Should().NotContain(PublicDashboardWebApplicationFactory.PrivateDataSentinel);
            body.Should().NotContain("Text[", "raw resource expressions must never become visible content");
        }
        factory.Handler.RequestedPaths.Should().Equal("/api/public/server", "/api/public/leaderboard");
        play.Should().Contain("steam://connect/play.example.test:27015");
        leaderboard.Should().Contain("Игрок <script>alert(1)</script>", "player names are not translated");
    }

    [Fact]
    public async Task English_errors_and_empty_results_remain_english_without_setting_cookies()
    {
        await using var factory = new PublicDashboardWebApplicationFactory(
            serverJoinFailureStatus: HttpStatusCode.ServiceUnavailable,
            leaderboardFailure: HttpStatusCode.ServiceUnavailable);
        using var client = factory.CreateClient();
        foreach (var path in new[] { "play", "leaderboard" })
        {
            using var response = await client.GetAsync($"/{path}?lang=en");
            var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());
            body.Should().Contain(string.Equals(path, "play", StringComparison.Ordinal)
                ? "Server address unavailable" : "Leaderboard temporarily unavailable");
            body.Should().NotMatchRegex("[А-Яа-я]", "static English text must not fall back to Russian");
            response.Headers.Should().NotContain(header => header.Key == "Set-Cookie");
        }
        await using var emptyFactory = new PublicDashboardWebApplicationFactory(leaderboard: new("fresh", DateTimeOffset.UtcNow, []));
        using var emptyClient = emptyFactory.CreateClient();
        var empty = WebUtility.HtmlDecode(await emptyClient.GetStringAsync("/leaderboard?lang=en"));
        empty.Should().Contain("No players on the leaderboard yet.").And.NotContain("leaderboard-table");
    }
}
