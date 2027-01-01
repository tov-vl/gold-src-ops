using GoldSrcOps.Domain.Servers;

namespace GoldSrcOps.Application.Servers;

public sealed record NextGameWrite(NextGameResult Result, NextGameSnapshot? Saved = null);
