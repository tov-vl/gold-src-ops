using System.Security.Cryptography;
using GoldSrcOps.Web.Services;
using Microsoft.AspNetCore.WebUtilities;

namespace GoldSrcOps.Web.Security;

internal sealed class NextGameConfirmations(TimeProvider timeProvider)
{
    private static readonly TimeSpan Lifetime = TimeSpan.FromMinutes(10);
    private const int Capacity = 1_024;
    private readonly Lock _sync = new();
    private readonly Dictionary<Guid, Entry> _entries = [];

    internal sealed record Entry(string Subject, NextGameDraft Draft, string? Token, DateTimeOffset Deadline);

    internal bool Issue(string subject, NextGameDraft draft)
    {
        var now = timeProvider.GetUtcNow();
        var end = draft.Cancelling ? draft.Start + NextGameTime.Duration : draft.Start;
        if (string.IsNullOrWhiteSpace(subject) || draft.ServerId == Guid.Empty || draft.ChangeId == Guid.Empty ||
            draft.Revision < 0 || end <= now || draft.Start - now > NextGameTime.Horizon)
        {
            return false;
        }

        lock (_sync)
        {
            foreach (var id in _entries.Where(item => item.Value.Deadline <= now).Select(static item => item.Key).ToArray())
            {
                _entries.Remove(id);
            }

            return _entries.Count < Capacity && _entries.TryAdd(draft.ChangeId,
                new Entry(subject, draft, WebEncoders.Base64UrlEncode(RandomNumberGenerator.GetBytes(32)),
                    end < now + Lifetime ? end : now + Lifetime));
        }
    }

    internal Entry? Find(Guid changeId, string subject, Guid serverId)
    {
        lock (_sync)
        {
            return _entries.TryGetValue(changeId, out var entry) &&
                entry.Deadline > timeProvider.GetUtcNow() && entry.Draft.ServerId == serverId &&
                string.Equals(entry.Subject, subject, StringComparison.Ordinal) ? entry : null;
        }
    }

    internal NextGameDraft? Consume(string token, string subject, Guid serverId)
    {
        if (token.Length != 43)
        {
            return null;
        }

        lock (_sync)
        {
            var now = timeProvider.GetUtcNow();
            var entry = _entries.Values.FirstOrDefault(item =>
                item.Deadline > now && item.Draft.ServerId == serverId &&
                string.Equals(item.Subject, subject, StringComparison.Ordinal) &&
                string.Equals(item.Token, token, StringComparison.Ordinal));
            if (entry is null)
            {
                return null;
            }

            // Keep the intended state for read-only reconciliation, never the write capability.
            _entries[entry.Draft.ChangeId] = entry with { Token = null, Deadline = now + Lifetime };
            return entry.Draft;
        }
    }
}
