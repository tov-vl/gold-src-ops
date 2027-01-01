using GoldSrcOps.Domain.Servers;

namespace GoldSrcOps.UnitTests.Servers;

public sealed class NextGameTests
{
    private static readonly DateTimeOffset Start = new(2027, 1, 9, 21, 0, 0, TimeSpan.Zero);

    [Fact]
    public void Start_must_be_a_future_UTC_minute_within_one_week()
    {
        var game = new NextGame(Guid.NewGuid());
        var now = Start.AddDays(-7);
        foreach (var invalid in new[] { now, now.AddMinutes(-1), now.AddTicks(1), Start.AddMinutes(1), Start.ToOffset(TimeSpan.FromHours(3)) })
        {
            Assert.Equal(NextGameResult.Invalid, game.Change(0, Guid.NewGuid(), invalid, now));
        }

        Assert.Equal(NextGameResult.Invalid, game.Change(0, Guid.Empty, Start, now));
        Assert.Equal(NextGameResult.Invalid, game.Change(-1, Guid.NewGuid(), Start, now));
        Assert.Equal(NextGameResult.Conflict, game.Change(0, Guid.NewGuid(), start: null, now));
        Assert.Equal(0, game.Revision);
        Assert.Equal(NextGameResult.Saved, game.Change(0, Guid.NewGuid(), Start, now));
        Assert.True(NextGame.IsVisible(Start, now));
        Assert.True(NextGame.IsVisible(Start, Start));
        Assert.True(NextGame.IsVisible(Start, Start.AddMinutes(30).AddTicks(-1)));
        Assert.False(NextGame.IsVisible(Start, Start.AddMinutes(30)));
    }

    [Fact]
    public void Old_publication_and_cancellation_cannot_replace_the_next_game()
    {
        var game = new NextGame(Guid.NewGuid());
        var publish = Guid.NewGuid();
        var cancel = Guid.NewGuid();
        var now = Start.AddMinutes(-20);
        Assert.Equal(NextGameResult.Saved, game.Change(0, publish, Start, now));
        Assert.Equal(NextGameResult.Conflict, game.Change(1, Guid.NewGuid(), Start.AddMinutes(1), now));
        Assert.Equal(NextGameResult.Conflict, game.Change(1, publish, start: null, now));
        Assert.Equal(NextGameResult.Saved, game.Change(1, cancel, start: null, now));
        Assert.Null(game.StartsAtUtc);
        Assert.Equal(2, game.Revision);
        Assert.Equal(cancel, game.LastChangeId);
        Assert.Equal(NextGameResult.Conflict, game.Change(0, publish, Start, now));
        Assert.Equal(NextGameResult.Saved, game.Change(2, Guid.NewGuid(), Start.AddHours(1), now));
        Assert.Equal(NextGameResult.Conflict, game.Change(1, cancel, start: null, now));
        Assert.Equal(3, game.Revision);
        Assert.Equal(Start.AddHours(1), game.StartsAtUtc);
    }

    [Fact]
    public void Expiry_allows_a_new_game_without_a_worker_or_a_revision_bump()
    {
        var game = new NextGame(Guid.NewGuid());
        var end = Start.AddMinutes(30);
        Assert.Equal(NextGameResult.Saved, game.Change(0, Guid.NewGuid(), Start, Start.AddMinutes(-1)));
        Assert.Equal(NextGameResult.Conflict, game.Change(1, Guid.NewGuid(), end.AddMinutes(1), end.AddTicks(-1)));
        Assert.Equal(NextGameResult.Conflict, game.Change(1, Guid.NewGuid(), start: null, end));
        Assert.Equal(NextGameResult.Saved, game.Change(1, Guid.NewGuid(), end.AddMinutes(1), end));
        Assert.Equal(2, game.Revision);
    }
}
