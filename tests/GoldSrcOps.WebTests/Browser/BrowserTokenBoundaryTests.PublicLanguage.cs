using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Public_language_navigation_copy_and_mobile_layout_work_in_both_languages()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        foreach (var width in new[] { 1440, 390, 320 })
        {
            var viewport = new ViewportSize { Width = width, Height = 900 };
            await Page.SetViewportSizeAsync(viewport.Width, viewport.Height);
            await Page.GotoAsync(factory.ClientOptions.BaseAddress.AbsoluteUri);
            await Expect(Page.Locator(".server-hero figcaption")).ToContainTextAsync("Пример игры");
            await AssertSettledLayoutFitsViewportAsync(Page);
            await CaptureScreenshotIfRequestedAsync("home-ru", viewport);
            await Page.Locator(".intro__play").ClickAsync();
            await Expect(Page).ToHaveURLAsync(new Uri(factory.ClientOptions.BaseAddress, "/play").AbsoluteUri);
            await Expect(Page.Locator(".play-hero img")).ToHaveJSPropertyAsync("naturalWidth", 1920);
            await Expect(Page.Locator("h1")).ToHaveTextAsync("CS 1.6 с друзьями");
            await Expect(Page.Locator("#group summary")).ToHaveTextAsync("Как сыграть вместе");
            await Expect(Page.Locator("#group p")).ToHaveCountAsync(2);
            await AssertSettledLayoutFitsViewportAsync(Page);
            await CaptureScreenshotIfRequestedAsync("player-guide-ru", viewport);
            await Page.Locator(".public-language a[lang='en']").ClickAsync();
            await Expect(Page.Locator(".play-page")).ToHaveAttributeAsync("lang", "en");
            await Expect(Page).ToHaveTitleAsync("How to play CS 1.6 with friends on Steam | GoldSrcOps");
            await Expect(Page.Locator(".play-hero figcaption")).ToContainTextAsync("Gameplay preview");
            await Expect(Page.Locator("h1")).ToHaveTextAsync("CS 1.6 with friends");
            await Expect(Page.Locator("#group summary")).ToHaveTextAsync("How to play together");
            await Expect(Page.Locator("#group p")).ToHaveCountAsync(2);
            await Expect(Page.Locator(".play-hero img")).ToHaveJSPropertyAsync("naturalWidth", 1920);
            (await Page.Locator(".play-page").InnerTextAsync()).Should().NotMatchRegex("[А-Яа-я]");
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.__copiedCommand = value; }; }");
            await Page.Locator(".join-panel__copy").ClickAsync();
            await Expect(Page.Locator("#play-copy-status")).ToHaveTextAsync("Command copied.");
            (await Page.EvaluateAsync<string>("window.__copiedCommand")).Should().Be("connect play.example.test:27015");
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error('denied'); }; }");
            await Page.Locator(".join-panel__copy").ClickAsync();
            await Expect(Page.Locator("#play-copy-status")).ToHaveTextAsync("Select the entire command and copy it manually.");
            await AssertSettledLayoutFitsViewportAsync(Page);
            await CaptureScreenshotIfRequestedAsync("player-guide-en", viewport);
            await Page.Locator(".primary-nav a[href='/leaderboard?lang=en']").ClickAsync();
            await Expect(Page.Locator(".leaderboard-page")).ToHaveAttributeAsync("lang", "en");
            await Expect(Page.Locator("h1")).ToHaveTextAsync("Top 10 players");
            await Expect(Page.Locator(".leaderboard-rank").First).ToContainTextAsync("Legend");
            await Expect(Page.Locator(".leaderboard-rank-progress").First).ToHaveTextAsync("Highest rank");
            await Expect(Page.Locator(".primary-nav a[href='/leaderboard?lang=en']")).ToHaveAttributeAsync("aria-current", "page");
            await AssertSettledLayoutFitsViewportAsync(Page);
            await CaptureScreenshotIfRequestedAsync("leaderboard-en", viewport);
            await Page.Locator(".public-language a[lang='ru']").ClickAsync();
            await Expect(Page.Locator(".leaderboard-page")).ToHaveAttributeAsync("lang", "ru");
            await Expect(Page.Locator("h1")).ToHaveTextAsync("Топ-10 игроков");
            await AssertSettledLayoutFitsViewportAsync(Page);
            await CaptureScreenshotIfRequestedAsync("leaderboard-ru", viewport);
            await Page.Locator(".leaderboard-join").ClickAsync();
            await Expect(Page.Locator(".play-page")).ToHaveAttributeAsync("lang", "ru");
            await Page.Locator(".public-language a[lang='en']").ClickAsync();
            await Page.Locator(".brand").ClickAsync();
            await Expect(Page.Locator(".status-page")).ToHaveAttributeAsync("lang", "en");
            await AssertSettledLayoutFitsViewportAsync(Page);
            await CaptureScreenshotIfRequestedAsync("home-en", viewport);
            await AssertBrowserStorageIsEmptyAsync();
            (await Context.CookiesAsync()).Should().BeEmpty();
        }
    }

    [BrowserFact]
    public async Task Public_language_selection_and_refresh_work_without_javascript()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(serverJoinResponse: PlayServer("online") with { Players = 0 });
        factory.StartServer();
        var viewport = new ViewportSize { Width = 320, Height = 740 };
        await using var context = await Browser.NewContextAsync(new BrowserNewContextOptions { JavaScriptEnabled = false, ViewportSize = viewport });
        var page = await context.NewPageAsync();
        await page.GotoAsync(new Uri(factory.ClientOptions.BaseAddress, "/play?ref=ignored").AbsoluteUri);
        await Expect(page.Locator("#group")).ToContainTextAsync("Отправь друзьям ссылку");
        await Expect(page.Locator(".play-share a:visible")).ToHaveAttributeAsync("href", "/play");
        await Expect(page.Locator("[data-share-invite]")).ToBeHiddenAsync();
        await Expect(page.Locator("[data-copy-connect]")).ToBeHiddenAsync();
        await Expect(page.Locator(".join-panel__command")).ToContainTextAsync("connect ");
        await page.Locator(".public-language a[lang='en']").ClickAsync();
        await page.Locator("[data-play-refresh]").ClickAsync();
        await Expect(page.Locator("#group")).ToContainTextAsync("Send your friends this link");
        await Expect(page.Locator(".play-share a:visible")).ToHaveAttributeAsync("href", "/play?lang=en");
        await Expect(page.Locator(".play-page")).ToHaveAttributeAsync("lang", "en");
        await Expect(page.Locator("[data-play-refresh]")).ToHaveAccessibleNameAsync("Refresh status");
        await page.Locator(".primary-nav a[href='/leaderboard?lang=en']").ClickAsync();
        await page.Locator("[data-leaderboard-refresh]").ClickAsync();
        await Expect(page.Locator(".leaderboard-page")).ToHaveAttributeAsync("lang", "en");
        await Expect(page.Locator("[data-leaderboard-refresh]")).ToHaveTextAsync("Refresh");
        await page.Locator(".leaderboard-join").ClickAsync();
        await Expect(page).ToHaveTitleAsync("How to play CS 1.6 with friends on Steam | GoldSrcOps");
        await page.Locator(".public-language a[lang='ru']").ClickAsync();
        await Expect(page.Locator(".play-page")).ToHaveAttributeAsync("lang", "ru");
        (await context.CookiesAsync()).Should().BeEmpty();
    }

    [BrowserFact]
    public async Task English_refresh_retains_language_through_failure_mismatch_and_recovery_without_credentials()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await Page.GotoAsync(new Uri(factory.ClientOptions.BaseAddress, BrowserTokenBoundaryWebApplicationFactory.SignInPath).AbsoluteUri);
        (await Context.CookiesAsync()).Should().Contain(cookie => cookie.Name == BrowserTokenBoundaryWebApplicationFactory.AuthenticationCookieName);
        var now = DateTime.UtcNow;
        await Page.Clock.InstallAsync(new ClockInstallOptions { TimeDate = now });
        await Page.Clock.PauseAtAsync(now.AddSeconds(10));
        foreach (var name in new[] { "play", "leaderboard" })
        {
            var routePath = $"/{name}?lang=en";
            await Page.GotoAsync(new Uri(factory.ClientOptions.BaseAddress, routePath).AbsoluteUri);
            var html = await Page.ContentAsync();
            var requests = new List<IRequest>();
            await Page.RouteAsync("**" + routePath, route =>
            {
                requests.Add(route.Request);
                var body = requests.Count == 2 ? html.Replace("lang=\"en\"", "lang=\"ru\"", StringComparison.Ordinal) : html;
                var status = requests.Count == 1 ? 503 : 200;
                return route.FulfillAsync(new RouteFulfillOptions { ContentType = "text/html", Body = body, Status = status });
            });
            var play = string.Equals(name, "play", StringComparison.Ordinal);
            var failure = play
                ? "Couldn't refresh the status. Try again later or wait for the next update."
                : "Couldn't refresh the leaderboard. Try again later.";
            var success = play ? "Status refreshed." : "Leaderboard refreshed.";
            var stale = play ? "Server status unknown" : "Out of date";
            var fresh = play ? "Server online" : "Fresh snapshot";
            var status = Page.Locator($"#{name}-refresh-status");
            var state = Page.Locator(play ? ".join-panel__state" : ".leaderboard-state");
            for (var attempt = 1; attempt <= 3; attempt++)
            {
                await Page.RunAndWaitForResponseAsync(() => Page.Clock.FastForwardAsync(60_000), response => response.Url.EndsWith(routePath, StringComparison.Ordinal));
                await Expect(status).ToHaveTextAsync(attempt < 3 ? failure : success);
                await Expect(state).ToHaveTextAsync(attempt < 3 ? stale : fresh);
                requests.Count.Should().Be(attempt);
            }
            await Page.Clock.FastForwardAsync(5_000);
            await Page.RunAndWaitForResponseAsync(() => Page.Locator($"[data-{name}-refresh]").ClickAsync(), response => response.Url.EndsWith(routePath, StringComparison.Ordinal));
            await Expect(status).ToHaveTextAsync(success);
            requests.Count.Should().Be(4);
            foreach (var request in requests) await AssertAnonymousRefreshAsync(request);
            await Expect(Page.Locator($".{name}-page")).ToHaveAttributeAsync("lang", "en");
            AssertTokenFree(await Page.ContentAsync());
            await AssertBrowserStorageIsEmptyAsync();
            await Page.UnrouteAllAsync();
        }
    }
}
