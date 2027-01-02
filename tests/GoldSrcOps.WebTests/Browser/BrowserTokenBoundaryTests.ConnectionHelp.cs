using System.Net;
using AwesomeAssertions;
using GoldSrcOps.WebTests.Services;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Connection_help_keeps_the_loaded_guide_when_a_second_request_would_fail()
    {
        await using var factory = PlayActionSite(enabled: true);
        factory.StartServer();
        var origin = factory.ClientOptions.BaseAddress;
        var endpoint = new Uri(origin, "/play/action").AbsoluteUri;
        var openings = 0;
        foreach (var guide in new[] { "/play", "/play?lang=en" })
        {
            var url = new Uri(origin, guide).AbsoluteUri;
            var separator = guide.Contains('?', StringComparison.Ordinal) ? '&' : '?';
            foreach (var suffix in new[] { $"{separator}ref=cs-trackers", $"{separator}ref=hszn", "" })
            {
                await NavigateFixtureAsync(Page, factory, guide + suffix, "connection-help-landing");
                var reloads = 0;
                await Page.RouteAsync("**/play*", route =>
                {
                    if (!route.Request.IsNavigationRequest) return route.ContinueAsync();
                    reloads++;
                    return route.FulfillAsync(new RouteFulfillOptions { Status = 503 });
                });

                var action = await Page.RunAndWaitForResponseAsync(
                    () => Page.Locator(".join-panel__help a").PressAsync("Enter"), endpoint);
                action.Status.Should().Be(204);
                action.Request.PostDataBuffer.Should().Equal(5);
                await Expect(Page).ToHaveURLAsync(url + "#connection-help");
                reloads.Should().Be(0, "the instructions are already in {0}", guide + suffix);
                await Expect(Page.Locator("#connection-help")).ToBeFocusedAsync();
                await Expect(Page.Locator("[data-console-help] p").First).ToBeInViewportAsync();

                await Page.GoBackAsync();
                await Expect(Page).ToHaveURLAsync(url + suffix);
                await Page.GoForwardAsync();
                await Expect(Page).ToHaveURLAsync(url + "#connection-help");
                await Page.Locator("[data-console-help] a").ClickAsync();
                await Expect(Page.Locator("#console")).ToBeFocusedAsync();
                await Expect(Page.Locator(".join-panel__command")).ToHaveTextAsync("connect play.example.test:27015");
                await Expect(Page.Locator("[data-share-url]")).ToHaveAttributeAsync("href", guide);
                await Page.Locator(".join-panel__help a").ClickAsync();
                await Expect(Page.Locator("#connection-help")).ToBeFocusedAsync();
                reloads.Should().Be(0);
                await Page.UnrouteAsync("**/play*");
                openings++;
                PublicPlayMeasurementCapture.Read(factory.Services)["help_open"].Should().Be(openings);
            }
        }
    }

    [BrowserFact]
    public async Task Tagged_connection_help_retains_native_navigation_without_scripts_or_history_updates()
    {
        await using var factory = PlayActionSite(enabled: false);
        factory.StartServer();
        foreach (var scripts in new[] { false, true })
        {
            await using var context = await Browser.NewContextAsync(new BrowserNewContextOptions { JavaScriptEnabled = scripts });
            var page = await context.NewPageAsync();
            await NavigateFixtureAsync(page, factory, "/play?lang=en&ref=hszn", "connection-help-fallback");
            if (scripts)
                await page.EvaluateAsync("() => { history.pushState = () => { throw new DOMException('Denied', 'SecurityError'); }; }");

            await page.Locator(".join-panel__help a").ClickAsync();
            await Expect(page).ToHaveURLAsync(new Uri(factory.ClientOptions.BaseAddress, "/play?lang=en#connection-help").AbsoluteUri);
            await Expect(page.Locator("#connection-help")).ToBeFocusedAsync();
            await page.Locator("[data-console-help] a").ClickAsync();
            await Expect(page.Locator("#console")).ToBeFocusedAsync();
        }
    }

    [BrowserFact]
    public async Task Connection_help_keyboard_links_survive_missing_data_and_disabled_scripts()
    {
        foreach (var missing in new[] { false, true })
        {
            await using var factory = new BrowserTokenBoundaryWebApplicationFactory(
                serverJoinFailureStatus: missing ? HttpStatusCode.ServiceUnavailable : null);
            factory.StartServer();
            foreach (var scripts in new[] { true, false })
            {
                var viewport = new ViewportSize { Width = 320, Height = 900 };
                await using var context = await Browser.NewContextAsync(new BrowserNewContextOptions { JavaScriptEnabled = scripts, ViewportSize = viewport });
                var page = await context.NewPageAsync();
                foreach (var language in new[] { "ru", "en" })
                {
                    var path = string.Equals(language, "en", StringComparison.Ordinal) ? "/play?lang=en" : "/play";
                    var url = new Uri(factory.ClientOptions.BaseAddress, path).AbsoluteUri;
                    await NavigateFixtureAsync(page, factory, path, "connection-help");
                    await page.Locator(".join-panel__help a").FocusAsync();
                    await page.Keyboard.PressAsync("Enter");
                    await Expect(page).ToHaveURLAsync(url + "#connection-help");
                    await Expect(page.Locator("#connection-help")).ToBeFocusedAsync();
                    var details = page.Locator("details.connection-help");
                    await Expect(details).ToHaveAttributeAsync("open", "");
                    await Expect(details.Locator("[data-console-help]")).ToHaveCountAsync(1);
                    await page.Keyboard.PressAsync("Tab");
                    var target = missing ? "#check-connection" : "#console";
                    await Expect(details.Locator($"a[href$='{target}']")).ToBeFocusedAsync();
                    await page.Keyboard.PressAsync("Enter");
                    await Expect(page).ToHaveURLAsync(url + target);
                    await Expect(page.Locator(target)).ToBeFocusedAsync();
                    await page.EvaluateAsync("document.documentElement.style.fontSize = '200%'");
                    (await page.EvaluateAsync<bool>("document.documentElement.scrollWidth > document.documentElement.clientWidth")).Should().BeFalse();
                    if (string.Equals(language, "en", StringComparison.Ordinal))
                        (await page.Locator("#connection-help").InnerTextAsync()).Should().NotMatchRegex("[А-Яа-я]");
                    if (missing)
                    {
                        await Expect(page.Locator(".join-panel__command")).ToHaveCountAsync(0);
                        await Expect(details.Locator("[data-console-help]")).ToBeHiddenAsync();
                    }
                    else if (scripts)
                    {
                        await page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error('fixture-denied'); }; }");
                        await page.Locator(".join-panel__copy").FocusAsync();
                        await page.Keyboard.PressAsync("Enter");
                        await Expect(page.Locator("#play-copy-status")).ToContainTextAsync(string.Equals(language, "en", StringComparison.Ordinal) ? "manually" : "вручную");
                        (await page.Locator(".join-panel__command").InnerTextAsync()).Should().Be("connect play.example.test:27015");
                    }
                    await details.Locator("a[href$='#check-connection']").FocusAsync();
                    await page.Keyboard.PressAsync("Enter");
                    await Expect(page.Locator("#check-connection")).ToBeFocusedAsync();
                    await page.Keyboard.PressAsync("Enter");
                    if (scripts)
                    {
                        await Expect(page.Locator("[data-refresh-announcement]")).Not.ToBeEmptyAsync();
                    }
                    else
                    {
                        await Expect(page).ToHaveURLAsync(url);
                        await details.Locator("summary").PressAsync("Enter");
                    }

                    await Expect(details).ToHaveAttributeAsync("open", "");
                    await page.Locator(".play-intro__link").FocusAsync();
                    await page.Keyboard.PressAsync("Enter");
                    await Expect(page).ToHaveURLAsync(url + "#first-steps");
                    await Expect(page.Locator("#first-steps")).ToBeFocusedAsync();
                    AssertTokenFree(await page.ContentAsync());
                    if (!scripts || missing || Environment.GetEnvironmentVariable(ScreenshotDirectoryVariable) is not { Length: > 0 } directory)
                        continue;

                    Directory.CreateDirectory(directory);
                    var screenshotPath = Path.Combine(directory, $"connection-help-{language}.png");
                    await page.ScreenshotAsync(new PageScreenshotOptions { Path = screenshotPath, FullPage = true });
                }
            }
        }
    }
}
