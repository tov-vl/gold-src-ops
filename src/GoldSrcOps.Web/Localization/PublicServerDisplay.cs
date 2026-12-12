namespace GoldSrcOps.Web.Localization;

internal static class PublicServerDisplay
{
    public static string Name(string name) =>
        string.Equals(name, "GoldSrcOps Public CS 1.6", StringComparison.Ordinal) ? "GoldSrcOps Fast Re-entry" : name;
}
