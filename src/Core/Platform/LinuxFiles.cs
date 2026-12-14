using System.ComponentModel;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace EvercoldEs;

internal static class LinuxFiles
{
    // statx has the same layout on every Linux architecture. st_dev and inode together
    // identify a file even when a bind mount gives it a different absolute path.
    [StructLayout(LayoutKind.Explicit, Size = 256)]
    private struct Statx
    {
        [FieldOffset(0)] internal uint Mask;
        [FieldOffset(32)] internal ulong Inode;
        [FieldOffset(136)] internal uint DeviceMajor;
        [FieldOffset(140)] internal uint DeviceMinor;
    }

    [DllImport("libc", EntryPoint = "statx", SetLastError = true)]
    private static extern int GetStat(int dirFd, string path, int flags, uint mask, out Statx stat);

    [DllImport("libc", EntryPoint = "link", SetLastError = true)]
    private static extern int Link(string target, string link);

    [DllImport("libc", EntryPoint = "flock", SetLastError = true)]
    private static extern int Flock(SafeFileHandle fd, int operation);

    internal static (ulong Device, ulong Inode) Identity(string path)
    {
        const int atCurrentDirectory = -100;
        const uint requestInode = 0x100;
        if (GetStat(atCurrentDirectory, path, 0, requestInode, out var stat) != 0)
            throw new IOException($"No se pudo identificar «{path}».", new Win32Exception(Marshal.GetLastPInvokeError()));
        if ((stat.Mask & requestInode) == 0)
            throw new IOException($"El sistema de archivos no permite identificar «{path}».");
        return (((ulong)stat.DeviceMajor << 32) | stat.DeviceMinor, stat.Inode);
    }

    internal static bool TryHardLink(string link, string target) => Link(target, link) == 0;

    internal static void Lock(FileStream stream)
    {
        const int exclusiveNonBlocking = 2 | 4;
        if (Flock(stream.SafeFileHandle, exclusiveNonBlocking) != 0)
            throw new IOException("No se pudo bloquear la copia. Comprueba que admite bloqueos y que no hay otro modificador activo.",
                new Win32Exception(Marshal.GetLastPInvokeError()));
    }

    /// <summary>
    /// Adds references reachable through other mount points of the target's file system and rejects
    /// bind mounts that could redirect writes into another tree.
    /// </summary>
    internal static void InspectMounts(string target, HashSet<string> candidates)
    {
        // A bind mount inside the selected copy could redirect package activation into
        // another tree. A bind mount of the entire copy is safe if its source is separate.
        var (device, _) = Identity(target);
        var mountDevice = $"{device >> 32}:{(uint)device}";
        foreach (var line in File.ReadLines("/proc/self/mountinfo"))
        {
            var fields = line.Split(' ');
            var mount = UnescapeMountPath(fields[4]);
            if (IsBelow(mount, target))
                throw new IOException("La copia contiene un punto de montaje. Elige una copia independiente en un solo sistema de archivos.");
            if (target == mount || IsBelow(target, mount))
            {
                var separator = Array.IndexOf(fields, "-");
                if (fields[separator + 1] == "fuse.portal")
                    throw new IOException("Pega la ruta local completa de la copia en el campo de carpeta.");
                if (UnescapeMountPath(fields[3]).Split('/').Any(PlatformFiles.IsReferenceName))
                    throw new IOException(PlatformFiles.ProtectedMessage);
            }
            if (fields[2] == mountDevice) candidates.Add(Path.Combine(mount, PlatformFiles.ReferenceName));
        }
    }

    private static bool IsBelow(string path, string directory) =>
        directory == "/" ? path.Length > 1 && path[0] == '/' : path.StartsWith(directory + "/", StringComparison.Ordinal);

    private static string UnescapeMountPath(string path) => path.Replace(@"\040", " ").Replace(@"\011", "\t")
        .Replace(@"\012", "\n").Replace(@"\134", @"\");

    internal static void CheckProcesses(string root, IEnumerable<string> clients)
    {
        var paths = clients.Distinct().Select(client => Path.Combine(root, client)).ToArray();
        var names = paths.Select(path => Path.GetFileName(path)).ToHashSet(StringComparer.OrdinalIgnoreCase);
        var identities = paths.Where(File.Exists).Select(Identity).ToHashSet();
        foreach (var proc in Directory.EnumerateDirectories("/proc"))
        {
            if (!int.TryParse(Path.GetFileName(proc), out _)) continue;
            bool running;
            try { running = IsLinuxClient(proc, root, paths, names, identities); }
            catch (IOException) { continue; } // A process may disappear between reads.
            catch (UnauthorizedAccessException) { continue; } // Procfs may hide another user's processes.
            if (running) throw new IOException(PlatformFiles.RunningMessage);
        }
    }

    private static bool IsLinuxClient(string proc, string root, string[] paths, HashSet<string> names,
        HashSet<(ulong, ulong)> identities)
    {
        var comm = File.ReadAllText(Path.Combine(proc, "comm")).TrimEnd();
        var args = File.ReadAllText(Path.Combine(proc, "cmdline")).Split('\0', StringSplitOptions.RemoveEmptyEntries);
        if (args.Length == 0) return false;
        // Wine may change argv[0] to a DOS path. Proton itself can also be the
        // parent waiting for the client and carries the absolute Unix path.
        var executable = Path.GetFileName(args[0].Replace('\\', '/'));
        var isClient = names.Contains(executable) || names.Any(n =>
            comm.Equals(n[..Math.Min(n.Length, 15)], StringComparison.OrdinalIgnoreCase));
        var isWine = comm.StartsWith("wine", StringComparison.OrdinalIgnoreCase) ||
            args.Take(2).Any(arg => Path.GetFileName(arg) == "proton");
        if (!isClient && !isWine) return false;
        if (args.Any(arg => MatchesClientArgument(arg, paths))) return true;
        if (isClient && Directory.ResolveLinkTarget(Path.Combine(proc, "cwd"), true) is { } cwd &&
            (cwd.FullName == root || IsBelow(cwd.FullName, root))) return true;
        return MapsClient(proc, names, identities);
    }

    private static bool MatchesClientArgument(string argument, string[] paths)
    {
        var path = argument.Replace('\\', '/');
        if (path.StartsWith("Z:/", StringComparison.OrdinalIgnoreCase)) path = path[2..];
        return paths.Contains(path, StringComparer.Ordinal);
    }

    private static bool MapsClient(string proc, HashSet<string> names, HashSet<(ulong, ulong)> identities)
    {
        // The native executable backing a Wine process is wine-preloader. Match the PE
        // mapping by device and inode so pressure-vessel's alternative mount paths work.
        foreach (var line in File.ReadLines(Path.Combine(proc, "maps")))
        {
            if (!names.Contains(Path.GetFileName(line))) continue;
            var fields = line.Split(' ', 6, StringSplitOptions.RemoveEmptyEntries);
            if (fields.Length != 6 || !ulong.TryParse(fields[4], out var inode)) continue;
            var device = fields[3].Split(':');
            if (device.Length == 2 && uint.TryParse(device[0], System.Globalization.NumberStyles.HexNumber, null, out var major)
                && uint.TryParse(device[1], System.Globalization.NumberStyles.HexNumber, null, out var minor)
                && identities.Contains((((ulong)major << 32) | minor, inode)))
                return true;
        }
        return false;
    }
}
