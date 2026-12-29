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

        var message = await NavigationFailureAsync(NavigateFixtureAsync(Page, factory,
            $"/play?detail={privateMarker}", "negative-navigation-control"));
        message.Should().Contain("negative-navigation-control")
            .And.Contain("http=503")
            .And.Contain("viewport=390x844")
            .And.Contain("route=expected")
            .And.Contain("fixture=unmarked")
            .And.Contain("marker=unknown")
            .And.Contain("entered=0; marked=0; lastStatus=none")
            .And.NotContain(privateMarker)
            .And.NotContain(fixture.Authority);
    }

    [BrowserFact]
    public async Task Rejected_sign_in_reports_that_the_fixture_handled_the_request()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(rejectSignIn: true);
        factory.StartServer();
        var fixture = factory.ClientOptions.BaseAddress;

        var message = await NavigationFailureAsync(SignInToFixtureAsync(Page, factory));
        message.Should().Contain("operator-sign-in")
            .And.Contain("http=400")
            .And.Contain("fixture=sign-in")
            .And.Contain("marker=known")
            .And.Contain("route=different")
            .And.Contain("path=False")
            .And.Contain("entered=1; marked=1; lastStatus=400")
            .And.Contain("redirected=False")
            .And.NotContain(fixture.Authority);
    }

    [BrowserFact]
    public async Task Fixture_navigation_distinguishes_an_intercepted_response_from_a_lost_marker()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory(rejectSignIn: true);
        factory.StartServer();
        const string privateMarker = "synthetic-only-body";
        var interceptions = 0;
        // Keep one registration active while the same page navigates three times.
        await using var handler = await Page.RouteAsync("**" + BrowserTokenBoundaryWebApplicationFactory.SignInPath, async route =>
        {
            var call = Interlocked.Increment(ref interceptions);
            var status = call == 2 ? (await route.FetchAsync().ConfigureAwait(false)).Status : 400;
            await route.FulfillAsync(new RouteFulfillOptions { Status = status, ContentType = "text/plain", Body = privateMarker })
                .ConfigureAwait(false);
        });

        for (var attempt = 1; attempt <= 3; attempt++)
        {
            var message = await NavigationFailureAsync(SignInToFixtureAsync(Page, factory));
            Volatile.Read(ref interceptions).Should().Be(attempt);
            message.Should().Contain("http=400")
                .And.Contain("fixture=unmarked; marker=missing")
                .And.Contain("loopback=True; scheme=True; host=True; port=True; path=False")
                .And.Contain(attempt == 2 ? "entered=1; marked=1; lastStatus=400" : "entered=0; marked=0; lastStatus=none")
                .And.NotContain(privateMarker)
                .And.NotContain(BrowserTokenBoundaryWebApplicationFactory.SignInPath)
                .And.NotContain(factory.ClientOptions.BaseAddress.Authority);
        }
    }

    [BrowserFact]
    public async Task Fixture_navigation_reports_an_aborted_request_without_copying_the_exception_message()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        await Page.RouteAsync("**/play?detail=*", route => route.AbortAsync());
        var message = await NavigationFailureAsync(NavigateFixtureAsync(Page, factory, "/play?detail=private-test-value", "aborted"));
        message.Should().Contain("http=none")
            .And.Contain("route=none")
            .And.Contain("marker=none")
            .And.Contain("entered=0; marked=0; lastStatus=none")
            .And.Contain("error=PlaywrightException")
            .And.NotContain("private-test-value")
            .And.NotContain(factory.ClientOptions.BaseAddress.Authority);
    }

    [BrowserFact]
    public async Task Fixture_navigation_rejects_a_successful_redirect_to_the_same_path_on_another_fixture()
    {
        await using var factory = new BrowserTokenBoundaryWebApplicationFactory();
        await using var other = new BrowserTokenBoundaryWebApplicationFactory();
        factory.StartServer();
        other.StartServer();
        factory.ClientOptions.BaseAddress.IsLoopback.Should().BeTrue();
        other.ClientOptions.BaseAddress.IsLoopback.Should().BeTrue();
        other.ClientOptions.BaseAddress.Port.Should().NotBe(factory.ClientOptions.BaseAddress.Port);
        var target = new Uri(other.ClientOptions.BaseAddress, "/play?detail=private-redirect-value");
        var headers = new Dictionary<string, string>(StringComparer.Ordinal) { ["Location"] = target.AbsoluteUri };
        await Page.RouteAsync("**/redirect-control", route => route.FulfillAsync(
            new RouteFulfillOptions { Status = 302, Headers = headers }));

        var message = await NavigationFailureAsync(NavigateFixtureAsync(Page, factory, "/redirect-control", "port-control", finalPath: "/play"));
        message.Should().Contain("http=200")
            .And.Contain("route=different; redirected=True; fixture=pipeline; marker=known")
            .And.Contain("loopback=True; scheme=True; host=True; port=False; path=True")
            .And.Contain("entered=0; marked=0; lastStatus=none")
            .And.NotContain("private-redirect-value")
            .And.NotContain(target.Authority)
            .And.NotContain(factory.ClientOptions.BaseAddress.Authority);
    }

    private static async Task<string> NavigationFailureAsync(Task<IResponse> navigation)
    {
        Func<Task> observe = () => navigation;
        var failure = await observe.Should().ThrowAsync<InvalidOperationException>().ConfigureAwait(false);
        return failure.Which.Message;
    }

    private static Task<IResponse> SignInToFixtureAsync(IPage page, BrowserTokenBoundaryWebApplicationFactory factory) =>
        NavigateFixtureAsync(page, factory, BrowserTokenBoundaryWebApplicationFactory.SignInPath,
            "operator-sign-in", finalPath: "/operator/servers");

    private static async Task<IResponse> NavigateFixtureAsync(
        IPage page, BrowserTokenBoundaryWebApplicationFactory factory, string path, string stage, string? finalPath = null)
    {
        var fixture = factory.ClientOptions.BaseAddress;
        var requested = new Uri(fixture, path);
        var expected = new Uri(fixture, finalPath ?? path);
        using var probe = new BrowserTokenBoundaryWebApplicationFactory.NavigationProbe(factory, requested, expected);
        IResponse? response;
        try
        {
            response = await page.GotoAsync(requested.AbsoluteUri).ConfigureAwait(false);
        }
        catch (Exception error) when (error is PlaywrightException or TimeoutException)
        {
            throw new InvalidOperationException($"{DescribeFixtureResponse(page, response: null, expected, stage)}; {probe.Describe()}; error={error.GetType().Name}");
        }

        if (response is null || !response.Ok || !IsFixtureResponse(response, expected))
        {
            throw new InvalidOperationException($"{DescribeFixtureResponse(page, response, expected, stage)}; {probe.Describe()}");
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
        var marker = response is null ? "none" : "missing";
        if (response?.Headers.TryGetValue(BrowserTokenBoundaryWebApplicationFactory.FixtureStageHeader, out var value) == true)
        {
            if (value is BrowserTokenBoundaryWebApplicationFactory.SignInStage or BrowserTokenBoundaryWebApplicationFactory.PipelineStage)
            {
                marker = "known";
                fixtureStage = value;
            }
            else
            {
                marker = "unknown";
            }
        }

        var location = DescribeLocation(response?.Url, expected);
        return $"Browser Smoke {stage} - http={status}; viewport={viewport}; route={route}; redirected={redirected}; fixture={fixtureStage}; marker={marker}; {location}";
    }

    private static string DescribeLocation(string? url, Uri expected)
    {
        if (!Uri.TryCreate(url, UriKind.Absolute, out var actual))
        {
            return url is null ? "parsed=none" : "parsed=False";
        }

        var scheme = string.Equals(actual.Scheme, expected.Scheme, StringComparison.OrdinalIgnoreCase);
        var host = string.Equals(actual.Host, expected.Host, StringComparison.OrdinalIgnoreCase);
        var path = string.Equals(actual.AbsolutePath, expected.AbsolutePath, StringComparison.Ordinal);
        return $"parsed=True; loopback={actual.IsLoopback}; scheme={scheme}; host={host}; port={actual.Port == expected.Port}; path={path}";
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
