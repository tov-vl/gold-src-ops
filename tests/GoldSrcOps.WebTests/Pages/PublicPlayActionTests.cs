using System.Net;
using System.Net.Http.Headers;
using AwesomeAssertions;
using GoldSrcOps.WebTests.Services;
using Microsoft.AspNetCore.Mvc.Testing;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PublicPlayActionTests
{
    private const string Path = "/play/action";

    [Fact]
    public async Task Reporting_and_measurements_are_off_by_default()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();
        using var request = ActionRequest();
        using var response = await client.SendAsync(request);
        response.StatusCode.Should().Be(HttpStatusCode.NotFound);
        response.Headers.Contains("Set-Cookie").Should().BeFalse();
        (await response.Content.ReadAsByteArrayAsync()).Should().BeEmpty();
        (await client.GetStringAsync("/play")).Should().NotContain("data-play-actions");
        PublicPlayMeasurementCapture.Read(factory.Services).Should().BeEmpty();
    }

    [Fact]
    public async Task Only_five_fixed_cumulative_totals_are_exported_even_before_the_first_click()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        await using var enabled = EnableReporting(factory);
        using var client = enabled.CreateClient();
        string[] actions = ["guide_click", "steam_click", "command_copy", "invite_copy", "help_open"];
        var expected = actions.ToDictionary(action => action, _ => 0L, StringComparer.Ordinal);
        PublicPlayMeasurementCapture.Read(enabled.Services).Should().BeEquivalentTo(expected);

        byte[] codes = [1, 2, 3, 4, 5, 2];
        foreach (var code in codes)
        {
            using var request = ActionRequest([code]);
            using var response = await client.SendAsync(request);
            response.StatusCode.Should().Be(HttpStatusCode.NoContent);
            response.Headers.CacheControl!.NoStore.Should().BeTrue();
            response.Headers.Contains("Set-Cookie").Should().BeFalse();
            expected[actions[code - 1]]++;
            PublicPlayMeasurementCapture.Read(enabled.Services).Should().BeEquivalentTo(expected);
        }

        factory.Handler.RequestedPaths.Should().BeEmpty();
    }

    [Fact]
    public async Task Invalid_actions_cannot_add_labels_or_record_values()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        await using var enabled = EnableReporting(factory);
        using var client = enabled.CreateClient(new WebApplicationFactoryClientOptions { HandleCookies = false });
        await RejectAsync(client, ActionRequest([]), HttpStatusCode.BadRequest);
        await RejectAsync(client, ActionRequest([1, 2]), HttpStatusCode.BadRequest);
        await RejectAsync(client, ActionRequest([0]), HttpStatusCode.BadRequest);
        await RejectAsync(client, ActionRequest([6]), HttpStatusCode.BadRequest);
        await RejectAsync(client, ActionRequest([255]), HttpStatusCode.BadRequest);
        await RejectAsync(client, ActionRequest(path: Path + "?ref=ignored"), HttpStatusCode.BadRequest);
        await RejectAsync(client, ActionRequest(contentType: "text/plain"), HttpStatusCode.UnsupportedMediaType);
        var encoded = ActionRequest();
        encoded.Content!.Headers.ContentEncoding.Add("gzip");
        await RejectAsync(client, encoded, HttpStatusCode.UnsupportedMediaType);
        await RejectAsync(client, ActionRequest(site: null), HttpStatusCode.Forbidden);
        await RejectAsync(client, ActionRequest(site: "cross-site"), HttpStatusCode.Forbidden);
        await RejectAsync(client, ActionRequest(site: "same-site"), HttpStatusCode.Forbidden);
        foreach (var header in new[] { "Cookie", "Authorization", "Referer" })
        {
            var request = ActionRequest();
            request.Headers.TryAddWithoutValidation(header, "unwanted").Should().BeTrue();
            await RejectAsync(client, request, HttpStatusCode.Forbidden);
        }

        PublicPlayMeasurementCapture.Read(enabled.Services).Should().HaveCount(5).And.OnlyContain(pair => pair.Value == 0);
        factory.Handler.RequestedPaths.Should().BeEmpty();
    }

    [Fact]
    public async Task One_shared_budget_bounds_concurrent_posts_without_throttling_the_guide()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        await using var enabled = EnableReporting(factory);
        using var client = enabled.CreateClient();
        var pending = new Task<HttpStatusCode>[61];
        for (var i = 0; i < pending.Length; i++)
        {
            pending[i] = PostActionAsync(client, (byte)(i % 5 + 1));
        }

        var responses = await Task.WhenAll(pending);
        responses.Count(code => code == HttpStatusCode.NoContent).Should().Be(60);
        responses.Count(code => code == HttpStatusCode.TooManyRequests).Should().Be(1);
        PublicPlayMeasurementCapture.Read(enabled.Services).Values.Sum().Should().Be(60);
        (await client.GetStringAsync("/play")).Should().Contain("data-play-actions");
    }

    private static async Task<HttpStatusCode> PostActionAsync(HttpClient client, byte code)
    {
        using var request = ActionRequest([code]);
        using var response = await client.SendAsync(request).ConfigureAwait(false);
        return response.StatusCode;
    }

    private static async Task RejectAsync(HttpClient client, HttpRequestMessage request, HttpStatusCode status)
    {
        using (request)
        using (var response = await client.SendAsync(request).ConfigureAwait(false))
        {
            response.StatusCode.Should().Be(status);
            response.Headers.Contains("Set-Cookie").Should().BeFalse();
            (await response.Content.ReadAsByteArrayAsync().ConfigureAwait(false)).Should().BeEmpty();
        }
    }

    private static WebApplicationFactory<Program> EnableReporting(PublicDashboardWebApplicationFactory factory) =>
        factory.WithWebHostBuilder(builder => builder.UseSetting("PublicPlayActions:Enabled", "true"));

    private static HttpRequestMessage ActionRequest(byte[]? body = null, string path = Path,
        string contentType = "application/octet-stream", string? site = "same-origin")
    {
        var request = new HttpRequestMessage(HttpMethod.Post, path) { Content = new ByteArrayContent(body ?? [1]) };
        request.Content.Headers.ContentType = new MediaTypeHeaderValue(contentType);
        if (site is not null)
        {
            request.Headers.Add("Sec-Fetch-Site", site);
        }

        return request;
    }
}
