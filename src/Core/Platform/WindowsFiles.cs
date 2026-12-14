using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;
using Microsoft.Win32.SafeHandles;

namespace EvercoldEs;

internal static class WindowsFiles
{
    internal static (ulong, ulong) Identity(string path)
    {
        const uint shareAll = 7, openExisting = 3, backupSemantics = 0x02000000;
        using var file = CreateFile(path, 0, shareAll, IntPtr.Zero, openExisting, backupSemantics, IntPtr.Zero);
        if (file.IsInvalid || !GetFileInformationByHandle(file, out var info))
            throw new Win32Exception(Marshal.GetLastWin32Error(), $"No se pudo verificar la ruta {path}.");
        return (info.VolumeSerial, ((ulong)info.IdHigh << 32) | info.IdLow);
    }

    internal static bool TryHardLink(string link, string target) => CreateHardLink(link, target, IntPtr.Zero);

    internal static void CheckProcesses(string root, IEnumerable<string> executables)
    {
        foreach (var executable in executables)
        {
            foreach (var process in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(executable)))
            {
                using (process)
                {
                    string? path;
                    try { path = process.MainModule?.FileName; }
                    catch (InvalidOperationException) { continue; } // The process has already exited.
                    catch (Win32Exception) { throw new IOException(PlatformFiles.RunningMessage); }
                    if (path?.StartsWith(root + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) == true)
                        throw new IOException(PlatformFiles.RunningMessage);
                }
            }
        }
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct BY_HANDLE_FILE_INFORMATION
    {
        internal uint Attributes, CreatedLow, CreatedHigh, AccessedLow, AccessedHigh, WrittenLow, WrittenHigh;
        internal uint VolumeSerial, SizeHigh, SizeLow, Links, IdHigh, IdLow;
    }

    [DllImport("kernel32.dll", EntryPoint = "CreateFileW", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern SafeFileHandle CreateFile(string path, uint access, uint share, IntPtr security,
        uint disposition, uint flags, IntPtr template);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetFileInformationByHandle(SafeFileHandle file, out BY_HANDLE_FILE_INFORMATION info);

    [DllImport("kernel32.dll", EntryPoint = "CreateHardLinkW", CharSet = CharSet.Unicode)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool CreateHardLink(string link, string target, IntPtr reserved);
}
