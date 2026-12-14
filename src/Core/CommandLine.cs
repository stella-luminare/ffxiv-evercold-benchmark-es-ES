using System.Text;
using System.Text.Json;

namespace EvercoldEs;

/// <summary>
/// Command-line interface shared by both executables. The Linux wizard runs the patcher through it
/// and parses the JSON line written by <c>--validate</c> and <c>--apply</c>.
/// </summary>
internal static class CommandLine
{
    internal static int Run(string program, string[] args)
    {
        try { Console.OutputEncoding = new UTF8Encoding(false); }
        catch (IOException) { } // A Windows GUI process may have no console to configure.
        var usage = $"Uso: {program} [--validate CARPETA | --apply CARPETA | --version]";
        try
        {
            switch (args)
            {
                case ["--version"]:
                    Console.WriteLine(Branding.Version);
                    return 0;
                case ["--banner"]:
                    using (var stdout = Console.OpenStandardOutput())
                    using (var banner = Branding.Banner())
                        banner.CopyTo(stdout);
                    return 0;
                case ["--help" or "-h"]:
                    Console.WriteLine(usage);
                    return 0;
                case ["--validate" or "--apply", var folder]:
                    var installer = new PatchInstaller(PatchCatalog.Load());
                    var state = args[0] == "--apply" ? installer.Apply(folder) : installer.Validate(folder);
                    Console.WriteLine(JsonSerializer.Serialize(new { state = Code(state), message = Message(state) }));
                    return 0;
                default:
                    Console.Error.WriteLine(usage);
                    return 2;
            }
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex.Message);
            return 1;
        }
    }

    private static string Code(PatchState state) => state switch
    {
        PatchState.Ready => "ready",
        PatchState.Outdated => "outdated",
        PatchState.Pending => "pending",
        PatchState.Installed => "installed",
        PatchState.Applied => "applied",
        _ => throw new InvalidDataException("Estado de instalación desconocido.")
    };

    private static string Message(PatchState state) => state switch
    {
        PatchState.Ready => "La copia está lista para aplicar la modificación.",
        PatchState.Outdated => "Hay una actualización disponible para esta copia.",
        PatchState.Pending => "La instalación quedó a medias. Puedes reanudarla.",
        PatchState.Installed => "La copia ya está al día. Español (ES) está disponible.",
        PatchState.Applied => "Modificación aplicada. Español (ES) está disponible.",
        _ => throw new InvalidDataException("Estado de instalación desconocido.")
    };
}
