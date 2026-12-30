using System.Net;
using AwesomeAssertions;
using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.WebTests.Pages;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Player_guide_follows_the_current_map_and_drops_specific_advice_when_the_status_expires()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(
            serverJoinResponse: PlayServer("online") with { Map = "cs_office" });
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var objective = Page.Locator("[data-map-objective]");
        await Expect(objective).ToContainTextAsync("выведи заложников");
        var body = await PlayBodyAsync(PlayServer("online") with { Map = "de_train" });
        await Page.RouteAsync("**/play", route => route.FulfillAsync(new RouteFulfillOptions { ContentType = "text/html", Body = body }));
        await Page.Locator("[data-play-refresh]").ClickAsync();
        await Expect(objective).ToContainTextAsync("установи бомбу");
        await Expect(Page.Locator(".join-panel__facts dd").First).ToHaveTextAsync("de_train");
        await Page.RouteAsync("**/play", route => route.AbortAsync());
        await SetLeaderboardHiddenAsync(hidden: true);
        await Page.Clock.FastForwardAsync(240_000);
        await SetLeaderboardHiddenAsync(hidden: false);
        await Expect(objective).ToContainTextAsync("На картах с бомбой");
        await Expect(objective).ToContainTextAsync("На Office");
    }

    [BrowserFact]
    public async Task Player_status_manual_refresh_preserves_document_focus_and_copies_updated_address()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await Page.GotoAsync(new Uri(factory.ClientOptions.BaseAddress, BrowserTokenBoundaryWebApplicationFactory.SignInPath).AbsoluteUri);
        (await Context.CookiesAsync()).Should().Contain(cookie => cookie.Name == BrowserTokenBoundaryWebApplicationFactory.AuthenticationCookieName);
        await Page.GotoAsync(new Uri(factory.ClientOptions.BaseAddress, "/play").AbsoluteUri);
        var body = await PlayBodyAsync(PlayServer("online") with { Host = "new.example.test", Name = "Игрок <script>alert(1)</script>" });
        var requests = new List<IRequest>();
        await Page.RouteAsync("**/play", async route =>
        {
            requests.Add(route.Request);
            await route.FulfillAsync(new() { ContentType = "text/html", Body = body });
        });
        await Page.EvaluateAsync("window.__documentMarker = 42");
        await Page.Locator("[data-play-refresh]").ClickAsync();
        await Expect(Page.Locator("#play-refresh-status")).ToHaveTextAsync("Статус обновлен.");
        await Expect(Page.Locator("[data-play-refresh]")).ToBeFocusedAsync();
        await Expect(Page.Locator("#join-title")).ToHaveTextAsync("Игрок <script>alert(1)</script>");
        (await Page.EvaluateAsync<int>("window.__documentMarker")).Should().Be(42);
        await Page.EvaluateAsync("navigator.clipboard.writeText = async value => { window.__copiedCommand = value; }");
        await Page.Locator(".join-panel__copy").ClickAsync();
        await Expect(Page.Locator("#play-copy-status")).ToHaveTextAsync("Команда скопирована.");
        (await Page.EvaluateAsync<string>("window.__copiedCommand")).Should().Be("connect new.example.test:27015");
        await AssertAnonymousRefreshAsync(requests.Should().ContainSingle().Which);
        AssertTokenFree(await Page.ContentAsync());
        await AssertBrowserStorageIsEmptyAsync();
    }

    [BrowserFact]
    public async Task Player_status_automatic_transitions_online_offline_unknown_unavailable_and_recovers()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var responses = new Queue<string>([
            await PlayBodyAsync(PlayServer("offline")),
            await PlayBodyAsync(PlayServer("unknown")),
            await PlayBodyAsync(server: null, HttpStatusCode.NotFound),
            await PlayBodyAsync(PlayServer("online") with { Players = 0, MaxPlayers = 4 }),
        ]);
        // Hold the response until the clock stops, independently of transport speed.
        var releaseFirstResponse = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        await Page.RouteAsync("**/play", async route =>
        {
            await releaseFirstResponse.Task;
            await route.FulfillAsync(new() { ContentType = "text/html", Body = responses.Dequeue() });
        });
        await Page.Locator(".join-panel__copy").FocusAsync();
        await Page.Clock.FastForwardAsync(60_000);
        releaseFirstResponse.SetResult();
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Сервер не отвечает");
        await Expect(Page.Locator(".join-panel__copy")).ToBeFocusedAsync();
        await Expect(Page.Locator(".join-panel__facts dd").First).ToHaveTextAsync("Нет свежих данных");
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Статус неизвестен");
        await Expect(Page.Locator("#play-refresh-status")).ToHaveTextAsync("Статус обновлен.");
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(Page.Locator(".join-panel__notice")).ToHaveTextAsync("Адрес сервера недоступен");
        await Expect(Page.Locator(".join-panel__copy")).ToHaveCountAsync(0);
        await Expect(Page.Locator("[data-play-refresh]")).ToBeFocusedAsync();
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Сервер отвечает");
        await Expect(Page.Locator(".join-panel__facts dd").First).ToHaveTextAsync("de_new");
        await Expect(Page.Locator(".join-panel__copy")).ToHaveCountAsync(1);
        await Expect(Page.Locator("[data-copy-invite]")).ToBeVisibleAsync();
        responses.Should().BeEmpty();
    }

    [BrowserFact]
    public async Task Player_status_network_failure_clears_current_facts_but_keeps_connection_and_recovers()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(
            serverJoinResponse: PlayServer("online") with { Players = 2, Bots = 1 });
        factory.StartServer();
        var navigation = await InstallPlayClockAsync(factory);
        var playUrl = new Uri(factory.ClientOptions.BaseAddress, "/play");
        (await Page.Locator(".join-panel__state").IsVisibleAsync()).Should().BeTrue(
            "the initial status must be visible. {0}", DescribeFixtureResponse(Page, navigation, playUrl, "play-initial-status"));
        var body = await Page.ContentAsync();
        var requests = 0;
        await Page.RouteAsync("**/play", async route =>
        {
            requests++;
            await route.FulfillAsync(requests == 1
                ? new RouteFulfillOptions { Status = 503, ContentType = "text/plain", Body = "fixture error" }
                : new RouteFulfillOptions { ContentType = "text/html", Body = body }).ConfigureAwait(false);
        });
        await Expect(Page.Locator("[data-population]")).ToContainTextAsync("Игроки 1");
        await AssertPlayRefreshAsync(playUrl, "play-failed-refresh", status: 503, label: "Статус неизвестен");
        await Expect(Page.Locator("[data-population]")).ToHaveCountAsync(0);
        await Expect(Page.Locator(".join-panel__facts dd").First).ToHaveTextAsync("Нет свежих данных");
        await Expect(Page.Locator("[data-play-warning]")).ToBeVisibleAsync();
        await Expect(Page.Locator(".join-panel__command")).ToHaveTextAsync("connect play.example.test:27015");
        await AssertPlayRefreshAsync(playUrl, "play-recovered-refresh", status: 200, label: "Сервер отвечает");
        await Expect(Page.Locator("[data-population]")).ToBeVisibleAsync();
        await Expect(Page.Locator("[data-play-warning]")).ToBeHiddenAsync();
        requests.Should().Be(2);
    }

    [BrowserFact]
    public async Task Player_status_hidden_tab_stops_reads_and_resume_downgrades_expired_observation_before_refresh()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var body = await Page.ContentAsync();
        var requests = 0;
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        await Page.RouteAsync("**/play", async route =>
        {
            requests++;
            entered.TrySetResult();
            await release.Task;
            await route.FulfillAsync(new() { ContentType = "text/html", Body = body });
        });
        await SetLeaderboardHiddenAsync(true);
        await Page.Clock.RunForAsync(240_000);
        requests.Should().Be(0);
        await SetLeaderboardHiddenAsync(false);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(10));
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Статус неизвестен");
        await Expect(Page.Locator(".join-panel__facts dd").First).ToHaveTextAsync("Нет свежих данных");
        await Expect(Page.Locator("[data-copy-invite]")).ToBeHiddenAsync();
        release.SetResult();
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Сервер отвечает");
        requests.Should().Be(1);
    }

    [BrowserFact]
    public async Task Player_status_timeout_overlap_and_page_cache_lifecycle_are_bounded()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var requests = 0;
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        await Page.RouteAsync("**/play", async route =>
        {
            requests++;
            entered.TrySetResult();
            await release.Task;
            await route.AbortAsync();
        });
        await Page.Locator("[data-play-refresh]").ClickAsync();
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(10));
        await Page.Locator("[data-play-refresh]").DispatchEventAsync("click");
        await Page.Clock.RunForAsync(9_000);
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Статус неизвестен");
        requests.Should().Be(1);
        release.SetResult();
        await Page.EvaluateAsync("window.dispatchEvent(new Event('pagehide'))");
        await Page.Clock.RunForAsync(120_000);
        requests.Should().Be(1);
        await Page.EvaluateAsync("window.dispatchEvent(new Event('pageshow')); window.dispatchEvent(new Event('pageshow'))");
        await Expect(Page.Locator("#play-refresh-status")).ToContainTextAsync("Не удалось обновить");
        requests.Should().Be(2);
        await Page.Clock.RunForAsync(5_000);
        requests.Should().Be(2);
    }

    [BrowserFact]
    public async Task Player_status_rejects_missing_oversized_non_html_and_unsafe_refreshes()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var body = await Page.ContentAsync();
        var responses = new Queue<RouteFulfillOptions>([
            new() { ContentType = "text/html", Body = "<html>old page without status block</html>" },
            new() { ContentType = "text/html", Body = body + new string('x', 131_072) },
            new() { ContentType = "application/json", Body = "{}" },
            new() { ContentType = "text/html", Body = body.Replace("id=\"join-title\"", "id=\"join-title\" onclick=\"window.injected=true\"", StringComparison.Ordinal) }
        ]);
        await Page.RouteAsync("**/play", async route => await route.FulfillAsync(responses.Dequeue()));
        for (var i = 0; i < 4; i++)
        {
            await Page.Clock.RunForAsync(5_000);
            await Page.Locator("[data-play-refresh]").ClickAsync();
            await Expect(Page.Locator("#play-refresh-status")).ToContainTextAsync("Не удалось обновить");
            await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Статус неизвестен");
        }
        (await Page.EvaluateAsync<bool>("window.injected === true")).Should().BeFalse();
    }

    [BrowserFact]
    public async Task Player_status_without_javascript_keeps_server_rendering_and_manual_reload()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await using var context = await Browser.NewContextAsync(new() { JavaScriptEnabled = false, ViewportSize = new() { Width = 320, Height = 740 } });
        var page = await context.NewPageAsync();
        var fixture = factory.ClientOptions.BaseAddress;
        var expected = new Uri(fixture, "/play");
        var initial = await NavigateFixtureAsync(page, factory, "/play", "play-no-js-initial");
        await Expect(page.Locator(".join-panel__state"), DescribeFixtureResponse(page, initial, expected, "play-no-js-initial"))
            .ToHaveTextAsync("Сервер отвечает");

        var reload = await page.RunAndWaitForResponseAsync(
            () => page.Locator("[data-play-refresh]").ClickAsync(),
            response => response.Request.IsNavigationRequest);
        var reloadDetails = DescribeFixtureResponse(page, reload, expected, "play-no-js-reload");
        (reload.Ok && IsFixtureResponse(reload, expected)).Should().BeTrue("the manual reload must return the fixture document. {0}", reloadDetails);
        await Expect(page.Locator(".join-panel__facts dd").First, reloadDetails).ToHaveTextAsync("de_dust2");
        (await page.Locator("[data-play-refresh]").GetAttributeAsync("href")).Should().Be("/play");
    }

    [BrowserFact]
    public async Task Player_status_hiding_during_refresh_discards_response_and_retains_manual_recovery()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await InstallPlayClockAsync(factory);
        var body = await PlayBodyAsync(PlayServer("offline"));
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var requests = 0;
        await Page.RouteAsync("**/play", async route =>
        {
            requests++;
            entered.TrySetResult();
            await release.Task;
            await route.FulfillAsync(new() { ContentType = "text/html", Body = body });
        });
        await Page.Locator("[data-play-refresh]").ClickAsync();
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(10));
        await SetLeaderboardHiddenAsync(true);
        release.SetResult();
        await Page.Clock.RunForAsync(10_000);
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Сервер отвечает");
        await SetLeaderboardHiddenAsync(false);
        await Page.Locator("[data-play-refresh]").ClickAsync();
        await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync("Сервер не отвечает");
        requests.Should().Be(2);
    }

    private static PublicServerJoinResponse PlayServer(string state) => new(
        "GoldSrcOps", "play.example.test", 27015, state, "de_new", 2, 20, DateTimeOffset.UtcNow);

    private static async Task<string> PlayBodyAsync(
        PublicServerJoinResponse? server,
        HttpStatusCode? failure = null,
        string path = "/play")
    {
        var factory = new PublicDashboardWebApplicationFactory(serverJoinResponse: server, serverJoinFailureStatus: failure);
        await using var lifetime = factory.ConfigureAwait(false);
        using var client = factory.CreateClient();
        return await client.GetStringAsync(path).ConfigureAwait(false);
    }

    private async Task AssertPlayRefreshAsync(Uri expected, string stage, int status, string label)
    {
        IResponse? response = null;
        try
        {
            response = await Page.RunAndWaitForResponseAsync(
                () => Page.Clock.FastForwardAsync(60_000),
                item => !item.Request.IsNavigationRequest
                    && item.Request.Method.Equals("GET", StringComparison.Ordinal)
                    && IsFixtureResponse(item, expected)).ConfigureAwait(false);
            response.Status.Should().Be(status, "{0}", DescribeFixtureResponse(Page, response, expected, stage));
            await Expect(Page.Locator(".join-panel__state")).ToHaveTextAsync(label).ConfigureAwait(false);
        }
        catch (Exception error) when (error is PlaywrightException or TimeoutException)
        {
            throw new InvalidOperationException($"{DescribeFixtureResponse(Page, response, expected, stage)}; error={error.GetType().Name}");
        }
    }

    private async Task<IResponse> InstallPlayClockAsync(BrowserTokenBoundaryWebApplicationFactory factory)
    {
        var now = DateTime.UtcNow;
        await Page.Clock.InstallAsync(new ClockInstallOptions { TimeDate = now }).ConfigureAwait(false);
        await Page.Clock.PauseAtAsync(now.AddSeconds(1)).ConfigureAwait(false);
        return await NavigateFixtureAsync(Page, factory, "/play", "play-navigation")
            .ConfigureAwait(false);
    }
}
