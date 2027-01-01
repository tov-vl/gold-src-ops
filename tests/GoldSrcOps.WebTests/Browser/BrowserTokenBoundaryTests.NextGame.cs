using System.Globalization;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task NextGame_follows_server_time_in_an_open_tab_without_taking_keyboard_focus()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var game = Page.Locator("[data-next-game]");
        var title = game.Locator("[data-game-title]");
        var copy = Page.Locator(".join-panel__copy");
        await Expect(game).ToBeHiddenAsync();
        await copy.FocusAsync();

        var scheduled = await SchedulePageAsync(secondsUntilStart: 4, free: 2);
        var ending = await SchedulePageAsync(secondsUntilStart: -1796, free: 1);
        var reads = 0;
        await Page.RouteAsync("**/play", route => route.FulfillAsync(new RouteFulfillOptions
        {
            ContentType = "text/html",
            Body = ++reads == 1 ? scheduled : ending,
        }));
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(title).ToHaveTextAsync("Ближайшая игра");
        await Expect(Page.Locator("[data-game-announcement]")).ToContainTextAsync("23:45 - 00:15");
        await Expect(game.Locator("[data-game-message]")).ToContainTextAsync("Двое договорились");
        await Expect(game.Locator("[data-game-range]")).ToHaveTextAsync("23:45 - 00:15");
        await Expect(game.Locator("[data-game-date]")).ToHaveTextAsync("31 декабря 2030 - 1 января 2031");
        await Page.Clock.RunForAsync(5_000);
        await Expect(title).ToHaveTextAsync("Время встречи");
        await Expect(copy).ToBeFocusedAsync();
        await Page.Clock.FastForwardAsync(56_000);
        await Expect(game.Locator("[data-game-message]")).ToContainTextAsync("Проверь статус");
        await Expect(Page.Locator("[data-copy-invite]")).ToBeVisibleAsync();
        await Page.Clock.RunForAsync(5_000);
        await Expect(game).ToBeHiddenAsync();
        await Expect(title).ToHaveTextAsync("");
        await Expect(Page.Locator("[data-game-announcement]")).ToHaveTextAsync("Время встречи больше не отображается.");
        await Expect(game.Locator("time[datetime]")).ToHaveCountAsync(0);
        await Expect(copy).ToBeFocusedAsync();
        Assert.Equal(2, reads);
    }

    [BrowserFact]
    public async Task NextGame_discards_cancelled_invalid_and_failed_announcements_independently_of_join()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var valid = await SchedulePageAsync(120, 10);
        var cancelled = await PlayBodyAsync(PlayServer("online"));
        var responses = new Queue<string>(
        [
            valid, cancelled, valid,
            valid.Replace("data-next-start-ms=\"", "data-next-start-ms=\"bad", StringComparison.Ordinal),
            valid, valid.Replace("data-failed=\"false\"", "data-failed=\"true\"", StringComparison.Ordinal),
        ]);
        await Page.RouteAsync("**/play", route => route.FulfillAsync(new RouteFulfillOptions
        {
            ContentType = "text/html",
            Body = responses.Dequeue(),
        }));

        foreach (var removed in new[] { "cancel", "invalid", "failed" })
        {
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator("[data-next-game]")).ToBeVisibleAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator("[data-next-game]")).ToBeHiddenAsync();
            await Expect(Page.Locator("[data-next-start-ms]")).ToHaveCountAsync(0);
            await Expect(Page.Locator(".join-panel__command")).ToHaveTextAsync("connect play.example.test:27015");
            if (removed is not "failed")
            {
                await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Сервер отвечает");
            }
        }

        Assert.Empty(responses);
    }

    [BrowserFact]
    public async Task NextGame_drops_a_suspended_snapshot_until_a_fresh_page_confirms_it()
    {
        var server = PlayServer("online") with
        {
            NextGameStartsAtUtc = DateTimeOffset.FromUnixTimeSeconds((DateTimeOffset.UtcNow.ToUnixTimeSeconds() / 60 + 20) * 60),
        };
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(serverJoinResponse: server);
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var game = Page.Locator("[data-next-game]");
        await Expect(game).ToBeVisibleAsync();
        var body = await SchedulePageAsync(30, 2);
        var reads = 0;
        await Page.RouteAsync("**/play", route => ++reads == 1
            ? route.FulfillAsync(new RouteFulfillOptions { ContentType = "text/html", Body = body })
            : route.AbortAsync());
        await SetLeaderboardHiddenAsync(hidden: true);
        await Expect(game).ToBeHiddenAsync();
        await Page.Clock.FastForwardAsync(240_000);
        Assert.Equal(0, reads);
        await SetLeaderboardHiddenAsync(hidden: false);
        await Expect(game).ToBeVisibleAsync();
        await Expect(game.Locator("[data-game-range]")).ToHaveTextAsync("23:45 - 00:15");
        await Page.EvaluateAsync("window.dispatchEvent(new Event('pagehide'))");
        await Expect(game).ToBeHiddenAsync();
        await Page.Clock.FastForwardAsync(10_000);
        await Page.EvaluateAsync("window.dispatchEvent(new Event('pageshow'))");
        await Expect(Page.Locator("[data-play-warning]")).ToBeVisibleAsync();
        await Expect(game).ToBeHiddenAsync();
        Assert.Equal(2, reads);
    }

    private static async Task<string> SchedulePageAsync(int secondsUntilStart, int free)
    {
        var html = await PlayBodyAsync(PlayServer("online") with { Players = 20 - free }).ConfigureAwait(false);
        var start = new DateTimeOffset(2030, 12, 31, 20, 45, 0, TimeSpan.Zero);
        const string marker = "data-server-now-ms=\"";
        var value = html.IndexOf(marker, StringComparison.Ordinal) + marker.Length;
        var end = html.IndexOf('"', value);
        var offset = start.AddSeconds(-secondsUntilStart).ToUnixTimeMilliseconds().ToString(CultureInfo.InvariantCulture);
        return string.Concat(html.AsSpan(0, value), offset, string.Create(CultureInfo.InvariantCulture, $"\" data-next-start-ms=\"{start.ToUnixTimeMilliseconds()}"), html.AsSpan(end));
    }
}
