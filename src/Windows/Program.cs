namespace EvercoldEs;

internal static class Program
{
    [STAThread]
    private static int Main(string[] args)
    {
        if (args.Length > 0) return CommandLine.Run("modificador-evercold-benchmark-win-x64.exe", args);

        // One wizard per session: a second launch exits quietly.
        using var instance = new Mutex(true, @"Local\EvercoldEs.Patcher.50d69eff", out bool first);
        if (!first) return 0;
        try
        {
            ApplicationConfiguration.Initialize();
            Application.Run(new WizardForm());
            return 0;
        }
        finally { instance.ReleaseMutex(); }
    }
}
