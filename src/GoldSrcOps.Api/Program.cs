using GoldSrcOps.Api.Endpoints;
using GoldSrcOps.Api.Hosting;
using GoldSrcOps.Api.Security;
using GoldSrcOps.Application.Alerts;
using GoldSrcOps.Application.Commands;
using GoldSrcOps.Application.Credentials;
using GoldSrcOps.Application.GameEvents;
using GoldSrcOps.Application.Incidents;
using GoldSrcOps.Application.Monitoring;
using GoldSrcOps.Application.Servers;
using GoldSrcOps.Application.Telemetry;
using GoldSrcOps.Infrastructure;
using GoldSrcOps.Infrastructure.Persistence;
using Microsoft.AspNetCore.Diagnostics.HealthChecks;
using OpenTelemetry.Metrics;
using OpenTelemetry.Resources;

var builder = WebApplication.CreateBuilder(args);

if (builder.Environment.IsDevelopment())
{
    builder.Configuration.AddJsonFile(
        "appsettings.Local.json",
        optional: true,
        reloadOnChange: true);
}

builder.Services.AddOpenApi();
builder.Services.AddProblemDetails();
builder.Services.AddPublicPlayerSearchAdmission();
builder.Services.AddOutputCache(static options =>
{
    options.AddPolicy(
        PublicStatusEndpoints.CachePolicyName,
        static policy => policy.Expire(TimeSpan.FromSeconds(15)));
    options.AddPolicy(
        PublicStatusEndpoints.A2sHistoryCachePolicyName,
        static policy => policy
            .Expire(TimeSpan.FromMinutes(1))
            .SetVaryByQuery("window"));
    options.AddPolicy(
        PublicStatusEndpoints.ServerJoinCachePolicyName,
        static policy => policy.Expire(TimeSpan.FromSeconds(15)));
});
var reverseProxyEnabled = ReverseProxyConfiguration.Configure(
    builder.Services,
    builder.Configuration);
builder.Services.AddGoldSrcOpsSecurity(builder.Environment);
builder.Services.AddScoped<AlertDeliveryReadService>();
builder.Services.AddScoped<AlertDeliveryReplayService>();
builder.Services.AddScoped<ServersService>();
builder.Services.AddScoped<NextGameService>();
builder.Services.AddScoped<IncidentsService>();
builder.Services.AddScoped<MonitoringReadService>();
builder.Services.AddScoped<ServerCredentialsService>();
builder.Services.AddScoped<CommandExecutionService>();
builder.Services.AddScoped<GameEventIngestionService>();
builder.Services.AddScoped<GameEventReadService>();
builder.Services.AddSingleton(static services => PublicServerJoinOptions.FromConfiguration(
    services.GetRequiredService<IConfiguration>()));
builder.Services.AddInfrastructure(builder.Configuration, builder.Environment);
var otlpMetricsOptions = OtlpMetricsOptions.FromConfiguration(builder.Configuration);
builder.Services.AddHealthChecks()
    .AddDbContextCheck<GoldSrcOpsDbContext>(
        name: "database",
        tags: ["ready"]);
builder.Services.AddOpenTelemetry()
    .ConfigureResource(static resource => resource.AddService("GoldSrcOps"))
    .WithMetrics(metrics => metrics
        .AddAspNetCoreInstrumentation()
        .AddRuntimeInstrumentation()
        .AddMeter(GoldSrcOpsMetrics.MeterName)
        .AddPrometheusExporter()
        .AddConfiguredOtlpExporter(otlpMetricsOptions));

builder.Services.AddGameHostHealthSource(builder.Configuration);

var app = builder.Build();
_ = app.Services.GetRequiredService<PublicServerJoinOptions>();
_ = app.Services.GetRequiredService<PublicPlayerSearchSettings>();

if (app.Environment.IsDevelopment())
{
    app.MapOpenApi()
        .RequireAuthorization(GoldSrcOpsSecurity.ReaderPolicy);
}

if (reverseProxyEnabled)
{
    app.UseForwardedHeaders();
}

app.UseHttpsRedirection();
app.Use(async (context, next) =>
{
    if (context.Request.Path.StartsWithSegments(new PathString("/api/operator/retention-health"), StringComparison.OrdinalIgnoreCase) ||
        context.Request.Path.StartsWithSegments(new PathString("/api/operator/command-dispatch-health"), StringComparison.OrdinalIgnoreCase))
    {
        context.Response.Headers.CacheControl = "no-store";
    }

    await next(context).ConfigureAwait(false);
});
app.UseAuthentication();
app.UseAuthorization();
app.UseRateLimiter();
app.UseOutputCache();

app.MapHealthChecks("/health/live", new HealthCheckOptions
{
    Predicate = static _ => false
})
    .AllowAnonymous();
app.MapHealthChecks("/health/ready", new HealthCheckOptions
{
    Predicate = static healthCheck => healthCheck.Tags.Contains("ready")
})
    .AllowAnonymous();
app.MapPrometheusScrapingEndpoint("/metrics")
    .RequireAuthorization(GoldSrcOpsSecurity.ReaderPolicy);
app.MapPublicStatusEndpoints();
app.MapPublicPlayerSearchEndpoints();
app.MapAlertDeliveryEndpoints();
app.MapServerEndpoints();
app.MapNextGameEndpoints();
app.MapIncidentEndpoints();
app.MapDashboardEndpoints();
app.MapGameHostHealthEndpoints();
app.MapArchiveHealthEndpoints();
app.MapPollingHealthEndpoints();
app.MapRetentionHealthEndpoints();
app.MapCommandDispatchHealthEndpoints();
app.MapCredentialExpiryEndpoints();
app.MapCommandEndpoints();
app.MapGameEventEndpoints();

app.Run();

public partial class Program;
