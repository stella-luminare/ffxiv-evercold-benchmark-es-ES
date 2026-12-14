using System.ComponentModel;
using System.Runtime.InteropServices;

namespace EvercoldEs;

internal static class Program
{
    private static int Main(string[] args)
    {
        if (args.Length > 0) return CommandLine.Run("modificador-evercold-benchmark", args);
        try
        {
            OpenWizard();
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex.Message);
            return 1;
        }
    }

    private static void OpenWizard()
    {
        string ui = Path.Combine(AppContext.BaseDirectory, "ui.py");
        if (!File.Exists(ui)) throw new FileNotFoundException("Falta ui.py. Extrae el paquete completo del modificador.");
        // Use the distribution interpreter that owns the PyGObject and GTK packages.
        const string python = "/usr/bin/python3";
        string patcher = Environment.ProcessPath ?? throw new IOException("No se encuentra el ejecutable del modificador.");
        // Replace this process so an idle wizard does not retain a second .NET runtime.
        Exec(python, [python, ui, patcher, Branding.Version, null]);
        throw new IOException($"No se ha podido abrir el asistente con {python}: {new Win32Exception(Marshal.GetLastPInvokeError()).Message}");
    }

    [DllImport("libc", EntryPoint = "execv", SetLastError = true)]
    private static extern int Exec(string path,
        [MarshalAs(UnmanagedType.LPArray, ArraySubType = UnmanagedType.LPStr)] string?[] argv);
}
