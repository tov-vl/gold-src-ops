using System.Net;
using System.Text;
using System.Text.RegularExpressions;
using AwesomeAssertions;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PublicPlayerSearchIntegrationTests
{
    [Theory]
    [InlineData("/leaderboard", "Найти игрока", "Показано 2 совпадения.")]
    [InlineData("/leaderboard?lang=en", "Find a player", "Showing 2 matches.")]
    public async Task Post_renders_escaped_duplicates_with_progress_without_redirect_or_query(string path, string title, string found)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        using var client = factory.CreateClient();
        using var get = await client.GetAsync(path);
        var form = WebUtility.HtmlDecode(await get.Content.ReadAsStringAsync());
        form.Should().Contain(title);
        factory.SearchHandler.RequestCount.Should().Be(0);
        using var response = await SubmitAsync(client, path, form, " <script>player</script> ");
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        response.Headers.Location.Should().BeNull();
        response.Headers.CacheControl!.NoStore.Should().BeTrue();
        response.Headers.GetValues("Referrer-Policy").Should().ContainSingle("no-referrer");
        var html = await response.Content.ReadAsStringAsync();
        WebUtility.HtmlDecode(html).Should().Contain(found).And.Contain("75");
        html.Should().Contain("&lt;script&gt;player&lt;/script&gt;").And.NotContain("<script>player</script>");
        Regex.Count(html, "class=\"player-search-result\"", RegexOptions.CultureInvariant | RegexOptions.NonBacktracking).Should().Be(2);
        factory.SearchHandler.LastName.Should().Be("<script>player</script>");
        factory.SearchHandler.LastMethod.Should().Be(HttpMethod.Post);
        factory.SearchHandler.LastUri!.PathAndQuery.Should().Be("/api/public/players/search");
        factory.SearchHandler.RequestCount.Should().Be(1);
    }

    [Theory]
    [InlineData("fresh", 200, "No match.")]
    [InlineData("busy", 429, "Try again in 7s")]
    [InlineData("unavailable", 503, "Search is unavailable")]
    [InlineData("unavailable", 404, "Search is unavailable")]
    public async Task Empty_busy_and_missing_backend_have_explicit_states_without_rows(string state, int status, string message)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        factory.SearchHandler.Status = (HttpStatusCode)status;
        factory.SearchHandler.Result = new(state, string.Equals(state, "fresh", StringComparison.Ordinal) ? DateTimeOffset.UtcNow : null, false, [], string.Equals(state, "busy", StringComparison.Ordinal) ? 7 : null);
        using var client = factory.CreateClient();
        const string path = "/leaderboard?lang=en";
        using var response = await SubmitAsync(client, path, await client.GetStringAsync(path), "Example");
        var html = await response.Content.ReadAsStringAsync();
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        html.Should().Contain(message).And.NotContain("class=\"player-search-result\"");
        factory.SearchHandler.RequestCount.Should().Be(1);
    }

    [Theory]
    [InlineData("STEAM_0:1:123")]
    [InlineData(" ")]
    [InlineData("ИгрокИгрокИгрокИгрок")]
    [InlineData("line\nbreak")]
    public async Task Invalid_name_never_reaches_API(string name)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        using var client = factory.CreateClient();
        using var response = await SubmitAsync(client, "/leaderboard?lang=en", await client.GetStringAsync("/leaderboard?lang=en"), name);
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        (await response.Content.ReadAsStringAsync()).Should().Contain("data-search-state=\"invalid\"");
        factory.SearchHandler.RequestCount.Should().Be(0);
    }

    [Fact]
    public async Task Disabled_feature_has_no_form_and_rejects_post()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();
        (await client.GetStringAsync("/leaderboard")).Should().NotContain("id=\"player-search\"");
        using var response = await client.PostAsync("/leaderboard", new FormUrlEncodedContent([]));
        response.StatusCode.Should().Be(HttpStatusCode.NotFound);
        factory.SearchHandler.RequestCount.Should().Be(0);
    }

    [Theory]
    [InlineData("missing-token", 400)]
    [InlineData("large", 413)]
    [InlineData("chunked-large", 413)]
    [InlineData("long-field", 400)]
    [InlineData("wrong-content-type", 415)]
    [InlineData("wrong-charset", 415)]
    public async Task Boundary_rejects_unsafe_forms_without_API_call(string scenario, int status)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        using var client = factory.CreateClient();
        using HttpContent content = scenario switch
        {
            "large" => new FormUrlEncodedContent(new Dictionary<string, string>(StringComparer.Ordinal) { ["Model.Name"] = new string('x', 4096) }),
            "chunked-large" => new StreamContent(new NonSeekableStream(Encoding.UTF8.GetBytes("Model.Name=" + new string('x', 4096))))
            { Headers = { ContentType = new("application/x-www-form-urlencoded") } },
            "long-field" => new FormUrlEncodedContent(new Dictionary<string, string>(StringComparer.Ordinal) { ["Model.Name"] = new string('x', 257) }),
            "wrong-charset" => new StringContent("Model.Name=Example", Encoding.Unicode, "application/x-www-form-urlencoded"),
            "wrong-content-type" => new StringContent("{}"),
            _ => new FormUrlEncodedContent(new Dictionary<string, string>(StringComparer.Ordinal) { ["Model.Name"] = "Example", ["_handler"] = "player-search" })
        };
        using var response = await client.PostAsync("/leaderboard", content);
        response.StatusCode.Should().Be((HttpStatusCode)status);
        factory.SearchHandler.RequestCount.Should().Be(0);
    }

    [Theory]
    [InlineData("ru", "Часть ника")]
    [InlineData("en", "Part of a nickname")]
    public async Task Contains_form_preserves_mode_and_escaped_actual_names_then_allows_short_exact_name(string language, string label)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        factory.SearchHandler.Result = new("fresh", DateTimeOffset.UtcNow, false,
            [new(1, "<script>AbC", 0, 1, 1), new(2, "ABCtail", 0, 1, 1)], null);
        using var client = factory.CreateClient();
        var path = "/leaderboard?lang=" + language;
        var form = await client.GetStringAsync(path);
        WebUtility.HtmlDecode(form).Should().Contain(label);
        using var response = await SubmitAsync(client, path, form, " abc ", "contains");
        var html = await response.Content.ReadAsStringAsync();
        html.Should().Contain("&lt;script&gt;AbC").And.Contain("ABCtail").And.NotContain("<script>AbC");
        html.Should().MatchRegex("<input type=\"radio\" name=\"Model\\.Match\" value=\"contains\"[^>]* checked");
        factory.SearchHandler.LastMatch.Should().Be("contains");
        factory.SearchHandler.LastName.Should().Be("abc");
        response.Headers.CacheControl!.NoStore.Should().BeTrue();
        response.Headers.Location.Should().BeNull();
        using var invalid = await SubmitAsync(client, path, html, "ab", "contains");
        var invalidHtml = WebUtility.HtmlDecode(await invalid.Content.ReadAsStringAsync());
        invalidHtml.Should().Contain("value=\"ab\"");
        invalidHtml.Should().MatchRegex("<input type=\"radio\" name=\"Model\\.Match\" value=\"contains\"[^>]* checked");
        invalidHtml.Should().Contain("data-search-state=\"invalid\"").And.NotContain("class=\"player-search-result\"");
        factory.SearchHandler.RequestCount.Should().Be(1);
        factory.SearchHandler.Result = null;
        using var exact = await SubmitAsync(client, path, invalidHtml, "ab", "exact");
        (await exact.Content.ReadAsStringAsync()).Should().MatchRegex("<input type=\"radio\" name=\"Model\\.Match\" value=\"exact\"[^>]* checked").And.Contain("data-search-state=\"fresh\"");
        factory.SearchHandler.LastMatch.Should().Be("exact");
        factory.SearchHandler.LastName.Should().Be("ab");
        factory.SearchHandler.RequestCount.Should().Be(2);
    }

    [Theory]
    [InlineData("")]
    [InlineData("CONTAINS")]
    [InlineData("fuzzy")]
    public async Task Tampered_form_mode_is_invalid_without_API_access(string match)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        using var client = factory.CreateClient();
        using var response = await SubmitAsync(client, "/leaderboard", await client.GetStringAsync("/leaderboard"), "abc", match);
        (await response.Content.ReadAsStringAsync()).Should().Contain("data-search-state=\"invalid\"");
        factory.SearchHandler.RequestCount.Should().Be(0);
    }

    [Theory]
    [InlineData("ru", "Искать по части ника")]
    [InlineData("en", "Search for part of the nickname")]
    public async Task Empty_exact_result_offers_explicit_contains_action_and_preserves_busy_retry(string language, string label)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        factory.SearchHandler.Result = new("fresh", DateTimeOffset.UtcNow, false, [], null);
        using var client = factory.CreateClient();
        var path = "/leaderboard?lang=" + language;
        var initial = await client.GetStringAsync(path);
        initial.Should().NotContain("id=\"player-search-contains\"");
        using var empty = await SubmitAsync(client, path, initial, "  Пример  ", "exact");
        var html = await empty.Content.ReadAsStringAsync();
        WebUtility.HtmlDecode(html).Should().Contain(label).And.Contain("value=\"Пример\"");
        html.Should().Contain("id=\"player-search-contains\"").And.Contain("form=\"player-search-form\"");
        factory.SearchHandler.LastMatch.Should().Be("exact");
        factory.SearchHandler.RequestCount.Should().Be(1);

        factory.SearchHandler.Status = HttpStatusCode.TooManyRequests;
        factory.SearchHandler.Result = new("busy", null, false, [], 7);
        using var busy = await SubmitAsync(client, path, html, "Пример", "exact", "contains");
        var busyHtml = await busy.Content.ReadAsStringAsync();
        busyHtml.Should().Contain("data-search-state=\"busy\"").And.Contain("data-search-retry-seconds=\"7\"")
            .And.NotContain("id=\"player-search-contains\"");
        busyHtml.Should().MatchRegex("<input type=\"radio\" name=\"Model\\.Match\" value=\"contains\"[^>]* checked");
        factory.SearchHandler.LastMatch.Should().Be("contains");
        factory.SearchHandler.LastName.Should().Be("Пример");
        factory.SearchHandler.RequestCount.Should().Be(2);

        factory.SearchHandler.Status = HttpStatusCode.OK;
        factory.SearchHandler.Result = null;
        using var retry = await SubmitAsync(client, path, busyHtml, "Пример", "contains");
        (await retry.Content.ReadAsStringAsync()).Should().Contain("class=\"player-search-result\"")
            .And.NotContain("id=\"player-search-contains\"");
        factory.SearchHandler.LastMatch.Should().Be("contains");
        factory.SearchHandler.RequestCount.Should().Be(3);
    }

    [Theory]
    [InlineData("exact", "ab")]
    [InlineData("exact", "😀😀")]
    [InlineData("contains", "Example")]
    public async Task Empty_result_does_not_offer_unusable_or_repeated_contains_action(string match, string name)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        factory.SearchHandler.Result = new("fresh", DateTimeOffset.UtcNow, false, [], null);
        using var client = factory.CreateClient();
        using var response = await SubmitAsync(client, "/leaderboard", await client.GetStringAsync("/leaderboard"), name, match);
        (await response.Content.ReadAsStringAsync()).Should().Contain("data-search-state=\"fresh\"")
            .And.NotContain("id=\"player-search-contains\"");
        factory.SearchHandler.RequestCount.Should().Be(1);
    }

    [Theory]
    [InlineData("exact", "ab")]
    [InlineData("exact", "😀😀")]
    [InlineData("exact", "STEAM_0:1:123")]
    [InlineData("fuzzy", "Example")]
    [InlineData("", "Example")]
    public async Task Contains_action_cannot_bypass_query_or_mode_validation(string match, string name)
    {
        await using var factory = new PublicDashboardWebApplicationFactory(searchEnabled: true);
        using var client = factory.CreateClient();
        using var response = await SubmitAsync(client, "/leaderboard", await client.GetStringAsync("/leaderboard"), name, match, "contains");
        (await response.Content.ReadAsStringAsync()).Should().Contain("data-search-state=\"invalid\"")
            .And.NotContain("id=\"player-search-contains\"");
        factory.SearchHandler.RequestCount.Should().Be(0);
    }

    private sealed class NonSeekableStream(byte[] bytes) : MemoryStream(bytes)
    {
        public override bool CanSeek => false;
    }

    private static async Task<HttpResponseMessage> SubmitAsync(HttpClient client, string path, string html, string name, string? match = null, string? action = null)
    {
        var token = Regex.Match(html, "name=\"__RequestVerificationToken\" value=\"(?<token>[^\"]+)\"", RegexOptions.CultureInvariant | RegexOptions.ExplicitCapture | RegexOptions.NonBacktracking).Groups["token"].Value;
        token.Should().NotBeEmpty();
        var fields = new Dictionary<string, string>(StringComparer.Ordinal)
        {
            ["__RequestVerificationToken"] = WebUtility.HtmlDecode(token),
            ["_handler"] = "player-search",
            ["Model.Name"] = name
        };
        if (match is not null) fields["Model.Match"] = match;
        if (action is not null) fields["Model.Action"] = action;
        using var content = new FormUrlEncodedContent(fields);
        return await client.PostAsync(path, content);
    }
}
