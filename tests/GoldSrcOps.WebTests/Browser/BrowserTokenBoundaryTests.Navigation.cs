using System.Globalization;
using AwesomeAssertions;
using Microsoft.Playwright;

namespace GoldSrcOps.WebTests.Browser;

public sealed partial class BrowserTokenBoundaryTests
{
    [BrowserFact]
    public async Task Browser_navigation_failure_reports_status_and_viewport_without_page_content()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        var fixture = factory.ClientOptions.BaseAddress;
        const string privateMarker = "synthetic-private-marker";
        await Page.SetViewportSizeAsync(390, 844);
        var headers = new Dictionary<string, string>(StringComparer.Ordinal)
        { [BrowserTokenBoundaryWebApplicationFactory.FixtureStageHeader] = privateMarker };
        await Page.RouteAsync("**/play?detail=*", route => route.FulfillAsync(
            new RouteFulfillOptions { Status = 503, ContentType = "text/plain", Body = privateMarker, Headers = headers }));

        var navigate = () => NavigateFixtureAsync(Page, fixture,
            $"/play?detail={privateMarker}", "negative-navigation-control");

        var failure = await navigate.Should().ThrowAsync<InvalidOperationException>();
        failure.Which.Message.Should().Contain("negative-navigation-control")
            .And.Contain("http=503")
            .And.Contain("viewport=390x844")
            .And.Contain("route=expected")
            .And.Contain("fixture=unmarked")
            .And.NotContain(privateMarker)
            .And.NotContain(fixture.Authority);
    }

    [BrowserFact]
    public async Task Rejected_sign_in_reports_that_the_fixture_handled_the_request()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(rejectSignIn: true);
        factory.StartServer();
        var fixture = factory.ClientOptions.BaseAddress;

        var signIn = () => SignInToFixtureAsync(Page, fixture);

        var failure = await signIn.Should().ThrowAsync<InvalidOperationException>();
        failure.Which.Message.Should().Contain("operator-sign-in")
            .And.Contain("http=400")
            .And.Contain("fixture=sign-in")
            .And.Contain("redirected=False")
            .And.NotContain(fixture.Authority);
    }

    private static Task<IResponse> SignInToFixtureAsync(IPage page, Uri fixture) =>
        NavigateFixtureAsync(page, fixture, BrowserTokenBoundaryWebApplicationFactory.SignInPath,
            "operator-sign-in", finalPath: "/operator/servers");

    private static async Task<IResponse> NavigateFixtureAsync(
        IPage page, Uri fixture, string path, string stage, string? finalPath = null)
    {
        var requested = new Uri(fixture, path);
        var expected = new Uri(fixture, finalPath ?? path);
        IResponse? response;
        try
        {
            response = await page.GotoAsync(requested.AbsoluteUri).ConfigureAwait(false);
        }
        catch (Exception error) when (error is PlaywrightException or TimeoutException)
        {
            throw new InvalidOperationException($"{DescribeFixtureResponse(page, response: null, expected, stage)}; error={error.GetType().Name}");
        }

        if (response is null || !response.Ok || !IsFixtureResponse(response, expected))
        {
            throw new InvalidOperationException(DescribeFixtureResponse(page, response, expected, stage));
        }

        return response;
    }

    private static bool IsFixtureResponse(IResponse response, Uri expected) =>
        Uri.TryCreate(response.Url, UriKind.Absolute, out var actual)
        && actual.IsLoopback
        && actual.GetLeftPart(UriPartial.Authority).Equals(expected.GetLeftPart(UriPartial.Authority), StringComparison.OrdinalIgnoreCase)
        && actual.AbsolutePath.Equals(expected.AbsolutePath, StringComparison.Ordinal);

    private static string DescribeFixtureResponse(IPage page, IResponse? response, Uri expected, string stage)
    {
        var viewport = page.ViewportSize is { } size
            ? string.Create(CultureInfo.InvariantCulture, $"{size.Width}x{size.Height}")
            : "unavailable";
        var status = response?.Status.ToString(CultureInfo.InvariantCulture) ?? "none";
        var route = response is null ? "none" : IsFixtureResponse(response, expected) ? "expected" : "different";
        var redirected = response?.Request.RedirectedFrom is not null;
        var fixtureStage = response is null ? "none" : "unmarked";
        if (response?.Headers.TryGetValue(BrowserTokenBoundaryWebApplicationFactory.FixtureStageHeader, out var value) == true
            && value is BrowserTokenBoundaryWebApplicationFactory.SignInStage or BrowserTokenBoundaryWebApplicationFactory.PipelineStage)
        {
            fixtureStage = value;
        }

        return $"Browser Smoke {stage} - http={status}; viewport={viewport}; route={route}; redirected={redirected}; fixture={fixtureStage}";
    }

    private static async Task AssertSettledLayoutFitsViewportAsync(IPage page)
    {
        await page.WaitForLoadStateAsync(LoadState.Load).ConfigureAwait(false);
        var widths = await page.EvaluateAsync<int[]>("""
            async () => {
                await document.fonts.ready;
                await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                const root = document.documentElement;
                return [root.scrollWidth, root.clientWidth];
            }
            """).ConfigureAwait(false);
        widths[0].Should().BeLessThanOrEqualTo(widths[1], "the document must fit after styles and fonts have loaded");
    }
}
