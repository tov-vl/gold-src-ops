using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Public_status_language_range_and_navigation_work_on_mobile_and_without_javascript()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        foreach (var javascript in new[] { true, false })
        {
            await using var context = await Browser.NewContextAsync(new BrowserNewContextOptions { JavaScriptEnabled = javascript });
            var page = await context.NewPageAsync();
            foreach (var width in new[] { 1440, 390, 320 })
            {
                await page.SetViewportSizeAsync(width, 900);
                await page.GotoAsync(new Uri(factory.ClientOptions.BaseAddress, "/?range=7d").AbsoluteUri);
                await Expect(page.Locator(".site-shell")).ToHaveAttributeAsync("lang", "ru");
                await Expect(page).ToHaveTitleAsync("Сервер CS 1.6 GoldSrcOps - онлайн, карта и быстрый респавн");
                await page.Locator(".public-language a[lang='en']").ClickAsync();
                await Expect(page).ToHaveURLAsync(new Uri(factory.ClientOptions.BaseAddress, "/?range=7d&lang=en").AbsoluteUri);
                await Expect(page.Locator(".range-switch a[aria-current='page']")).ToHaveTextAsync("7 days");
                await Expect(page.Locator(".primary-nav a").First).ToHaveAttributeAsync("aria-current", "page");
                await Expect(page.Locator(".site-shell")).ToHaveAttributeAsync("lang", "en");
                (await page.Locator(".site-shell").InnerTextAsync()).Should().NotMatchRegex("[А-Яа-я]");
                (await page.Locator(".history-bar").First.GetAttributeAsync("aria-label")).Should().StartWith("From ").And.Contain("UTC");
                if (javascript)
                {
                    await page.Locator(".console-details summary").ClickAsync();
                    await page.EvaluateAsync("() => { navigator.clipboard.writeText = async value => { window.__copiedCommand = value; }; }");
                    await page.Locator(".public-server__copy").ClickAsync();
                    await Expect(page.Locator("#public-server-copy-status")).ToHaveTextAsync("Command copied.");
                    (await page.EvaluateAsync<string>("window.__copiedCommand")).Should().Be("connect play.example.test:27015");
                    await page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => { throw new Error('denied'); }; }");
                    await page.Locator(".public-server__copy").ClickAsync();
                    await Expect(page.Locator("#public-server-copy-status")).ToHaveTextAsync("Select the entire command and copy it manually.");
                }
                await AssertStatusFitsAsync(page);
                await page.Locator(".range-switch a").First.ClickAsync();
                await Expect(page).ToHaveURLAsync(new Uri(factory.ClientOptions.BaseAddress, "/?lang=en#history").AbsoluteUri);
                await Expect(page.Locator("[data-status-refresh]")).ToHaveAttributeAsync("href", "/?lang=en");
                await page.Locator(".public-language a[lang='ru']").ClickAsync();
                await Expect(page).ToHaveURLAsync(factory.ClientOptions.BaseAddress.AbsoluteUri);
                await Expect(page.Locator("[data-status-refresh]")).ToHaveAttributeAsync("href", "/");
                await Expect(page.Locator(".range-switch a[aria-current='page']")).ToHaveTextAsync("24 часа");
                await Expect(page.Locator(".history-axis time").First).ToContainTextAsync("UTC");
                if (javascript)
                {
                    await page.Locator(".console-details summary").ClickAsync();
                    await page.EvaluateAsync("() => { navigator.clipboard.writeText = async () => {}; }");
                    await page.Locator(".public-server__copy").ClickAsync();
                    await Expect(page.Locator("#public-server-copy-status")).ToHaveTextAsync("Команда скопирована.");
                }
                await AssertStatusFitsAsync(page);
                foreach (var language in new[] { "en", "ru" })
                {
                    await page.Locator($".public-language a[lang='{language}']").ClickAsync();
                    var suffix = string.Equals(language, "en", StringComparison.Ordinal) ? "?lang=en" : string.Empty;
                    await page.Locator($".public-server__connect a[href='/play{suffix}']").ClickAsync();
                    await page.Locator(".play-intro__link").ClickAsync();
                    await Expect(page).ToHaveURLAsync(new Uri(factory.ClientOptions.BaseAddress, "/play" + suffix + "#first-steps").AbsoluteUri);
                    await page.Locator($".primary-nav a[href='/leaderboard{suffix}']").ClickAsync();
                    await page.Locator(".brand").ClickAsync();
                    await Expect(page.Locator(".status-page")).ToHaveAttributeAsync("lang", language);
                }
                (await context.CookiesAsync()).Should().BeEmpty();
            }
        }
    }

    private static async Task AssertStatusFitsAsync(IPage page)
    {
        await page.WaitForLoadStateAsync(LoadState.Load).ConfigureAwait(false);
        var titleFits = await page.Locator(".intro h1").EvaluateAsync<bool>("e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().right <= document.documentElement.clientWidth; }").ConfigureAwait(false);
        titleFits.Should().BeTrue("the title text must fit even when the system font is wider");
        var overflow = await page.EvaluateAsync<string[]>("Array.from(document.querySelectorAll('body *')).filter(e => e.getBoundingClientRect().right > document.documentElement.clientWidth + 0.5).map(e => e.tagName + '.' + e.className + ': ' + e.getBoundingClientRect().width)").ConfigureAwait(false);
        (await page.EvaluateAsync<bool>("document.documentElement.scrollWidth > document.documentElement.clientWidth").ConfigureAwait(false))
            .Should().BeFalse("page {0} must fit width {1}; overflowing elements: {2}", page.Url, page.ViewportSize?.Width, string.Join(", ", overflow));
    }
}
