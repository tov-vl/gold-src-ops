using System.Net;
using System.Net.Http.Json;
using GoldSrcOps.Contracts.Servers;
using GoldSrcOps.Web.Security;
using GoldSrcOps.Web.Services;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.DependencyInjection;

namespace GoldSrcOps.WebTests.Pages;

public sealed class NextGameManagementTests
{
    private static readonly Guid Server = ReaderWebApplicationFactory.ServerId;
    private static readonly DateTimeOffset Start = new(2027, 1, 7, 16, 0, 0, TimeSpan.Zero);
    private static readonly string Path = $"/operator/servers/{Server:D}/next-game";
    private const string Antiforgery = "__RequestVerificationToken";

    [Fact]
    public async Task Reader_can_view_but_cannot_prepare_or_send_changes()
    {
        using var api = new ScheduleHandler();
        await using var reader = new ReaderWebApplicationFactory();
        using var client = CreateClient(reader, api);
        using var response = await client.GetAsync(Path);
        Assert.True(response.Headers.CacheControl?.NoStore);
        var html = await response.Content.ReadAsStringAsync();
        Assert.Contains("Only an operator", html, StringComparison.Ordinal);
        Assert.DoesNotContain("/review", html, StringComparison.Ordinal);
        Assert.DoesNotContain("ConfirmationToken", html, StringComparison.Ordinal);
        foreach (var action in new[] { "/review", "/apply" })
        {
            using var forbidden = await client.PostAsync(Path + action, content: null);
            Assert.Equal(HttpStatusCode.Redirect, forbidden.StatusCode);
            Assert.Equal(new Uri("/auth/forbidden", UriKind.Relative), forbidden.Headers.Location);
        }

        Assert.Empty(api.Writes);
    }

    [Fact]
    public async Task Publish_and_cancel_require_preview_and_a_single_confirmed_post_each()
    {
        using var api = new ScheduleHandler();
        await using var factory = new ReaderWebApplicationFactory(WebSecurity.OperatorRole);
        using var client = CreateClient(factory, api);
        Assert.Contains(Path, await client.GetStringAsync(Path.Replace("/next-game", "/settings", StringComparison.Ordinal)), StringComparison.Ordinal);
        var preview = await ReviewAsync(client);
        Assert.Empty(api.Writes);
        Assert.Contains("19:00 - 19:30 MSK", preview, StringComparison.Ordinal);
        Assert.Contains("16:00 - 16:30 UTC", preview, StringComparison.Ordinal);
        Assert.Contains("Ближайшая игра", preview, StringComparison.Ordinal);
        Assert.Contains("Next game", preview, StringComparison.Ordinal);

        var fields = Confirmation(preview);
        using var missing = await PostAsync(client, "/apply", new Dictionary<string, string>(fields, StringComparer.Ordinal) { ["Confirmed"] = "false" });
        using var csrf = await PostAsync(client, "/apply", new Dictionary<string, string>(fields, StringComparer.Ordinal) { [Antiforgery] = "invalid" });
        using var tampered = await PostAsync(client, "/apply", new Dictionary<string, string>(fields, StringComparer.Ordinal) { ["Time"] = "20:00" });
        Assert.Equal(HttpStatusCode.BadRequest, missing.StatusCode);
        Assert.Equal(HttpStatusCode.BadRequest, csrf.StatusCode);
        Assert.Equal(HttpStatusCode.BadRequest, tampered.StatusCode);
        Assert.Empty(api.Writes);

        using var publish = await PostAsync(client, "/apply", fields);
        Assert.Contains("Saved announcement verified", await FollowAsync(client, publish), StringComparison.Ordinal);
        using var replay = await PostAsync(client, "/apply", fields);
        Assert.Contains("already used", await FollowAsync(client, replay), StringComparison.Ordinal);
        var command = Assert.Single(api.Writes);
        Assert.Equal(new NextGameRequest("publish", 0, command.ChangeId, "2027-01-07T16:00:00Z", Confirmed: true), command);
        Assert.NotEqual(Guid.Empty, command.ChangeId);

        var cancel = await ReviewAsync(client, cancel: true);
        Assert.Contains("After cancellation", cancel, StringComparison.Ordinal);
        Assert.Single(api.Writes);
        using var result = await PostAsync(client, "/apply", Confirmation(cancel));
        Assert.Contains("Cancellation verified", await FollowAsync(client, result), StringComparison.Ordinal);
        Assert.Equal(2, api.Writes.Count);
        Assert.Equal(new NextGameRequest("cancel", 1, api.Writes[1].ChangeId, StartsAtUtc: null, Confirmed: true), api.Writes[1]);
        Assert.NotEqual(command.ChangeId, api.Writes[1].ChangeId);
    }

