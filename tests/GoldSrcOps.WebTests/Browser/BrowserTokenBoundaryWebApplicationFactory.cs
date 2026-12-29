using System.Globalization;
using System.Net;
using System.Security.Claims;
using GoldSrcOps.Contracts.Monitoring;
using GoldSrcOps.Web.Hosting;
using GoldSrcOps.Web.Security;
using GoldSrcOps.Web.Services;
using GoldSrcOps.WebTests.Pages;
using Microsoft.AspNetCore.Authentication;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.AspNetCore.TestHost;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.DependencyInjection.Extensions;

namespace GoldSrcOps.WebTests.Browser;

internal sealed class BrowserTokenBoundaryWebApplicationFactory : WebApplicationFactory<Program>
{
    public const string AuthenticationCookieName = "__Host-GoldSrcOps.Web";
    public const string SignInPath = "/test-only/sign-in";
    public const string FixtureStageHeader = "x-goldsrcops-browser-fixture-stage";
    public const string PipelineStage = "pipeline";
    public const string SignInStage = "sign-in";
    public const string AccessTokenSentinel =
        "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJicm93c2VyLWFjY2VzcyJ9.c2lnbmF0dXJl";
    public const string IdTokenSentinel =
        "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJicm93c2VyLWlkIn0.c2lnbmF0dXJl";

    private readonly bool searchEnabled;
    private readonly HttpMessageHandler? _gameHostHealthHandler;
    private readonly HttpMessageHandler? _credentialExpiryHandler;
    private readonly HttpMessageHandler? _archiveHealthHandler;
    private readonly HttpMessageHandler? _pollingHealthHandler;
    private readonly HttpMessageHandler? _retentionHealthHandler;
    private readonly HttpMessageHandler? _commandDispatchHealthHandler;
    private readonly IIncidentDeliveryHealthClient? _incidentDeliveryHealthClient;
    public PlayerSearchFixtureHandler SearchHandler { get; } = new();
    public bool PlayActionsEnabled { get; init; }
    private readonly bool serverEnabled;
    private readonly PublicServerJoinResponse? serverJoinResponse;
    private readonly HttpStatusCode? serverJoinFailureStatus;
    private readonly PublicLeaderboardResponse? leaderboard;
    private readonly HttpStatusCode? leaderboardFailure;
    private readonly bool _rejectSignIn;
    private NavigationProbe? _navigation;

    public BrowserTokenBoundaryWebApplicationFactory(
        bool serverEnabled = true,
        PublicServerJoinResponse? serverJoinResponse = null,
        HttpStatusCode? serverJoinFailureStatus = null,
        PublicLeaderboardResponse? leaderboard = null,
        HttpStatusCode? leaderboardFailure = null,
        bool searchEnabled = false,
        HttpMessageHandler? gameHostHealthHandler = null,
        HttpMessageHandler? credentialExpiryHandler = null,
        HttpMessageHandler? archiveHealthHandler = null,
        HttpMessageHandler? pollingHealthHandler = null,
        IIncidentDeliveryHealthClient? incidentDeliveryHealthClient = null,
        HttpMessageHandler? retentionHealthHandler = null,
        HttpMessageHandler? commandDispatchHealthHandler = null,
        bool rejectSignIn = false)
    {
        _gameHostHealthHandler = gameHostHealthHandler;
        _credentialExpiryHandler = credentialExpiryHandler;
        _archiveHealthHandler = archiveHealthHandler;
        _pollingHealthHandler = pollingHealthHandler;
        _retentionHealthHandler = retentionHealthHandler;
        _commandDispatchHealthHandler = commandDispatchHealthHandler;
        _incidentDeliveryHealthClient = incidentDeliveryHealthClient;
        this.searchEnabled = searchEnabled;
        this.serverEnabled = serverEnabled;
        this.serverJoinResponse = serverJoinResponse;
        this.serverJoinFailureStatus = serverJoinFailureStatus;
        this.leaderboard = leaderboard;
        this.leaderboardFailure = leaderboardFailure;
        _rejectSignIn = rejectSignIn;
        // Bind before the minimal host starts, even when the image supplies HTTP_PORTS.
        UseKestrel(static options => options.Listen(IPAddress.Loopback, 0));
    }

