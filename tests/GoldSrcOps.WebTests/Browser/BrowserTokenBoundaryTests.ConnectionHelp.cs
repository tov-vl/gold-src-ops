using System.Net;
using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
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
                    if (scripts && !missing && Environment.GetEnvironmentVariable(ScreenshotDirectoryVariable) is { Length: > 0 } directory)
                    {
                        Directory.CreateDirectory(directory);
                        await page.ScreenshotAsync(new() { Path = Path.Combine(directory, $"connection-help-{language}.png"), FullPage = true });
                    }
                }
            }
        }
    }
}
