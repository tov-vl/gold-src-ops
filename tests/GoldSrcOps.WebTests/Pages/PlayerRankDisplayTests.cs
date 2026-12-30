using AwesomeAssertions;
using GoldSrcOps.Web.Localization;

namespace GoldSrcOps.WebTests.Pages;

public sealed class PlayerRankDisplayTests
{
    [Theory]
    [InlineData(0, 0, "До Бойца осталось 25", "25 to Fighter")]
    [InlineData(0, 24, "До Бойца осталось 1", "1 to Fighter")]
    [InlineData(1, 25, "До Ветерана осталось 75", "75 to Veteran")]
    [InlineData(1, 37, "До Ветерана осталось 63", "63 to Veteran")]
    [InlineData(1, 99, "До Ветерана осталось 1", "1 to Veteran")]
    [InlineData(2, 100, "До Элиты осталось 150", "150 to Elite")]
    [InlineData(2, 249, "До Элиты осталось 1", "1 to Elite")]
    [InlineData(3, 250, "До Легенды осталось 250", "250 to Legend")]
    [InlineData(3, 499, "До Легенды осталось 1", "1 to Legend")]
    [InlineData(4, 500, "Высший ранг", "Highest rank")]
    [InlineData(4, int.MaxValue, "Высший ранг", "Highest rank")]
    public void Progress_preserves_rank_boundaries_in_both_languages(int rank, int kills, string russian, string english)
    {
        PlayerRankDisplay.Progress(PublicPageText.For("ru"), rank, kills).Should().Be(russian);
        PlayerRankDisplay.Progress(PublicPageText.For("en"), rank, kills).Should().Be(english);
    }

    [Theory]
    [InlineData(-1, 0)]
    [InlineData(5, 500)]
    [InlineData(0, -1)]
    [InlineData(0, 25)]
    [InlineData(1, 24)]
    [InlineData(1, int.MaxValue)]
    [InlineData(4, 499)]
    public void Unknown_or_inconsistent_snapshot_never_invents_progress(int rank, int kills)
    {
        PlayerRankDisplay.Progress(PublicPageText.For("ru"), rank, kills).Should().BeNull();
    }
}
