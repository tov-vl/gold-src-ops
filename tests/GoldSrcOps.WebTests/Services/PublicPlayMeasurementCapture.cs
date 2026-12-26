using System.Diagnostics.Metrics;
using AwesomeAssertions;
using GoldSrcOps.Web.Services;
using Microsoft.Extensions.DependencyInjection;

namespace GoldSrcOps.WebTests.Services;

internal static class PublicPlayMeasurementCapture
{
    internal static Dictionary<string, long> Read(IServiceProvider services)
    {
        var metrics = services.GetRequiredService<PublicPlayMetrics>();
        var values = new Dictionary<string, long>(StringComparer.Ordinal);
        using var listener = new MeterListener();
        listener.InstrumentPublished = (instrument, observer) =>
        {
            if (!ReferenceEquals(instrument.Meter.Scope, metrics))
            {
                return;
            }

            instrument.Meter.Name.Should().Be(PublicPlayMetrics.MeterName);
            instrument.Name.Should().Be(PublicPlayMetrics.CounterName);
            instrument.Should().BeOfType<ObservableCounter<long>>();
            observer.EnableMeasurementEvents(instrument);
        };
        listener.SetMeasurementEventCallback<long>((_, value, tags, _) =>
        {
            var tag = tags.ToArray().Should().ContainSingle().Which;
            tag.Key.Should().Be("action");
            values.Add((string)tag.Value!, value);
        });
        listener.Start();
        listener.RecordObservableInstruments();
        return values;
    }
}
