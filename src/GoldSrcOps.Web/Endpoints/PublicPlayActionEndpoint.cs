using GoldSrcOps.Web.Services;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.RateLimiting;

namespace GoldSrcOps.Web.Endpoints;

internal static class PublicPlayActionEndpoint
{
    private const string Policy = "PublicPlayActions";

    public static void AddPublicPlayActions(this IServiceCollection services)
    {
        services.AddSingleton<PublicPlayMetrics>();
        services.AddRateLimiter(static options =>
        {
            options.RejectionStatusCode = StatusCodes.Status429TooManyRequests;
            options.AddFixedWindowLimiter(Policy, static limiter =>
            {
                limiter.PermitLimit = 60;
                limiter.Window = TimeSpan.FromSeconds(10);
                limiter.QueueLimit = 0;
            });
        });
    }

    public static void MapPublicPlayActions(this IEndpointRouteBuilder endpoints)
    {
        var endpoint = endpoints.MapPost("/play/action", RecordAsync)
            .AllowAnonymous()
            .WithMetadata(new SkipStatusCodePagesAttribute());
        if (endpoints.ServiceProvider.GetRequiredService<PublicPlayMetrics>().Enabled)
        {
            endpoint.RequireRateLimiting(Policy);
        }
    }

    private static async Task<IResult> RecordAsync(HttpRequest request, PublicPlayMetrics metrics, CancellationToken cancellationToken)
    {
        request.HttpContext.Response.Headers.CacheControl = "no-store";
        if (!metrics.Enabled)
        {
            return Results.NotFound();
        }

        if (!string.Equals(request.Headers["Sec-Fetch-Site"], "same-origin", StringComparison.Ordinal) ||
            request.Headers.ContainsKey("Cookie") || request.Headers.ContainsKey("Authorization") ||
            request.Headers.ContainsKey("Referer"))
        {
            return Results.StatusCode(StatusCodes.Status403Forbidden);
        }

        if (!string.Equals(request.ContentType, "application/octet-stream", StringComparison.OrdinalIgnoreCase) ||
            request.Headers.ContainsKey("Content-Encoding"))
        {
            return Results.StatusCode(StatusCodes.Status415UnsupportedMediaType);
        }

        if (request.QueryString.HasValue || request.ContentLength != 1 || request.Headers.ContainsKey("Transfer-Encoding"))
        {
            return Results.BadRequest();
        }

        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        deadline.CancelAfter(TimeSpan.FromSeconds(2));
        var buffer = new byte[2];
        try
        {
            var length = await request.Body.ReadAtLeastAsync(buffer, buffer.Length, throwOnEndOfStream: false, deadline.Token)
                .ConfigureAwait(false);
            return length == 1 && metrics.TryRecord(buffer[0]) ? Results.NoContent() : Results.BadRequest();
        }
        catch (OperationCanceledException) when (!cancellationToken.IsCancellationRequested)
        {
            return Results.StatusCode(StatusCodes.Status408RequestTimeout);
        }
    }
}
