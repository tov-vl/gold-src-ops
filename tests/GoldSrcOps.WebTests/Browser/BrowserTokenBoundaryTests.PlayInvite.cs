using System.Globalization;
using System.Net;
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

    [BrowserFact]
    public async Task Last_slot_keeps_join_and_sharing_visible_on_a_short_touch_screen()
    {
        var host = PlayServer("online") with { Name = "GoldSrcOps Fast Re-entry", Players = 31, MaxPlayers = 32, Bots = 0 };
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(
            serverJoinResponse: host with { NextGameStartsAtUtc = UpcomingGameStart() });
        factory.StartServer();
        var viewport = new ViewportSize { Width = 320, Height = 568 };
        await using var context = await Browser.NewContextAsync(
            new BrowserNewContextOptions { HasTouch = true, ViewportSize = viewport });
        var page = await context.NewPageAsync();
        await page.AddInitScriptAsync("Object.defineProperty(navigator, 'share', { value: async () => {} });");
        foreach (var (path, heading) in new[] { ("/play", "Ссылка на игру"), ("/play?lang=en", "Game link") })
        {
            await NavigateFixtureAsync(page, factory, path, "last-slot");
            await Expect(page.Locator(".play-share")).ToHaveAccessibleNameAsync(heading);
            foreach (var selector in new[] { "[data-game-link]", "[data-play-steam]", "[data-copy-invite]", "[data-share-invite]" })
            {
                await Expect(page.Locator(selector)).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
            }
        }
    }

    [BrowserFact]
    public async Task Native_sharing_uses_only_the_localized_link_and_leaves_copy_available()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(
            serverJoinResponse: PlayServer("online") with { Name = "GoldSrcOps Public CS 1.6", Players = 1, MaxPlayers = 32, Bots = 0 })
        { PlayActionsEnabled = true };
        factory.StartServer();
        await Page.SetViewportSizeAsync(320, 568);
        await Page.AddInitScriptAsync("""
            window.actions = [];
            const fetchPage = window.fetch;
            window.fetch = (url, options) => {
                if (url !== "/play/action") return fetchPage(url, options);
                window.actions.push(...options.body);
                return Promise.resolve(new Response());
            };
            Object.defineProperty(navigator, "canShare", { value: data => {
                if (location.hash === "#error") throw new Error();
                return location.hash !== "#unsupported" && data.url.startsWith(location.origin + "/play");
            }});
            Object.defineProperty(navigator, "share", { value: async data => {
                window.shared = data;
                if (window.failure) throw new DOMException("Test", window.failure);
            }});
            """);
        var share = Page.Locator("[data-share-invite]");
        var copy = Page.Locator("[data-copy-invite]");
        var status = Page.Locator("#play-share-status");
        foreach (var language in new[] { "ru", "en" })
        {
            var english = string.Equals(language, "en", StringComparison.Ordinal);
            var target = new Uri(factory.ClientOptions.BaseAddress, english ? "/play?lang=en" : "/play").AbsoluteUri;
            await NavigateFixtureAsync(Page, factory, $"/play?lang={language}&ref=ignored#unused", "native-share");
            await Expect(Page.Locator(".play-share__pc")).ToHaveTextAsync(english
                ? "Open this link on a PC with Steam and CS 1.6."
                : "Открой ссылку на ПК со Steam и CS 1.6.");
            await Expect(share).ToHaveTextAsync(english ? "Share" : "Поделиться");
            await Expect(share).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
            await Expect(copy).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 });
            await CaptureScreenshotIfRequestedAsync($"play-share-native-{language}", new ViewportSize { Width = 320, Height = 568 });
            await share.PressAsync("Enter");
            (await Page.EvaluateAsync<string>("window.shared.url")).Should().Be(target);
            (await Page.EvaluateAsync<string>("Object.keys(window.shared).join()")).Should().Be("url");
            await Expect(status).ToBeEmptyAsync();
            await Page.EvaluateAsync("window.failure = 'AbortError'");
            await share.ClickAsync();
            await Expect(share).ToBeEnabledAsync();
            await Expect(status).ToBeEmptyAsync();
            await Page.EvaluateAsync("window.failure = 'NotAllowedError'");
            await share.ClickAsync();
            await Expect(status).ToContainTextAsync(english ? "Copy the link" : "Скопируй ссылку");
            (await Page.EvaluateAsync<int>("window.actions.length")).Should().Be(0);
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.copied = value; }; }");
            await copy.ClickAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be(target);
            (await Page.EvaluateAsync<string>("window.actions.join()")).Should().Be("4");
            await Page.Locator("details.connection-help summary").ClickAsync();
            await Expect(Page.Locator("details.connection-help[open]")).ToContainTextAsync(english ? "~ key below Esc" : "~ под Esc");
        }

        foreach (var path in new[] { "/play?ref=ignored#unsupported", "/play?lang=en#error" })
        {
            await NavigateFixtureAsync(Page, factory, path, "native-share-unavailable");
            await Expect(share).ToBeHiddenAsync();
            await Expect(copy).ToBeVisibleAsync();
        }
    }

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
            await Expect(Page.Locator("#play-title")).ToHaveTextAsync(english ? "CS 1.6 with friends" : "CS 1.6 с друзьями").ConfigureAwait(false);
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync(string.Create(CultureInfo.InvariantCulture, $"{players} / 32")).ConfigureAwait(false);
            var copy = Page.Locator("[data-copy-invite]");
            foreach (var (width, height) in viewports)
            {
                await Page.SetViewportSizeAsync(width, height).ConfigureAwait(false);
                await AssertSettledLayoutFitsViewportAsync(Page).ConfigureAwait(false);
                await Expect(Page.Locator(".play-share__invite")).ToHaveTextAsync(english ? "Invite friends" : "Пригласить друзей").ConfigureAwait(false);
                await Expect(Page.Locator(".play-share__pc")).ToBeVisibleAsync(new LocatorAssertionsToBeVisibleOptions { Visible = width <= 920 }).ConfigureAwait(false);
                await CaptureScreenshotIfRequestedAsync($"play-{scenario}-{language}", new ViewportSize { Width = width, Height = height }).ConfigureAwait(false);
                await Expect(Page.Locator(".public-language")).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 }).ConfigureAwait(false);
                await Expect(copy).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 }).ConfigureAwait(false);
                await Expect(Page.Locator(".join-panel__steam")).ToBeInViewportAsync(new LocatorAssertionsToBeInViewportOptions { Ratio = 1 }).ConfigureAwait(false);
            }

            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.copied = value; }; }").ConfigureAwait(false);
            await copy.ClickAsync().ConfigureAwait(false);
            (await Page.EvaluateAsync<string>("window.copied").ConfigureAwait(false)).Should().Be(target);
            var status = Page.Locator("#play-share-status");
            await Expect(status).ToHaveTextAsync(english ? "Link copied." : "Ссылка скопирована.").ConfigureAwait(false);
            await Page.Locator("[data-copy-connect]").ClickAsync().ConfigureAwait(false);
            (await Page.EvaluateAsync<string>("window.copied").ConfigureAwait(false)).Should().Be("connect play.example.test:27015");
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error(); }; }").ConfigureAwait(false);
            await copy.ClickAsync().ConfigureAwait(false);
            await Expect(status).ToHaveTextAsync(english ? "Select the link and copy it manually." : "Выдели ссылку и скопируй ее вручную.").ConfigureAwait(false);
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
        await Page.AddInitScriptAsync("""
            Object.defineProperty(navigator, "share", { value: async data => { window.shared = data.url; } });
            """);
        foreach (var path in new[] { "/play", "/play?lang=en" })
        {
            var target = new Uri(factory.ClientOptions.BaseAddress, path);
            await NavigateFixtureAsync(Page, factory, path, "play-invitation");
            var available = await PlayBodyAsync(empty, path: path);
            var occupied = await PlayBodyAsync(empty with { Players = 1 }, path: path);
            var lastSlot = await PlayBodyAsync(empty with { Players = 31 }, path: path);
            var full = await PlayBodyAsync(empty with { Players = 32 }, path: path);
            var unavailable = await PlayBodyAsync(server: null, HttpStatusCode.NotFound, path);
            var invalid = occupied.Replace("data-share-url", "data-invalid-link", StringComparison.Ordinal);
            var bodies = new Queue<string>([available, occupied, lastSlot, full, occupied, available, unavailable, occupied, invalid, available, "<html></html>"]);
            await Page.RouteAsync(target.AbsoluteUri, route => route.FulfillAsync(new RouteFulfillOptions { ContentType = "text/html", Body = bodies.Dequeue() }));
            var button = Page.Locator("[data-copy-invite]");
            var native = Page.Locator("[data-share-invite]");
            var invite = Page.Locator(".play-share__invite");
            var refresh = Page.Locator("[data-play-refresh]");
            await button.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator("#play-refresh-status")).ToHaveTextAsync(
                string.Equals(path, "/play", StringComparison.Ordinal) ? "Статус обновлен." : "Status refreshed.");
            await Expect(button).ToBeFocusedAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync("1 / 32");
            await Expect(button).ToBeFocusedAsync();
            await Expect(invite).ToBeVisibleAsync();
            await Expect(button).ToBeVisibleAsync();

            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.copied = value; }; }");
            await button.PressAsync("Enter");
            await Expect(Page.Locator("#play-share-status")).Not.ToBeEmptyAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be(target.AbsoluteUri);
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator(".join-panel__facts")).ToContainTextAsync("31 / 32");
            await Expect(Page.Locator(".join-panel__full")).ToContainTextAsync(string.Equals(path, "/play", StringComparison.Ordinal) ? "одно место" : "One spot");
            await Expect(invite).ToHaveTextAsync(string.Equals(path, "/play", StringComparison.Ordinal) ? "Ссылка на игру" : "Game link");
            await Expect(button).ToBeFocusedAsync();
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error(); }; }");
            await button.ClickAsync();
            await Expect(Page.Locator("[data-share-url]")).ToHaveTextAsync(target.AbsoluteUri);
            await Expect(Page.Locator("[data-share-url]")).ToBeVisibleAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(Page.Locator(".join-panel__full")).ToContainTextAsync(string.Equals(path, "/play", StringComparison.Ordinal) ? "Все места заняты" : "Server full");
            await Expect(button).ToBeHiddenAsync();
            await Expect(native).ToBeHiddenAsync();
            await Expect(refresh).ToBeFocusedAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(button).ToBeVisibleAsync();
            await Expect(Page.Locator("[data-share-url]")).ToBeHiddenAsync();
            await Expect(invite).ToBeVisibleAsync();
            await Expect(invite).ToHaveTextAsync(string.Equals(path, "/play", StringComparison.Ordinal) ? "Пригласить друзей" : "Invite friends");
            await button.ClickAsync();
            var manualLink = Page.Locator("[data-share-url]");
            await Expect(manualLink).ToBeVisibleAsync();
            await manualLink.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(invite).ToBeVisibleAsync();
            await Expect(manualLink).ToBeFocusedAsync();
            await Expect(manualLink).ToHaveTextAsync(target.AbsoluteUri);
            await native.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(native).ToHaveCountAsync(0);
            await Expect(refresh).ToBeFocusedAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(native).ToBeVisibleAsync();
            await native.ClickAsync();
            (await Page.EvaluateAsync<string>("window.shared")).Should().Be(target.AbsoluteUri);
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.restored = value; }; }");
            await button.ClickAsync();
            (await Page.EvaluateAsync<string>("window.restored")).Should().Be(target.AbsoluteUri);
            await button.FocusAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(button).ToBeHiddenAsync();
            await Expect(native).ToBeHiddenAsync();
            await Expect(refresh).ToBeFocusedAsync();
            await Expect(Page.Locator("[data-play-warning]")).ToBeVisibleAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(native).ToBeVisibleAsync();
            await Page.Clock.FastForwardAsync(60_000);
            await Expect(native).ToBeHiddenAsync();
            await Expect(Page.Locator("[data-play-warning]")).ToBeVisibleAsync();
            bodies.Should().BeEmpty();
        }
    }
}