    [Theory]
    [InlineData(true, "Saved announcement verified")]
    [InlineData(false, "Outcome unknown")]
    public async Task Lost_response_is_reconciled_by_readback_only(bool committed, string expected)
    {
        using var api = new ScheduleHandler { LoseResponse = true, Commit = committed };
        await using var factory = new ReaderWebApplicationFactory(WebSecurity.OperatorRole);
        using var client = CreateClient(factory, api);
        using var result = await PostAsync(client, "/apply", Confirmation(await ReviewAsync(client)));
        var html = await FollowAsync(client, result);
        Assert.Contains(expected, html, StringComparison.Ordinal);
        Assert.DoesNotContain("ConfirmationToken", html, StringComparison.Ordinal);
        Assert.Equal(!committed, html.Contains("Check saved state", StringComparison.Ordinal));
        var request = Assert.Single(api.Writes);
        api.State = new NextGameResponse(1, Start, Guid.NewGuid(), IsPublicTarget: true, MonitoringEnabled: true);
        Assert.Contains("different change", await FollowAsync(client, result), StringComparison.Ordinal);
        api.State = api.State with { LastChangeId = request.ChangeId, StartsAtUtc = Start.AddHours(1) };
        Assert.Contains("different change", await FollowAsync(client, result), StringComparison.Ordinal);
        api.State = api.State with { StartsAtUtc = Start };
        Assert.Contains("Saved announcement verified", await FollowAsync(client, result), StringComparison.Ordinal);
        Assert.DoesNotContain("Saved announcement verified", await client.GetStringAsync($"{Path}?result=check&change={Guid.NewGuid():D}"), StringComparison.Ordinal);
        Assert.Single(api.Writes);
    }

    [Fact]
    public async Task Missing_api_and_changed_configuration_are_not_empty_schedules()
    {
        using var api = new ScheduleHandler { Unavailable = true };
        await using var factory = new ReaderWebApplicationFactory(WebSecurity.OperatorRole);
        using var client = CreateClient(factory, api);
        var unavailable = await client.GetStringAsync(Path);
        Assert.Contains("Cannot verify", unavailable, StringComparison.Ordinal);
        Assert.DoesNotContain("name=\"Time\"", unavailable, StringComparison.Ordinal);
        api.Unavailable = false;
        api.State = api.State with { IsPublicTarget = false };
        var hidden = await client.GetStringAsync(Path);
        Assert.Contains("not the active public target", hidden, StringComparison.Ordinal);
        Assert.DoesNotContain("name=\"Time\"", hidden, StringComparison.Ordinal);
        api.State = new NextGameResponse(1, Start, Guid.NewGuid(), IsPublicTarget: false, MonitoringEnabled: false);
        var paused = await client.GetStringAsync(Path);
        Assert.Contains("Review cancellation", paused, StringComparison.Ordinal);
        Assert.DoesNotContain("name=\"Time\"", paused, StringComparison.Ordinal);
        Assert.Empty(api.Writes);
    }

    [Fact]
    public void Confirmation_is_bound_to_subject_server_and_deadline()
    {
        var clock = new Clock { Now = Start.AddMinutes(-1) };
        var store = new NextGameConfirmations(clock);
        var draft = new NextGameDraft(Server, Guid.NewGuid(), 0, Start, Cancelling: false);
        Assert.True(store.Issue("owner", draft));
        var token = store.Find(draft.ChangeId, "owner", Server)!.Token!;
        Assert.Null(store.Consume(token, "other", Server));
        Assert.Null(store.Consume(token, "owner", Guid.NewGuid()));
        clock.Now = Start;
        Assert.Null(store.Consume(token, "owner", Server));
        var cancel = new NextGameDraft(Server, Guid.NewGuid(), 1, Start, Cancelling: true);
        Assert.True(store.Issue("owner", cancel));
        clock.Now = Start.AddMinutes(10);
        Assert.Null(store.Find(cancel.ChangeId, "owner", Server));
        clock.Now = Start.AddMinutes(29);
        Assert.True(store.Issue("owner", cancel));
        clock.Now = Start.AddMinutes(30);
        Assert.Null(store.Find(cancel.ChangeId, "owner", Server));
    }

