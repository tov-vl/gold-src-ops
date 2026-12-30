using AwesomeAssertions;
using GoldSrcOps.WebTests.Services;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Public_play_actions_use_one_anonymous_byte_in_both_languages()
    {
        await using var factory = PlayActionSite(enabled: true);
        factory.StartServer();
        var origin = factory.ClientOptions.BaseAddress;
        var endpoint = new Uri(origin, "/play/action").AbsoluteUri;
        await SignInToFixtureAsync(Page, factory);
        await Expect(Page).ToHaveURLAsync(new Uri(origin, "/operator/servers").AbsoluteUri);
        await Expect(Page.Locator("script[data-play-actions]")).ToHaveCountAsync(0);
        await Page.AddInitScriptAsync("""
            navigator.clipboard.writeText = async () => {};
            window.addEventListener("click", event => {
                if (event.target.closest('a[href^="steam:"]')) event.preventDefault();
            });
            """);

        foreach (var language in new[] { "ru", "en" })
        {
            await Page.GotoAsync(new Uri(origin, $"/?lang={language}&ref=must-stay-local").AbsoluteUri);
            // Navigation can discard the outgoing document before Chromium sees the reply.
            var guide = await Page.RunAndWaitForRequestAsync(() => Page.Locator(".intro__play").ClickAsync(), endpoint);
            guide.PostDataBuffer.Should().Equal(1);
            await Expect(Page.Locator(".play-page")).ToHaveAttributeAsync("lang", language);
            await ReportAsync(() => Page.Locator(".join-panel__steam").ClickAsync(), 2);
            await ReportAsync(() => Page.Locator("[data-copy-connect]").ClickAsync(), 3);
            await ReportAsync(() => Page.Locator("[data-copy-invite]").ClickAsync(), 4);
            await Page.EvaluateAsync("""
                async () => {
                    const details = document.querySelector("details.connection-help");
                    await new Promise(resolve => {
                        details.addEventListener("toggle", resolve, { once: true });
                        details.open = true;
                    });
                    details.open = false;
                }
                """);
            var help = Page.Locator("details.connection-help summary");
            await ReportAsync(() => help.PressAsync("Enter"), 5);
            await help.PressAsync("Enter");
            await Expect(Page.Locator("details.connection-help[open]")).ToHaveCountAsync(0);
            await Page.RunAndWaitForResponseAsync(
                () => Page.Locator("[data-play-refresh]").ClickAsync(),
                response => string.Equals(response.Request.Method, "GET", StringComparison.Ordinal) &&
                            string.Equals(new Uri(response.Url).AbsolutePath, "/play", StringComparison.Ordinal));
            await Page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error(); }; }");
            await Page.Locator("[data-copy-invite]").ClickAsync();
            await Expect(Page.Locator("[data-share-url]")).ToBeVisibleAsync();
            await Page.Locator("[data-copy-connect]").ClickAsync();
            await Expect(Page.Locator("#play-copy-status")).Not.ToBeEmptyAsync();
            await ReportAsync(() => help.ClickAsync(), 5);
        }

        var counts = PublicPlayMeasurementCapture.Read(factory.Services);
        counts.Should().HaveCount(5);
        counts["guide_click"].Should().Be(2);
        counts["steam_click"].Should().Be(2);
        counts["command_copy"].Should().Be(2);
        counts["invite_copy"].Should().Be(2);
        counts["help_open"].Should().Be(4);
        return;

        async Task ReportAsync(Func<Task> activate, byte code)
        {
            var response = await Page.RunAndWaitForResponseAsync(activate, endpoint).ConfigureAwait(false);
            response.Status.Should().Be(204);
            response.Request.Method.Should().Be("POST");
            response.Request.PostDataBuffer.Should().Equal(code);
            var headers = await response.Request.AllHeadersAsync().ConfigureAwait(false);
            headers["content-type"].Should().Be("application/octet-stream");
            headers["sec-fetch-site"].Should().Be("same-origin");
            headers.Keys.Should().NotIntersectWith(["cookie", "authorization", "referer"]);
        }
    }

    [BrowserFact]
    public async Task Public_play_actions_distinguish_guide_links_from_rank_help_and_repeat_navigation()
    {
        await using var factory = PlayActionSite(enabled: true);
        factory.StartServer();
        var origin = factory.ClientOptions.BaseAddress;
        var endpoint = new Uri(origin, "/play/action").AbsoluteUri;
        await Page.AddInitScriptAsync("""
            navigator.clipboard.writeText = async () => {};
            window.addEventListener("click", event => {
                if (event.target.closest("a")) event.preventDefault();
            });
            """);

        await Page.GotoAsync(new Uri(origin, "/leaderboard?lang=en").AbsoluteUri);
        await Page.Locator(".rank-help summary").ClickAsync();
        await Page.Locator(".leaderboard-rank-guide").ClickAsync();
        await Page.EvaluateAsync("document.querySelector('.leaderboard-join').click()");
        await Page.RunAndWaitForResponseAsync(() => Page.Locator(".leaderboard-join").ClickAsync(), endpoint);
        await Page.RunAndWaitForResponseAsync(() => Page.Locator(".primary-nav a[href^='/play']").ClickAsync(), endpoint);
        await Page.GotoAsync(new Uri(origin, "/play").AbsoluteUri);
        await Page.Locator(".primary-nav a[href='/play']").ClickAsync();
        await Page.RunAndWaitForResponseAsync(() => Page.Locator(".join-panel__help a").ClickAsync(), endpoint);
        await Expect(Page.Locator("#connection-help")).ToBeFocusedAsync();
        await Page.GotoAsync(origin.AbsoluteUri);
        await Page.RunAndWaitForResponseAsync(() => Page.Locator(".public-server__connect .intro__play").ClickAsync(), endpoint);
        await Page.RunAndWaitForResponseAsync(() => Page.Locator(".public-server__steam").ClickAsync(), endpoint);
        await Page.Locator(".console-details summary").ClickAsync();
        await Page.RunAndWaitForResponseAsync(() => Page.Locator("[data-copy-connect]").ClickAsync(), endpoint);

        var counts = PublicPlayMeasurementCapture.Read(factory.Services);
        counts["guide_click"].Should().Be(3);
        counts["steam_click"].Should().Be(1);
        counts["command_copy"].Should().Be(1);
        counts["help_open"].Should().Be(1);
        counts.Values.Sum().Should().Be(6);
    }

    [BrowserFact]
    public async Task Public_play_actions_never_block_copy_or_navigation_if_reporting_fails_or_is_disabled()
    {
        foreach (var enabled in new[] { false, true })
        {
            await using var factory = PlayActionSite(enabled);
            factory.StartServer();
            var origin = factory.ClientOptions.BaseAddress;
            await Page.GotoAsync(new Uri(origin, "/").AbsoluteUri);
            await Page.EvaluateAsync("""
                () => {
                    window.attempts = 0;
                    navigator.clipboard.writeText = async value => { window.copied = value; };
                    window.fetch = async () => { window.attempts++; throw new Error(); };
                }
                """);
            await Page.Locator(".console-details summary").ClickAsync();
            await Page.Locator("[data-copy-connect]").ClickAsync();
            await Expect(Page.Locator("#public-server-copy-status")).Not.ToBeEmptyAsync();
            (await Page.EvaluateAsync<string>("window.copied")).Should().Be("connect play.example.test:27015");
            (await Page.EvaluateAsync<int>("window.attempts")).Should().Be(enabled ? 1 : 0);
            await Page.Locator(".public-server__connect .intro__play").ClickAsync();
            await Expect(Page.Locator(".join-panel__steam")).ToBeVisibleAsync();
            PublicPlayMeasurementCapture.Read(factory.Services).Values.Sum().Should().Be(0);
        }
    }

    private static BrowserTokenBoundaryWebApplicationFactory PlayActionSite(bool enabled) =>
        new(serverJoinResponse: PlayServer("online")) { PlayActionsEnabled = enabled };
}
