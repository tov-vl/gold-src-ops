using System.Globalization;
using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public Task Empty_server_offers_only_the_localized_play_link_and_a_manual_fallback() =>
        AssertPlayInvitationAsync(0, "empty");

    [BrowserFact]
    public Task Host_can_share_the_localized_link_after_joining_on_desktop_and_mobile() =>
        AssertPlayInvitationAsync(1, "host");

    private async Task AssertPlayInvitationAsync(int players, string scenario)
    {
        var factory = new BrowserTokenBoundaryWebApplicationFactory(
            serverJoinResponse: PlayServer("online") with { Name = "GoldSrcOps Public CS 1.6", Players = players, MaxPlayers = 32 });
        await using var lifetime = factory.ConfigureAwait(false);
        factory.StartServer();
        var origin = factory.ClientOptions.BaseAddress;
        (int Width, int Height)[] viewports =
            [(320, 568), (320, 640), (360, 640), (375, 667), (390, 844), (920, 768), (920, 844), (921, 844), (1440, 844)];
        foreach (var language in new[] { "ru", "en" })
        {
            var english = string.Equals(language, "en", StringComparison.Ordinal);
            var target = new Uri(origin, english ? "/play?lang=en" : "/play").AbsoluteUri;
            await NavigateFixtureAsync(Page, factory, $"/play?lang={language}&ref=ignored#unused", "play-share").ConfigureAwait(false);
            await Expect(Page.Locator("#join-title")).ToHaveTextAsync("GoldSrcOps Fast Re-entry").ConfigureAwait(false);
            await Expect(Page.Locator(".play-intro .eyebrow")).ToHaveTextAsync("Counter-Strike 1.6").ConfigureAwait(false);
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync(string.Create(CultureInfo.InvariantCulture, $"{players} / 32")).ConfigureAwait(false);
            var copy = Page.Locator("[data-copy-invite]");
            foreach (var (width, height) in viewports)
            {
                await Page.SetViewportSizeAsync(width, height).ConfigureAwait(false);
                await AssertSettledLayoutFitsViewportAsync(Page).ConfigureAwait(false);
                await Expect(Page.Locator(".play-share__invite")).ToBeVisibleAsync(new LocatorAssertionsToBeVisibleOptions { Visible = players == 0 }).ConfigureAwait(false);
                await Expect(Page.Locator(".play-share__pc")).ToBeVisibleAsync(new LocatorAssertionsToBeVisibleOptions { Visible = players > 0 && width <= 920 }).ConfigureAwait(false);
                await CaptureScreenshotIfRequestedAsync($"play-{scenario}-{language}", new ViewportSize { Width = width, Height = height }).ConfigureAwait(false);
                await Expect(Page.Locator(".public-language")).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 }).ConfigureAwait(false);
                await Expect(copy).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 }).ConfigureAwait(false);
                await Expect(Page.Locator(".join-panel__steam")).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 }).ConfigureAwait(false);
            }

            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.copied = value; }; }").ConfigureAwait(false);
            await copy.ClickAsync().ConfigureAwait(false);
            (await Page.EvaluateAsync<string>("window.copied").ConfigureAwait(false)).Should().Be(target);
            var status = Page.Locator("#play-share-status");
            await Expect(status).ToHaveTextAsync(english ? "Play page link copied." : "Ссылка на страницу игры скопирована.").ConfigureAwait(false);
            await Page.Locator("[data-copy-connect]").ClickAsync().ConfigureAwait(false);
            (await Page.EvaluateAsync<string>("window.copied").ConfigureAwait(false)).Should().Be("connect play.example.test:27015");
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error(); }; }").ConfigureAwait(false);
            await copy.ClickAsync().ConfigureAwait(false);
            await Expect(status).ToHaveTextAsync(english ? "Copy the link manually." : "Скопируй ссылку вручную.").ConfigureAwait(false);
            await Expect(Page.Locator("[data-share-url]")).ToHaveTextAsync(target).ConfigureAwait(false);
            await Expect(Page.Locator("[data-share-url]")).ToBeVisibleAsync().ConfigureAwait(false);
            await Expect(Page.Locator("#play-copy-status")).Not.ToBeEmptyAsync().ConfigureAwait(false);
        }
    }

    [BrowserFact]
    public async Task Refresh_withdraws_stale_invitations_and_distinguishes_occupied_and_full_servers()
    {
        var empty = PlayServer("online") with { Players = 0, MaxPlayers = 32 };
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(serverJoinResponse: empty);
        factory.StartServer();
        var now = DateTime.UtcNow;
        await Page.Clock.InstallAsync(new ClockInstallOptions { TimeDate = now });
        await Page.Clock.PauseAtAsync(now.AddSeconds(1));

        await Page.SetViewportSizeAsync(1440, 900);
        foreach (var path in new[] { "/play", "/play?lang=en" })
        {
            var target = new Uri(factory.ClientOptions.BaseAddress, path);
            await NavigateFixtureAsync(Page, factory, path, "play-invitation");
            var available = await PlayBodyAsync(empty, path: path);
            var occupied = await PlayBodyAsync(empty with { Players = 1 }, path: path);
            var lastSlot = await PlayBodyAsync(empty with { Players = 31 }, path: path);
            var full = await PlayBodyAsync(empty with { Players = 32 }, path: path);
            var bodies = new Queue<string>([available, occupied, lastSlot, full, occupied, available, "<html></html>"]);
            await Page.RouteAsync(target.AbsoluteUri, route => route.FulfillAsync(new RouteFulfillOptions { ContentType = "text/html", Body = bodies.Dequeue() }));
            var button = Page.Locator("[data-copy-invite]");
            var invite = Page.Locator(".play-share__invite");
            var refresh = Page.Locator("[data-play-refresh]");
            await button.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator("#play-refresh-status")).ToHaveTextAsync(
                string.Equals(path, "/play", StringComparison.Ordinal) ? "Проверка завершена." : "Check complete.");
            await Expect(button).ToBeFocusedAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync("1 / 32");
            await Expect(button).ToBeFocusedAsync();
            await Expect(invite).ToBeHiddenAsync();
            await Expect(button).ToBeVisibleAsync();

            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.copied = value; }; }");
            await button.PressAsync("Enter");
            await Expect(Page.Locator("#play-share-status")).Not.ToBeEmptyAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be(target.AbsoluteUri);
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync("31 / 32");
            await Expect(button).ToBeFocusedAsync();
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error(); }; }");
            await button.ClickAsync();
            await Expect(Page.Locator("[data-share-url]")).ToHaveTextAsync(target.AbsoluteUri);
            await Expect(Page.Locator("[data-share-url]")).ToBeVisibleAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator(".join-panel__full")).ToBeVisibleAsync();
            await Expect(button).ToBeHiddenAsync();
            await Expect(refresh).ToBeFocusedAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(button).ToBeVisibleAsync();
            await Expect(Page.Locator("[data-share-url]")).ToBeHiddenAsync();
            await Expect(invite).ToBeHiddenAsync();
            await button.ClickAsync();
            var manualLink = Page.Locator("[data-share-url]");
            await Expect(manualLink).ToBeVisibleAsync();
            await manualLink.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(invite).ToBeVisibleAsync();
            await Expect(manualLink).ToBeFocusedAsync();
            await Expect(manualLink).ToHaveTextAsync(target.AbsoluteUri);
            await button.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(button).ToBeHiddenAsync();
            await Expect(refresh).ToBeFocusedAsync();
            await Expect(Page.Locator("[data-play-warning]")).ToBeVisibleAsync();
            bodies.Should().BeEmpty();
        }
    }
}
