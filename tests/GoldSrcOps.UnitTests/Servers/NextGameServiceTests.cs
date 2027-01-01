using GoldSrcOps.Application.Common;
using GoldSrcOps.Application.Servers;
using Microsoft.Extensions.Logging.Abstractions;
using Moq;
using Npgsql;

namespace GoldSrcOps.UnitTests.Servers;

public sealed class NextGameServiceTests
{
    [Fact]
    public async Task Transient_database_errors_wrapped_by_EF_hide_only_the_optional_time()
    {
        var serverId = Guid.NewGuid();
        var repository = new Mock<INextGameRepository>(MockBehavior.Strict);
        var service = new NextGameService(repository.Object, Mock.Of<IClock>(), NullLogger<NextGameService>.Instance);
        var failure = new PostgresException("Lock timeout", "ERROR", "ERROR", PostgresErrorCodes.LockNotAvailable);
        repository.SetupSequence(store => store.ReadStartAsync(serverId, It.IsAny<CancellationToken>()))
            .ThrowsAsync(new InvalidOperationException("Transient failure", failure))
            .ThrowsAsync(new InvalidOperationException("Unexpected application error"));

        Assert.Null(await service.ReadPublicStartAsync(serverId, CancellationToken.None));
        await Assert.ThrowsAsync<InvalidOperationException>(() => service.ReadPublicStartAsync(serverId, CancellationToken.None));
    }

    [Fact]
    public async Task Optional_failure_is_isolated_but_a_cancelled_parent_request_is_not_swallowed()
    {
        var serverId = Guid.NewGuid();
        var repository = new Mock<INextGameRepository>(MockBehavior.Strict);
        var service = new NextGameService(repository.Object, Mock.Of<IClock>(), NullLogger<NextGameService>.Instance);
        repository.SetupSequence(store => store.ReadStartAsync(serverId, It.IsAny<CancellationToken>()))
            .ThrowsAsync(new TimeoutException())
            .ThrowsAsync(new TimeoutException());
        Assert.Null(await service.ReadPublicStartAsync(serverId, CancellationToken.None));
        using var request = new CancellationTokenSource();
        await request.CancelAsync();
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => service.ReadPublicStartAsync(serverId, request.Token));
        repository.Verify(store => store.ReadStartAsync(serverId, It.IsAny<CancellationToken>()), Times.AtMost(2));
        repository.VerifyNoOtherCalls();
    }
}