    private static HttpClient CreateClient(ReaderWebApplicationFactory factory, ScheduleHandler handler) =>
        factory.WithWebHostBuilder(builder => builder.ConfigureTestServices(services =>
        {
            services.AddSingleton<TimeProvider>(new Clock());
            services.AddHttpClient<NextGameClient>("schedule-fixture", http =>
                http.BaseAddress = new Uri("https://api.example.test/")).ConfigurePrimaryHttpMessageHandler(() => handler);
        })).CreateClient(new WebApplicationFactoryClientOptions { AllowAutoRedirect = false });

    private static async Task<string> ReviewAsync(HttpClient client, bool cancel = false)
    {
        var initial = await client.GetStringAsync(Path).ConfigureAwait(false);
        var fields = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            [Antiforgery] = Hidden(initial, Antiforgery),
            ["Action"] = cancel ? "cancel" : "publish",
            ["Revision"] = Hidden(initial, "Revision"),
        };
        if (!cancel)
        {
            fields.Add("Date", "2027-01-07");
            fields.Add("Time", "19:00");
        }

        using var review = await PostAsync(client, "/review", fields).ConfigureAwait(false);
        return WebUtility.HtmlDecode(await FollowAsync(client, review).ConfigureAwait(false));
    }

    private static Dictionary<string, string> Confirmation(string body) =>
        new(StringComparer.Ordinal)
        {
            [Antiforgery] = Hidden(body, Antiforgery),
            ["ConfirmationToken"] = Hidden(body, "ConfirmationToken"),
            ["Confirmed"] = "true",
        };

    private static string Hidden(string body, string name)
    {
        var input = body.Split($"name=\"{name}\"")[1].Split('>')[0];
        return input.Split("value=\"")[1].Split('"')[0];
    }

    private static async Task<HttpResponseMessage> PostAsync(HttpClient client, string path, Dictionary<string, string> fields)
    {
        using var form = new FormUrlEncodedContent(fields);
        return await client.PostAsync(Path + path, form).ConfigureAwait(false);
    }

    private static Task<string> FollowAsync(HttpClient client, HttpResponseMessage response)
    {
        Assert.Equal(HttpStatusCode.Redirect, response.StatusCode);
        Assert.True(response.Headers.CacheControl?.NoStore);
        return client.GetStringAsync(response.Headers.Location);
    }

    private sealed class Clock : TimeProvider
    {
        public DateTimeOffset Now { get; set; } = Start.AddHours(-2);
        public override DateTimeOffset GetUtcNow() => Now;
    }

    private sealed class ScheduleHandler : HttpMessageHandler
    {
        public List<NextGameRequest> Writes { get; } = [];
        public NextGameResponse State { get; set; } = new(
            0, StartsAtUtc: null, LastChangeId: null, IsPublicTarget: true, MonitoringEnabled: true);
        public bool Unavailable { get; set; }
        public bool LoseResponse { get; init; }
        public bool Commit { get; init; } = true;

        protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            Assert.Equal($"/api/servers/{Server:D}/next-game", request.RequestUri!.AbsolutePath);
            if (Unavailable)
            {
                return new HttpResponseMessage(HttpStatusCode.NotFound);
            }

            if (request.Method == HttpMethod.Get)
            {
                return Snapshot();
            }

            Assert.Equal(HttpMethod.Post, request.Method);
            var command = await request.Content!.ReadFromJsonAsync<NextGameRequest>(cancellationToken).ConfigureAwait(false);
            Assert.NotNull(command);
            Writes.Add(command);
            if (Commit)
            {
                State = new NextGameResponse(State.Revision + 1, command.Action is "cancel" ? null : Start,
                    command.ChangeId, IsPublicTarget: true, MonitoringEnabled: true);
            }

            return LoseResponse ? throw new HttpRequestException("Response lost") : Snapshot();
        }

        private HttpResponseMessage Snapshot()
        {
            return new HttpResponseMessage(HttpStatusCode.OK) { Content = JsonContent.Create(State) };
        }
    }
}
