using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Empty_server_offers_only_the_localized_play_link_and_a_manual_fallback()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(
            serverJoinResponse: PlayServer("online") with { Name = "GoldSrcOps Public CS 1.6", Players = 0, MaxPlayers = 32 });
        factory.StartServer();
        var origin = factory.ClientOptions.BaseAddress;
        foreach (var language in new[] { "ru", "en" })
        {
            var english = string.Equals(language, "en", StringComparison.Ordinal);
            var target = new Uri(origin, english ? "/play?lang=en" : "/play").AbsoluteUri;
            await Page.GotoAsync(new Uri(origin, $"/play?lang={language}&ref=ignored#unused").AbsoluteUri);
            await Expect(Page.Locator("#join-title")).ToHaveTextAsync("GoldSrcOps Fast Re-entry");
            await Expect(Page.Locator(".play-intro .eyebrow")).ToHaveTextAsync("Counter-Strike 1.6");
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync("0 / 32");
            var copy = Page.Locator("[data-copy-invite]");
            foreach (var width in new[] { 320, 390, 1440 })
            {
                var height = width == 320 ? 640 : 844;
                await Page.SetViewportSizeAsync(width, height);
                await AssertSettledLayoutFitsViewportAsync(Page);
                await CaptureScreenshotIfRequestedAsync($"play-empty-{language}", new ViewportSize { Width = width, Height = height });
                await Expect(copy).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
                await Expect(Page.Locator(".join-panel__steam")).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
            }

            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.copied = value; }; }");
            await copy.ClickAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be(target);
            var status = Page.Locator("#play-share-status");
            await Expect(status).ToHaveTextAsync(english ? "Play page link copied." : "Ссылка на страницу игры скопирована.");
            await Page.Locator("[data-copy-connect]").ClickAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be("connect play.example.test:27015");
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error(); }; }");
            await copy.ClickAsync();
            await Expect(status).ToHaveTextAsync(english ? "Copy the link manually." : "Скопируй ссылку вручную.");
            await Expect(Page.Locator("[data-share-url]")).ToHaveTextAsync(target);
            await Expect(Page.Locator("[data-share-url]")).ToBeVisibleAsync();
            await Expect(Page.Locator("#play-copy-status")).Not.ToBeEmptyAsync();
        }
    }

    [BrowserFact]
    public async Task Refresh_withdraws_stale_invitations_and_distinguishes_occupied_and_full_servers()
    {
        var empty = PlayServer("online") with { Players = 0, MaxPlayers = 4 };
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(serverJoinResponse: empty);
        factory.StartServer();
        await Page.SetViewportSizeAsync(390, 844);
        await InstallPlayClockAsync(factory);
        var available = await PlayBodyAsync(empty);
        var occupied = await PlayBodyAsync(empty with { Players = 1 });
        var full = await PlayBodyAsync(empty with { Players = 4 });
        var bodies = new Queue<string>([available, occupied, full, available, "<html></html>"]);
        await Page.RouteAsync("**/play", route => route.FulfillAsync(new RouteFulfillOptions { ContentType = "text/html", Body = bodies.Dequeue() }));
        var button = Page.Locator("[data-copy-invite]");
        var invite = Page.Locator(".play-share__invite");
        await button.FocusAsync();
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(Page.Locator("#play-refresh-status")).ToHaveTextAsync("Проверка завершена.");
        await Expect(button).ToBeFocusedAsync();
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(Page.Locator(".play-share__pc")).ToBeVisibleAsync();
        await Expect(invite).ToBeHiddenAsync();
        await Page.SetViewportSizeAsync(1440, 900);
        await Expect(button).ToBeHiddenAsync();
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(Page.Locator(".join-panel__full")).ToBeVisibleAsync();
        await Expect(button).ToBeHiddenAsync();
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(invite).ToBeVisibleAsync();
        await button.FocusAsync();
        await Page.Clock.FastForwardAsync(60_000);
        await Expect(button).ToBeHiddenAsync();
        await Expect(Page.Locator("[data-play-refresh]")).ToBeFocusedAsync();
        await Expect(Page.Locator("[data-play-warning]")).ToBeVisibleAsync();
        bodies.Should().BeEmpty();
    }
}
