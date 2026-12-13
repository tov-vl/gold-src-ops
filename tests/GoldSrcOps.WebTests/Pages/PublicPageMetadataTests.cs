using System.Buffers.Binary;
using System.Net;
using System.Xml.Linq;
using AwesomeAssertions;
using GoldSrcOps.Web.Localization;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PublicPageMetadataTests
{
    private const string Origin = "https://goldsrcops.com";

    [Theory]
    [InlineData("/", "Status", "ru")]
    [InlineData("/", "Status", "en")]
    [InlineData("/play", "Play", "ru")]
    [InlineData("/play", "Play", "en")]
    [InlineData("/leaderboard", "Leaderboard", "ru")]
    [InlineData("/leaderboard", "Leaderboard", "en")]
    public async Task Public_head_links_only_to_the_canonical_language_pair(string path, string page, string language)
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();
        client.DefaultRequestHeaders.Host = "other.example.test";
        using var response = await client.GetAsync($"{path}?lang={language}&range=7d&ref=private-marker");
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        var html = await response.Content.ReadAsStringAsync();
        var head = WebUtility.HtmlDecode(html[..html.IndexOf("</head>", StringComparison.Ordinal)]);
        var text = PublicPageText.For(language);
        var title = text[page + "Title"];
        var description = text[page + "Description"];
        var russian = Origin + path;
        var english = russian + "?lang=en";
        var isEnglish = string.Equals(language, "en", StringComparison.Ordinal);
        var canonical = isEnglish ? english : russian;
        var locale = isEnglish ? "en_US" : "ru_RU";

        head.Should().Contain("<title>", Exactly.Once())
            .And.Contain($"<title>{title}</title>")
            .And.Contain($"name=\"description\" content=\"{description}\"")
            .And.Contain("rel=\"canonical\"", Exactly.Once())
            .And.Contain($"rel=\"canonical\" href=\"{canonical}\"")
            .And.Contain($"hreflang=\"ru\" href=\"{russian}\"")
            .And.Contain($"hreflang=\"en\" href=\"{english}\"")
            .And.Contain($"hreflang=\"x-default\" href=\"{russian}\"")
            .And.Contain($"property=\"og:url\" content=\"{canonical}\"")
            .And.Contain($"property=\"og:title\" content=\"{title}\"")
            .And.Contain($"property=\"og:description\" content=\"{description}\"")
            .And.Contain($"property=\"og:locale\" content=\"{locale}\"")
            .And.Contain($"property=\"og:image\" content=\"{Origin}/server-card.png\"")
            .And.NotContain("other.example.test")
            .And.NotContain("private-marker")
            .And.NotContain("range=7d")
            .And.NotContain(PublicDashboardWebApplicationFactory.PrivateDataSentinel);
    }

    [Fact]
    public async Task Sitemap_contains_only_the_public_language_pairs_and_requires_no_api_calls()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();
        var robots = await client.GetStringAsync("/robots.txt");
        robots.Should().Contain($"Sitemap: {Origin}/sitemap.xml");
        using var response = await client.GetAsync("/sitemap.xml");
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        response.Content.Headers.ContentType?.MediaType.Should().BeOneOf("application/xml", "text/xml");
        var sitemap = XDocument.Parse(await response.Content.ReadAsStringAsync());
        XNamespace ns = "http://www.sitemaps.org/schemas/sitemap/0.9";
        sitemap.Root!.Name.Should().Be(ns + "urlset");
        sitemap.Root.Elements(ns + "url").Select(url => url.Element(ns + "loc")?.Value)
            .Should().BeEquivalentTo(
                Origin + "/", Origin + "/?lang=en",
                Origin + "/play", Origin + "/play?lang=en",
                Origin + "/leaderboard", Origin + "/leaderboard?lang=en");
        factory.Handler.RequestedPaths.Should().BeEmpty();
    }

    [Fact]
    public async Task Share_image_is_an_anonymous_png_with_the_declared_dimensions()
    {
        await using var factory = new PublicDashboardWebApplicationFactory();
        using var client = factory.CreateClient();
        using var response = await client.GetAsync("/server-card.png");
        response.StatusCode.Should().Be(HttpStatusCode.OK);
        response.Content.Headers.ContentType?.MediaType.Should().Be("image/png");
        var bytes = await response.Content.ReadAsByteArrayAsync();
        bytes.Should().StartWith([137, 80, 78, 71, 13, 10, 26, 10]);
        BinaryPrimitives.ReadInt32BigEndian(bytes.AsSpan(16)).Should().Be(1200);
        BinaryPrimitives.ReadInt32BigEndian(bytes.AsSpan(20)).Should().Be(630);
        factory.Handler.RequestedPaths.Should().BeEmpty();
    }
}
