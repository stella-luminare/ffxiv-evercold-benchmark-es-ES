namespace EvercoldEs;

/// <summary>
/// File system operations whose implementation depends on the operating system. The checks that
/// protect the reference installation are shared; Windows and Linux only supply the primitives.
/// </summary>
internal static class PlatformFiles
{
    // The untouched benchmark keeps the folder name of the official archive. Copies must be renamed.
    internal const string ReferenceName = "ffxiv-evercold-bench";
    internal const string ProtectedMessage = "La carpeta original está protegida. Elige una copia independiente.";
    internal const string RunningMessage = "Cierra la prueba y el editor antes de aplicar la modificación.";

    /// <summary>Volume and file identifiers; equal values mean the same directory or file.</summary>
    internal static (ulong Device, ulong File) Identity(string path) =>
        OperatingSystem.IsWindows() ? WindowsFiles.Identity(path) : LinuxFiles.Identity(path);

    internal static bool TryHardLink(string link, string target) =>
        OperatingSystem.IsWindows() ? WindowsFiles.TryHardLink(link, target) : LinuxFiles.TryHardLink(link, target);

    /// <summary>On Windows FileShare.None already excludes other patchers; Linux needs an advisory lock.</summary>
    internal static void Lock(FileStream stream)
    {
        if (!OperatingSystem.IsWindows()) LinuxFiles.Lock(stream);
    }

    internal static void CheckProcesses(string root, IEnumerable<string> executables)
    {
        if (OperatingSystem.IsWindows()) WindowsFiles.CheckProcesses(root, executables);
        else LinuxFiles.CheckProcesses(root, executables);
    }

    /// <summary>
    /// Rejects the reference installation, any alias that resolves to it and copies that share files with it
    /// through hard links. A reference is any folder named <see cref="ReferenceName"/> next to the target
    /// or one of its ancestors.
    /// </summary>
    internal static void ProtectTarget(string target, ManifestEntry[] manifest)
    {
        var ancestors = new HashSet<(ulong, ulong)>();
        var candidates = new HashSet<string>(OperatingSystem.IsWindows() ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal);
        for (var dir = new DirectoryInfo(target); dir != null; dir = dir.Parent)
        {
            if (IsReferenceName(dir.Name)) throw new IOException(ProtectedMessage);
            ancestors.Add(Identity(dir.FullName));
            candidates.Add(Path.Combine(dir.FullName, ReferenceName));
        }
        if (!OperatingSystem.IsWindows()) LinuxFiles.InspectMounts(target, candidates);

        foreach (var reference in candidates.Where(Directory.Exists))
        {
            if (ancestors.Contains(Identity(reference))) throw new IOException(ProtectedMessage);
            foreach (var entry in manifest)
            {
                var original = Path.Combine(reference, entry.Path);
                var copy = Path.Combine(target, entry.Path);
                if (!File.Exists(original) || !File.Exists(copy)) continue;
                if ((File.GetAttributes(copy) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("Un archivo de la copia es un enlace. Elige una copia independiente.");
                if (Identity(original) == Identity(copy))
                    throw new IOException($"La copia comparte «{entry.Path}» con el original. Haz una copia independiente sin enlaces duros.");
            }
        }
    }

    internal static bool IsReferenceName(string name) =>
        string.Equals(name, ReferenceName, StringComparison.OrdinalIgnoreCase);
}
