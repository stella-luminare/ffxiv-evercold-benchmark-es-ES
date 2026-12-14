using System.Reflection;

namespace EvercoldEs;

/// <summary>Identity shown by both wizards: the patcher version, credits and the header artwork.</summary>
internal static class Branding
{
    // src/Linux/ui.py shows the same title and credits; keep both in step.
    internal const string Title = "Modificador es-ES - FFXIV Evercold Benchmark";
    internal const string Author = "Stella Luminare";
    internal const string SupportText = "Apoya mi trabajo en Buy Me a Coffee";
    internal const string SupportUrl = "https://buymeacoffee.com/stellaluminare";

    internal static string Version { get; } =
        typeof(Branding).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion ?? "dev";

    internal static Stream Banner() =>
        typeof(Branding).Assembly.GetManifestResourceStream("Banner")
        ?? throw new InvalidDataException("Falta la imagen de cabecera del asistente.");
}