    protected override void ConfigureWebHost(IWebHostBuilder builder)
    {
        builder.UseEnvironment("Production");
        builder.UseStaticWebAssets();
        builder.ConfigureAppConfiguration((_, configuration) =>
        {
            configuration.AddInMemoryCollection(
                new Dictionary<string, string?>(StringComparer.Ordinal)
                {
                    ["GoldSrcOpsApi:BaseUrl"] = "https://api.example.test/",
                    ["Authentication:Enabled"] = "false",
                    ["PublicPlayActions:Enabled"] = PlayActionsEnabled.ToString(),
                    ["PublicPlayerSearch:Enabled"] = searchEnabled.ToString(),
                });
        });
        builder.ConfigureTestServices(services =>
        {
            if (_gameHostHealthHandler is not null)
            {
                services.AddHttpClient<IGameHostHealthClient, GameHostHealthClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _gameHostHealthHandler);
            }
            if (_credentialExpiryHandler is not null)
            {
                services.AddHttpClient<ICredentialExpiryClient, CredentialExpiryClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _credentialExpiryHandler);
            }
            if (_archiveHealthHandler is not null)
            {
                services.AddHttpClient<IArchiveHealthClient, ArchiveHealthClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _archiveHealthHandler);
            }
            if (_pollingHealthHandler is not null)
            {
                services.AddHttpClient<IPollingHealthClient, PollingHealthClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _pollingHealthHandler);
            }
            if (_retentionHealthHandler is not null)
            {
                services.AddHttpClient<IRetentionHealthClient, RetentionHealthClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _retentionHealthHandler);
            }
            if (_commandDispatchHealthHandler is not null)
            {
                services.AddHttpClient<ICommandDispatchHealthClient, CommandDispatchHealthClient>()
                    .ConfigurePrimaryHttpMessageHandler(() => _commandDispatchHealthHandler);
            }
            services.RemoveAll<WebAuthenticationState>();
            services.AddSingleton(new WebAuthenticationState(Enabled: true));
            services.RemoveAll<IReaderApiClient>();
            services.AddSingleton<IReaderApiClient>(
                new ReaderWebApplicationFactory.FixtureReaderApiClient(serverEnabled));
            services.RemoveAll<IProviderOperationsClient>();
            services.AddSingleton<IProviderOperationsClient>(
                new ReaderWebApplicationFactory.FixtureProviderOperationsClient());
            if (_incidentDeliveryHealthClient is not null)
            {
                services.RemoveAll<IIncidentDeliveryHealthClient>();
                services.AddSingleton(_incidentDeliveryHealthClient);
            }
            var publicStatusHandler =
                new PublicDashboardWebApplicationFactory.FixturePublicStatusHandler(
                    statusUnavailable: false,
                    serverJoinResponse: serverJoinResponse,
                    serverJoinFailureStatus: serverJoinFailureStatus,
                    leaderboard: leaderboard, leaderboardFailure: leaderboardFailure);
            services.RemoveAll<PublicPlayerSearchOptions>();
            services.AddSingleton(new PublicPlayerSearchOptions(searchEnabled));
            services.RemoveAll<PublicPlayerSearchClient>();
            services.AddSingleton(provider => new PublicPlayerSearchClient(new HttpClient(SearchHandler)
            {
                BaseAddress = new Uri("https://api.example.test/")
            }, provider.GetRequiredService<PublicApiMetrics>()));
            services.RemoveAll<PublicStatusClient>();
            services.AddSingleton(provider => new PublicStatusClient(new HttpClient(publicStatusHandler)
            {
                BaseAddress = new Uri("https://api.example.test/")
            }, provider.GetRequiredService<PublicApiMetrics>()));
            services.AddSingleton<IStartupFilter>(new BrowserSignInStartupFilter(this));
        });
    }

    // Keep evidence local to one navigation, including its expected redirect.
    // A late OnStarting callback must still refer to the original probe.
    internal sealed class NavigationProbe : IDisposable
    {
        private readonly BrowserTokenBoundaryWebApplicationFactory _factory;
        private readonly string _requestedPath;
        private readonly string _expectedPath;
        private readonly Lock _gate = new();
        private int _entered;
        private int _marked;
        private int _lastStatus;

        public NavigationProbe(BrowserTokenBoundaryWebApplicationFactory factory, Uri requested, Uri expected)
        {
            _factory = factory;
            _requestedPath = requested.AbsolutePath;
            _expectedPath = expected.AbsolutePath;
            if (Interlocked.CompareExchange(ref factory._navigation, this, comparand: null) is not null)
            {
                throw new InvalidOperationException("The fixture is already observing a navigation.");
            }
        }

        public NavigationProbe? Enter(HttpRequest request)
        {
            if (!HttpMethods.IsGet(request.Method)
                || (!string.Equals(request.Path.Value, _requestedPath, StringComparison.Ordinal)
                    && !string.Equals(request.Path.Value, _expectedPath, StringComparison.Ordinal)))
            {
                return null;
            }

            lock (_gate)
            {
                _entered++;
            }

            return this;
        }

        public void Mark(int status)
        {
            lock (_gate)
            {
                _marked++;
                _lastStatus = status;
            }
        }

        public string Describe()
        {
            lock (_gate)
            {
                var status = _marked == 0 ? "none" : _lastStatus.ToString(CultureInfo.InvariantCulture);
                return string.Create(CultureInfo.InvariantCulture, $"entered={_entered}; marked={_marked}; lastStatus={status}");
            }
        }

        public void Dispose() => Interlocked.CompareExchange(ref _factory._navigation, value: null, comparand: this);
    }

    private sealed class BrowserSignInStartupFilter(BrowserTokenBoundaryWebApplicationFactory factory) : IStartupFilter
    {
        public Action<IApplicationBuilder> Configure(Action<IApplicationBuilder> next) =>
            application =>
            {
                application.Use(async (context, continuePipeline) =>
                {
                    var isSignIn = context.Request.Path == SignInPath;
                    var probe = Volatile.Read(ref factory._navigation)?.Enter(context.Request);
                    context.Response.OnStarting(() =>
                    {
                        context.Response.Headers[FixtureStageHeader] = isSignIn ? SignInStage : PipelineStage;
                        probe?.Mark(context.Response.StatusCode);
                        return Task.CompletedTask;
                    });

                    if (!isSignIn)
                    {
                        await continuePipeline();
                        return;
                    }

                    if (factory._rejectSignIn)
                    {
                        context.Response.StatusCode = StatusCodes.Status400BadRequest;
                        return;
                    }

                    var identity = new ClaimsIdentity(
                        [
                            new Claim(ClaimTypes.Name, "Browser boundary user"),
                            new Claim(WebSecurity.SubjectClaim, "browser-boundary-user"),
                            new Claim(ClaimTypes.Role, WebSecurity.OperatorRole),
                        ],
                        CookieAuthenticationDefaults.AuthenticationScheme,
                        ClaimTypes.Name,
                        ClaimTypes.Role);
                    var properties = new AuthenticationProperties
                    {
                        ExpiresUtc = DateTimeOffset.UtcNow.AddMinutes(5),
                        IsPersistent = false,
                    };
                    properties.StoreTokens(
                        [
                            new AuthenticationToken
                            {
                                Name = "access_token",
                                Value = AccessTokenSentinel,
                            },
                            new AuthenticationToken
                            {
                                Name = "id_token",
                                Value = IdTokenSentinel,
                            },
                        ]);

                    await context.SignInAsync(
                        CookieAuthenticationDefaults.AuthenticationScheme,
                        new ClaimsPrincipal(identity),
                        properties);
                    context.Response.Redirect("/operator/servers");
                });
                next(application);
            };
    }
}
