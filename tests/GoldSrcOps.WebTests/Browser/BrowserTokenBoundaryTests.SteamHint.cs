using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Steam_hint_requires_user_activation_and_keeps_retry_and_copy_available_without_metrics()
    {
        await using var factory = PlayActionSite(enabled: false);
        factory.StartServer();
        await using var interception = await InterceptSteamAsync();
        await Page.SetViewportSizeAsync(320, 568);
        foreach (var path in new[] { "/", "/?lang=en", "/play?ref=hszn", "/play?lang=en&ref=cs-trackers" })
        {
            await NavigateFixtureAsync(Page, factory, path, "steam-hint");
            var url = Page.Url;
            var steam = Page.Locator("[data-play-steam]");
            var hint = Page.Locator(".steam-retry");
            var english = path.Contains("lang=en", StringComparison.Ordinal);
            await Expect(hint).ToBeHiddenAsync();
            await steam.EvaluateAsync("link => link.click()");
            await Expect(hint).ToBeHiddenAsync();

            await steam.PressAsync("Enter");
            await Expect(hint).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
            await Expect(hint).ToContainTextAsync(english ? "Game didn't open?" : "Игра не открылась?");
            await Expect(steam).ToBeFocusedAsync();
            await steam.ClickAsync();
            await Expect(Page).ToHaveURLAsync(url);
            (await Page.EvaluateAsync<string[]>("window.steamAttempts")).Should().Equal(
                "steam://connect/play.example.test:27015", "steam://connect/play.example.test:27015");
            if (path.StartsWith("/play", StringComparison.Ordinal))
            {
                await Expect(Page.Locator("details.connection-help[open]")).ToHaveCountAsync(0);
                await Expect(Page.Locator("[data-copy-invite]")).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
            }
            else
            {
                await Page.Locator(".console-details summary").ClickAsync();
            }

            var steps = Page.Locator(".command-block [data-steam-hint]");
            await Expect(steps).ToBeVisibleAsync();
            await Expect(steps).ToContainTextAsync(english ? "~ below Esc" : "~ под Esc");
            await Expect(steps).ToContainTextAsync("Enter");
            await Page.Locator("[data-copy-connect]").ClickAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be("connect play.example.test:27015");
        }
    }

    [BrowserFact]
    public async Task Steam_hint_survives_status_updates_only_for_the_attempted_address()
    {
        await using var factory = PlayActionSite(enabled: false);
        factory.StartServer();
        await using var interception = await InterceptSteamAsync();
        await InstallPlayClockAsync(factory);
        var url = new Uri(factory.ClientOptions.BaseAddress, "/play");
        var steam = Page.Locator("[data-play-steam]");
        var hint = Page.Locator(".steam-retry");
        var label = Page.Locator(".join-panel__command-label");
        await steam.ClickAsync();
        await Expect(hint).ToBeVisibleAsync();
        await Expect(label).ToBeHiddenAsync();

        var sameAddress = await PlayBodyAsync(PlayServer("online") with { Map = "de_train" });
        var newAddress = await PlayBodyAsync(PlayServer("online") with { Host = "new.example.test" });
        var responses = new Queue<string>([sameAddress, newAddress]);
        await Page.RouteAsync("**/play", route => route.FulfillAsync(
            new RouteFulfillOptions { ContentType = "text/html", Body = responses.Dequeue() }));
        await AssertPlayRefreshAsync(url, "steam-same-address", status: 200, label: "Сервер отвечает");
        await Expect(Page.Locator(".join-panel__facts dd").First).ToHaveTextAsync("de_train");
        await Expect(hint).ToBeVisibleAsync();

        await AssertPlayRefreshAsync(url, "steam-new-address", status: 200, label: "Сервер отвечает");
        await Expect(steam).ToHaveAttributeAsync("href", "steam://connect/new.example.test:27015");
        await Expect(hint).ToBeHiddenAsync();
        await Expect(label).ToBeVisibleAsync();
        await steam.ClickAsync();
        await Expect(hint).ToBeVisibleAsync();
        await Page.Locator("[data-copy-connect]").ClickAsync();
        (await Page.EvaluateAsync<string>("window.copied")).Should().Be("connect new.example.test:27015");
    }

    private Task<IAsyncDisposable> InterceptSteamAsync() => Page.AddInitScriptAsync("""
        window.steamAttempts = [];
        navigator.clipboard.writeText = async value => { window.copied = value; };
        window.addEventListener("click", event => {
            const link = event.target.closest("a[href^='steam:']");
            if (!link) return;
            if (event.isTrusted && !event.defaultPrevented) window.steamAttempts.push(link.getAttribute("href"));
            event.preventDefault();
        });
        """);
}
