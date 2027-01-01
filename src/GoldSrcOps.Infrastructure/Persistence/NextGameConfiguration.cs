using GoldSrcOps.Domain.Servers;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Metadata.Builders;

namespace GoldSrcOps.Infrastructure.Persistence;

internal sealed class NextGameConfiguration : IEntityTypeConfiguration<NextGame>
{
    public void Configure(EntityTypeBuilder<NextGame> builder)
    {
        builder.ToTable("server_next_games", table =>
            table.HasCheckConstraint("ck_server_next_games_revision", "revision > 0"));
        builder.HasKey(game => game.ServerId).HasName(EfNextGameRepository.PrimaryKey);
        builder.Property(game => game.ServerId).HasColumnName("server_id").ValueGeneratedNever();
        builder.Property(game => game.StartsAtUtc).HasColumnName("starts_at_utc");
        builder.Property(game => game.Revision).HasColumnName("revision").IsConcurrencyToken();
        builder.Property(game => game.LastChangeId).HasColumnName("last_change_id");
        builder.HasOne<Server>().WithOne().HasForeignKey<NextGame>(game => game.ServerId)
            .OnDelete(DeleteBehavior.Restrict);
    }
}
