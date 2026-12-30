using System.Collections.Concurrent;
using System.Globalization;
using System.Net;
using System.Net.Http.Json;
using AwesomeAssertions;
using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.Web.Hosting;
using GoldSrcOps.Web.Services;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PublicDashboardIntegrationTests
{
    [Theory]
    [InlineData("/?lang=en", PublicStatusClient.Last24HoursWindow, 24, 23, "Hourly intervals")]
    [InlineData("/?range=7d&lang=en", PublicStatusClient.Last7DaysWindow, 28, 27, "6-hour intervals")]
    public async Task Public_dashboard_renders_sanitized_A2s_history_for_the_selected_window(
        string requestPath,
        string expectedWindow,
        int expectedBuckets,
        int expectedObservedBuckets,
        string expectedBucketLabel)
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();

        using var response = await client.GetAsync(requestPath);
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        factory.Handler.LastHistoryWindow.Should().Be(expectedWindow);
        body.Should().Contain("Availability history");
        body.Should().Contain("99.5%");
        body.Should().Contain(string.Create(CultureInfo.InvariantCulture, $"{expectedObservedBuckets} of {expectedBuckets} intervals"));
        body.Should().Contain(expectedBucketLabel);
        body.Should().Contain("A2S queries").And.Contain("doesn't measure website or API uptime");
        body.Should().Contain("GoldSrcOps Public Classic");
        body.Should().Contain("connect play.example.test:27015");
        body.Should().Contain("steam://connect/play.example.test:27015");
        body.Should().NotContain(PublicDashboardWebApplicationFactory.PrivateDataSentinel);
        (body.Split("history-bar history-bar--").Length - 1)
            .Should().Be(expectedBuckets);
    }

    [Fact]
    public async Task Public_dashboard_defaults_an_untrusted_range_to_the_bounded_24_hour_window()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();

        using var response = await client.GetAsync("/?lang=en&range=https%3A%2F%2Fprivate.example%2Fsecret");
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        factory.Handler.LastHistoryWindow.Should().Be(PublicStatusClient.Last24HoursWindow);
        body.Should().Contain("Hourly intervals");
        body.Should().NotContain("private.example");
    }

    [Fact]
    public async Task Public_dashboard_keeps_history_visible_when_current_status_is_unavailable()
    {
        await using var factory = new PublicDashboardWebApplicationFactory(statusUnavailable: true);
        using var client = factory.CreateClient();

        using var response = await client.GetAsync("/?lang=en");
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        body.Should().Contain("Couldn't load the server overview");
        body.Should().Contain("Availability history");
        body.Should().Contain("99.5%");
    }

    [Fact]
    public async Task Public_dashboard_omits_the_join_section_when_no_server_is_advertised()
    {
        await using var factory = new PublicDashboardWebApplicationFactory(serverJoinUnavailable: true);
        using var client = factory.CreateClient();

        using var response = await client.GetAsync("/?lang=en");
        var body = WebUtility.HtmlDecode(await response.Content.ReadAsStringAsync());

        response.StatusCode.Should().Be(HttpStatusCode.OK);
        body.Should().NotContain("GoldSrcOps Public Classic");
        body.Should().NotContain("data-copy-connect");
        body.Should().Contain("Availability history");
    }
}

internal sealed class PublicDashboardWebApplicationFactory : WebApplicationFactory<Program>
{
    public const string PrivateDataSentinel = "private-server-data-must-not-render";

    private readonly bool statusUnavailable;
    private readonly PublicStatusResponse? status;
    private readonly bool serverJoinUnavailable;
    private readonly PublicServerJoinResponse? serverJoinResponse;
    private readonly HttpStatusCode? serverJoinFailureStatus;
    private readonly bool searchEnabled;
    public PlayerSearchFixtureHandler SearchHandler { get; } = new();
    private readonly PublicLeaderboardResponse? leaderboard;
    private readonly HttpStatusCode? leaderboardFailure;

    public PublicDashboardWebApplicationFactory(
        bool statusUnavailable = false,
        bool serverJoinUnavailable = false,
        PublicServerJoinResponse? serverJoinResponse = null,
        HttpStatusCode? serverJoinFailureStatus = null,
        PublicLeaderboardResponse? leaderboard = null,
        HttpStatusCode? leaderboardFailure = null,
        PublicStatusResponse? status = null,
        bool searchEnabled = false)
    {
        this.searchEnabled = searchEnabled;
        this.statusUnavailable = statusUnavailable;
        this.status = status;
        this.serverJoinUnavailable = serverJoinUnavailable;
        this.serverJoinResponse = serverJoinResponse;
        this.serverJoinFailureStatus = serverJoinFailureStatus;
        this.leaderboard = leaderboard;
        this.leaderboardFailure = leaderboardFailure;
    }

