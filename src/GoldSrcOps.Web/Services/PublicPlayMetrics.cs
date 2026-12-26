using System.Diagnostics.Metrics;

namespace GoldSrcOps.Web.Services;

internal sealed class PublicPlayMetrics : IDisposable
{
    public const string MeterName = "GoldSrcOps.Web.PublicPlay";
    public const string CounterName = "goldsrcops.web.play.actions";

    // Wire codes 1..5 in public-join.js. Never use client input as a metric label.
    private static readonly string[] Actions = ["guide_click", "steam_click", "command_copy", "invite_copy", "help_open"];
    private readonly long[] _counts = new long[Actions.Length];
    private readonly Meter? _meter;

    public PublicPlayMetrics(IConfiguration configuration)
    {
        if (!configuration.GetValue<bool>("PublicPlayActions:Enabled"))
        {
            return;
        }

        _meter = new Meter(new MeterOptions(MeterName) { Scope = this });
        _meter.CreateObservableCounter(CounterName, Observe, description: "Reported actions on public connection controls.");
    }

    public bool Enabled => _meter is not null;

    internal bool TryRecord(byte code)
    {
        if (!Enabled || code == 0 || code > Actions.Length)
        {
            return false;
        }

        Interlocked.Increment(ref _counts[code - 1]);
        return true;
    }

    private IEnumerable<Measurement<long>> Observe() =>
        Actions.Select((action, index) => new Measurement<long>(Interlocked.Read(ref _counts[index]),
            new KeyValuePair<string, object?>("action", action)));

    public void Dispose() => _meter?.Dispose();
}