    public FixturePublicStatusHandler Handler { get; private set; } = null!;

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Development");
        builder.ConfigureAppConfiguration((_, configuration) =>
        {
            configuration.AddInMemoryCollection(
                new Dictionary<string, string?>(StringComparer.Ordinal)
                {
                    ["GoldSrcOpsApi:BaseUrl"] = "https://api.example.test/",
                    ["Authentication:Enabled"] = "false",
                    ["PublicPlayerSearch:Enabled"] = searchEnabled.ToString()
                });
        });
        builder.ConfigureServices(services =>
        {
            Handler = new FixturePublicStatusHandler(
                statusUnavailable, serverJoinUnavailable, serverJoinResponse, serverJoinFailureStatus, leaderboard, leaderboardFailure, status);
            var httpClient = new HttpClient(Handler)
            {
                BaseAddress = new Uri("https://api.example.test/")
            };
            services.RemoveAll<PublicPlayerSearchOptions>();
            services.AddSingleton(new PublicPlayerSearchOptions(searchEnabled));
            services.RemoveAll<PublicPlayerSearchClient>();
            services.AddSingleton(provider => new PublicPlayerSearchClient(new HttpClient(SearchHandler)
            {
                BaseAddress = new Uri("https://api.example.test/")
            }, provider.GetRequiredService<PublicApiMetrics>()));
            services.RemoveAll<PublicStatusClient>();
            services.AddSingleton(provider => new PublicStatusClient(httpClient, provider.GetRequiredService<PublicApiMetrics>()));
        });
    }

    internal sealed class FixturePublicStatusHandler(
        bool statusUnavailable,
        bool serverJoinUnavailable = false,
        PublicServerJoinResponse? serverJoinResponse = null,
        HttpStatusCode? serverJoinFailureStatus = null,
        PublicLeaderboardResponse? leaderboard = null,
        HttpStatusCode? leaderboardFailure = null,
        PublicStatusResponse? status = null) : HttpMessageHandler
    {
        public ConcurrentQueue<string> RequestedPaths { get; } = new();

        public string? LastHistoryWindow { get; private set; }

        protected override Task<HttpResponseMessage> SendAsync(
            HttpRequestMessage request,
            CancellationToken cancellationToken)
        {
            var requestUri = request.RequestUri;
            RequestedPaths.Enqueue(requestUri?.AbsolutePath ?? string.Empty);
            if (string.Equals(requestUri?.AbsolutePath, "/api/public/leaderboard", StringComparison.Ordinal))
            {
                return Task.FromResult(leaderboardFailure is { } failure
                    ? new HttpResponseMessage(failure)
                    : JsonResponse(leaderboard ?? new PublicLeaderboardResponse("fresh", DateTimeOffset.UtcNow,
                        [new(1, "Игрок <script>alert(1)</script>", 4, 500, 20), new(2, "Другой игрок", 1, 25, 9)])));
            }

            if (string.Equals(
                requestUri?.AbsolutePath,
                "/api/public/status",
                StringComparison.Ordinal))
            {
                return Task.FromResult(statusUnavailable
                    ? new HttpResponseMessage(HttpStatusCode.ServiceUnavailable)
                    : JsonResponse(status ?? new PublicStatusResponse(
                        "operational",
                        MonitoredServers: 1,
                        OnlineServers: 1,
                        ServersRequiringAttention: 0,
                        OpenIncidents: 0,
                        LastObservedAtUtc: DateTimeOffset.UtcNow)));
            }

            if (requestUri is not null && string.Equals(
                requestUri.AbsolutePath,
                "/api/public/a2s-history",
                StringComparison.Ordinal))
            {
                LastHistoryWindow = GetQueryValue(requestUri.Query, "window");
                return Task.FromResult(JsonResponse(CreateHistory(LastHistoryWindow)));
            }

            if (string.Equals(
                requestUri?.AbsolutePath,
                "/api/public/server",
                StringComparison.Ordinal))
            {
                if (serverJoinFailureStatus is { } failureStatus)
                {
                    return Task.FromResult(new HttpResponseMessage(failureStatus)
                    {
                        Content = new StringContent(PrivateDataSentinel)
                    });
                }

                return Task.FromResult(serverJoinUnavailable
                    ? new HttpResponseMessage(HttpStatusCode.NotFound)
                    : JsonResponse(serverJoinResponse ?? new PublicServerJoinResponse(
                        "GoldSrcOps Public Classic",
                        "play.example.test",
                        27015,
                        "online",
                        "de_dust2",
                        4,
                        20,
                        DateTimeOffset.UtcNow)));
            }

            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.NotFound));
        }

        private static HttpResponseMessage JsonResponse<T>(T value) => new(HttpStatusCode.OK)
        {
            Content = JsonContent.Create(value)
        };

        private static PublicA2sHistoryResponse CreateHistory(string? window)
        {
            var isSevenDays = string.Equals(
                window,
                PublicStatusClient.Last7DaysWindow,
                StringComparison.Ordinal);
            var bucketMinutes = isSevenDays ? 360 : 60;
            var totalBuckets = isSevenDays ? 28 : 24;
            var toUtc = new DateTimeOffset(2026, 9, 7, 12, 0, 0, TimeSpan.Zero);
            var fromUtc = toUtc.AddMinutes(-bucketMinutes * totalBuckets);
            var buckets = Enumerable.Range(0, totalBuckets)
                .Select(index => index == 0
                    ? new PublicA2sBucketResponse(
                        fromUtc,
                        "unknown",
                        ObservedReachabilityPercent: null)
                    : new PublicA2sBucketResponse(
                        fromUtc.AddMinutes(bucketMinutes * index),
                        index == totalBuckets - 1 ? "degraded" : "operational",
                        index == totalBuckets - 1 ? 88m : 100m))
                .ToArray();

            return new PublicA2sHistoryResponse(
                window ?? PublicStatusClient.Last24HoursWindow,
                fromUtc,
                toUtc,
                bucketMinutes,
                ObservedBuckets: totalBuckets - 1,
                totalBuckets,
                ObservedReachabilityPercent: 99.5m,
                buckets);
        }

        private static string? GetQueryValue(string query, string key)
        {
            foreach (var item in query.TrimStart('?').Split('&', StringSplitOptions.RemoveEmptyEntries))
            {
                var parts = item.Split('=', count: 2);
                if (parts.Length == 2 && string.Equals(parts[0], key, StringComparison.Ordinal))
                {
                    return Uri.UnescapeDataString(parts[1]);
                }
            }

            return null;
        }
    }
}
