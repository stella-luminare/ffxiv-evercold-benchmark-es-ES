using System.Text;
using System.Text.Json;

namespace EvercoldEs;

internal enum PatchState { Ready, Outdated, Pending, Installed, Applied }

internal sealed class PatchInstaller(PatchCatalog catalog)
{
    internal const string LauncherFile = "ffxiv-evercold-bench.exe";
    private const string Client = "game/ffxiv_dx11.exe";
    private const string PackBase = "game/sqpack/";

    // Each revision of the native files installs the client and packages under new names, so an
    // update is prepared while the previous revision stays complete. Raise it whenever the client
    // or packages change.
    private const int Revision = 1;
    internal static readonly string SpanishClientSuffix = ClientSuffix(Revision);
    private static readonly string SpanishClient = ClientPath(Revision);
    private static readonly string SpanishPackName = PackName(Revision);
    private static readonly string SpanishPack = "game/" + SpanishPackName;

    // The launcher starts ffxiv_dx11.esNN.exe instead of ffxiv_dx11.exe.
    private static string ClientSuffix(int revision) => $"es{revision:D2}.exe";
    private static string ClientPath(int revision) => "game/ffxiv_dx11." + ClientSuffix(revision);
    // The client stores its package folder name in place of "sqpack", so it must keep six characters.
    private static string PackName(int revision) => $"sqes{revision:D2}";

    // Files the mod keeps in the copy.
    private const string ControlDir = ".evercold-es-ES";
    private const string LauncherBackup = "original-launcher.exe";
    private const string StateFile = "installation.json";
    private const string LockFile = "lock";
    private const string StagedClient = "client.exe";
    private const string StagedPack = "packages";
    private const string StagedBackup = "launcher-copy.exe";

    private const string CommonPackage = "ffxiv/000000.win32";
    private const string TextPackage = "ffxiv/0a0000.win32";
    private const string InterfacePackage = "ffxiv/060000.win32";
    private const string EffectPackage = "ffxiv/080000.win32";
    private static readonly string[] EditedPackages = [CommonPackage, TextPackage, InterfacePackage, EffectPackage];
    private static readonly int[] ClanHeadings = [126011, 126012, 126021, 126022, 126031, 126032,
        126041, 126042, 126051, 126052, 126071, 126072];
    private static readonly string[] GameLabels = ["score", "looptext", "loadingtime", "comma", "feverlow",
        "feverhigh", "spec_1", "spec_2", "spec_3", "spec_4", "spec_5", "spec_6", "spec_7", "spec_8", "spec_9", "spec_11"];

    // Raise it whenever LauncherPatch changes so installed copies rebuild only the launcher.
    private const int LauncherRevision = 1;
    // Written by the launcher on its first start; copies made after running the benchmark carry it.
    private const string LauncherSettings = "ffxivbenchmarklauncher.ini";

    // Serialised as the installation state; installed copies must stay readable, so keep the names.
    private sealed record Plan(Guid Stage, string Launcher, string Native, Dictionary<string, string> Packages,
        int Version = 0, string? PreviousLauncher = null, int LauncherRevision = 0);

    internal PatchState Validate(string folder)
    {
        var root = ProtectTarget(folder);
        return Verify(root, ReadPlan(root));
    }

    internal PatchState Apply(string folder)
    {
        var root = ProtectTarget(folder);
        var control = Resolve(root, ControlDir);
        if (!Directory.Exists(control))
        {
            Verify(root, null);
            Directory.CreateDirectory(control);
            RejectLinks(control);
        }
        using var targetLock = LockTarget(control);
        var plan = ReadPlan(root);
        var state = Verify(root, plan);
        if (state == PatchState.Installed) return state;
        PlatformFiles.CheckProcesses(root, Enumerable.Range(1, Revision).Select(ClientPath).Prepend(Client).Prepend(LauncherFile));
        if (plan is null || plan.Version < Revision)
            plan = Prepare(root, control, plan);
        else if (plan.LauncherRevision < LauncherRevision)
            plan = RebuildLauncher(root, control, plan);
        var stage = Resolve(control, plan.Stage.ToString("N"));
        var pack = Resolve(root, SpanishPack);
        if (!Directory.Exists(pack))
        {
            VerifyPackages(root, Resolve(stage, StagedPack), plan);
            Directory.Move(Resolve(stage, StagedPack), pack);
        }
        VerifyPackages(root, pack, plan);
        var client = Resolve(root, SpanishClient);
        if (!File.Exists(client))
        {
            RequireHash(Resolve(stage, StagedClient), plan.Native);
            File.Move(Resolve(stage, StagedClient), client);
        }
        RequireHash(client, plan.Native);

        var launcher = Resolve(root, LauncherFile);
        var replacement = Resolve(stage, StagedLauncher(plan.Launcher));
        RequireHash(replacement, plan.Launcher);
        RequireHash(launcher, plan.PreviousLauncher ?? catalog.Manifest.Single(x => x.Path == LauncherFile).Sha256);
        // Only the first activation selects Spanish; updates keep the language chosen since then.
        if (plan.PreviousLauncher is null) SelectSpanish(root);
        File.Replace(replacement, launcher, null);
        RequireHash(launcher, plan.Launcher);
        return PatchState.Applied;
    }

    // A copy of a benchmark that already ran keeps the language detected then, usually English (UK).
    // Switch the saved language to Spanish; without saved settings the launcher detects the system.
    private static void SelectSpanish(string root)
    {
        var path = Resolve(root, LauncherSettings);
        if (!File.Exists(path)) return;
        var text = File.ReadAllText(path, Encoding.ASCII);
        var updated = System.Text.RegularExpressions.Regex.Replace(text, @"(?m)^LANGUAGE=[^\r\n]*",
            $"LANGUAGE={LauncherPatch.SpanishIniValue}");
        updated = System.Text.RegularExpressions.Regex.Replace(updated, @"(?m)^REGION=[^\r\n]*",
            $"REGION={LauncherPatch.SpanishIniRegion}");
        if (updated == text) return;
        var temporary = path + ".tmp";
        File.Delete(temporary);
        Write(temporary, Encoding.ASCII.GetBytes(updated));
        File.Replace(temporary, path, null);
    }

    private static FileStream LockTarget(string control)
    {
        var path = Resolve(control, LockFile);
        FileStream stream;
        try { stream = new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
        catch (IOException ex)
        {
            throw new IOException("No se pudo bloquear la copia. Comprueba si hay otro modificador activo.", ex);
        }
        try
        {
            PlatformFiles.Lock(stream);
            return stream;
        }
        catch
        {
            stream.Dispose();
            throw;
        }
    }

    private PatchState Verify(string root, Plan? plan)
    {
        var stock = catalog.Manifest.Single(x => x.Path == LauncherFile);
        var current = PatchCatalog.Hash(Resolve(root, LauncherFile));
        bool installed = plan is not null && current == plan.Launcher;
        if (current != stock.Sha256 && !installed && current != plan?.PreviousLauncher)
            throw new InvalidDataException("La versión del lanzador no coincide con la del manifiesto.");
        if ((plan is null || plan.Version < Revision) &&
            (File.Exists(Resolve(root, SpanishClient)) || Directory.Exists(Resolve(root, SpanishPack))))
            throw new InvalidDataException("Ya existen archivos en las rutas reservadas para el español.");

        foreach (var file in catalog.Manifest)
        {
            var path = file.Path == LauncherFile && current != stock.Sha256
                ? Resolve(root, $"{ControlDir}/{LauncherBackup}") : Resolve(root, file.Path);
            if (!File.Exists(path) || new FileInfo(path).Length != long.Parse(file.Size, System.Globalization.CultureInfo.InvariantCulture))
                throw new InvalidDataException($"Falta un archivo o su tamaño es distinto: {file.Path}.");
            RequireHash(path, file.Sha256);
        }
        if (plan is null) return PatchState.Ready;
        var clientPath = Resolve(root, ClientPath(plan.Version));
        var packPath = Resolve(root, "game/" + PackName(plan.Version));
        if (File.Exists(clientPath)) RequireHash(clientPath, plan.Native);
        if (Directory.Exists(packPath)) VerifyPackages(root, packPath, plan);
        if (plan.Version < Revision) return PatchState.Outdated;
        if (!installed) return PatchState.Pending;
        if (!File.Exists(Resolve(root, SpanishClient)) || !Directory.Exists(Resolve(root, SpanishPack)))
            throw new InvalidDataException("Faltan archivos de una instalación española activa.");
        return plan.LauncherRevision < LauncherRevision ? PatchState.Outdated : PatchState.Installed;
    }

    private static string StagedLauncher(string hash) => $"launcher-{hash}.exe";

    private string StageLauncher(string control, string stage)
    {
        var backup = Resolve(control, LauncherBackup);
        RequireHash(backup, catalog.Manifest.Single(x => x.Path == LauncherFile).Sha256);
        var temporary = Resolve(stage, Guid.NewGuid().ToString("N") + ".tmp");
        LauncherPatch.Build(backup, temporary, catalog.Launcher);
        using (var stream = new FileStream(temporary, FileMode.Open, FileAccess.Write, FileShare.None))
            stream.Flush(true);
        var hash = PatchCatalog.Hash(temporary);
        var final = Resolve(stage, StagedLauncher(hash));
        if (File.Exists(final))
        {
            RequireHash(final, hash);
            File.Delete(temporary);
        }
        else File.Move(temporary, final);
        return hash;
    }

    private Plan RebuildLauncher(string root, string control, Plan previous)
    {
        // Staged packages may belong to an interrupted installation.
        // Keep the installation state pointing at the previous launcher until the new one is verified.
        var stage = Resolve(control, previous.Stage.ToString("N"));
        Directory.CreateDirectory(stage);
        var plan = previous with
        {
            Launcher = StageLauncher(control, stage), LauncherRevision = LauncherRevision,
            PreviousLauncher = PatchCatalog.Hash(Resolve(root, LauncherFile))
        };
        SavePlan(control, stage, plan, true);
        return plan;
    }

    private Plan Prepare(string root, string control, Plan? previous)
    {
        var stageId = Guid.NewGuid();
        var stage = Resolve(control, stageId.ToString("N"));
        Directory.CreateDirectory(stage);
        var backup = Resolve(control, LauncherBackup);
        if (!File.Exists(backup))
        {
            var temp = Resolve(stage, StagedBackup);
            Copy(Resolve(root, LauncherFile), temp);
            File.Move(temp, backup);
        }
        var launcherHash = StageLauncher(control, stage);

        var localizedClient = Resolve(stage, StagedClient);
        PrepareClient(Resolve(root, Client), localizedClient);
        var pack = Resolve(stage, StagedPack);
        var modified = new Dictionary<string, string>();
        foreach (var file in catalog.Manifest.Where(x => x.Path.StartsWith(PackBase, StringComparison.Ordinal)))
        {
            var name = file.Path[PackBase.Length..];
            var target = Resolve(pack, name);
            Directory.CreateDirectory(Path.GetDirectoryName(target)!);
            if (EditedPackages.Any(p => name == p + ".index2" || name == p + ".dat0"))
            {
                Copy(Resolve(root, file.Path), target);
                modified.Add(name, "");
            }
            else if (!PlatformFiles.TryHardLink(target, Resolve(root, file.Path)))
                Copy(Resolve(root, file.Path), target);
        }

        var text = Resolve(pack, TextPackage);
        using (var sheets = new SqPack(text))
        {
            foreach (var (name, cells) in catalog.Native) sheets.ApplySheet(name, cells);
            sheets.Save(text);
        }
        var common = Resolve(pack, CommonPackage);
        using (var images = new SqPack(common))
        {
            foreach (var asset in GameLabels)
                images.ApplyTexture($"GameLabels.{asset}.png", lang => $"common/bench/ingame/{lang}/-lb{asset}.tex");
            images.Save(common);
        }
        var ui = Resolve(pack, InterfacePackage);
        using (var headings = new SqPack(ui))
        {
            foreach (var id in ClanHeadings)
                headings.ApplyTexture($"ClanHeadings.{id}.png", lang => $"ui/icon/126000/{lang}/{id}_hr1.tex",
                    fixedWidth: true);
            headings.Save(ui);
        }
        var effects = Resolve(pack, EffectPackage);
        using (var ratings = new SqPack(effects))
        {
            // The final rating caption; 0 is the lowest rating. Chinese and Korean use their own names.
            for (int n = 0; n < 8; n++)
                ratings.ApplyEffectTexture($"Ratings.{n}.png", new[] { "en", "ja", "de", "fr" }
                    .Select(lang => $"vfx/benchmark/texture/{lang}{n}.atex")
                    .Concat(new[] { "chs", "ko" }.Select(lang => $"vfx/benchmark/texture/{lang}{n}r.atex")));
            ratings.Save(effects);
        }
        foreach (var name in modified.Keys.ToArray()) modified[name] = PatchCatalog.Hash(Resolve(pack, name));
        var plan = new Plan(stageId, launcherHash, PatchCatalog.Hash(localizedClient), modified,
            Revision, previous is null ? null : PatchCatalog.Hash(Resolve(root, LauncherFile)), LauncherRevision);
        SavePlan(control, stage, plan, previous is not null);
        return plan;
    }

    private static void SavePlan(string control, string stage, Plan plan, bool replace)
    {
        var tempPlan = Resolve(stage, Guid.NewGuid().ToString("N") + ".json");
        Write(tempPlan, JsonSerializer.SerializeToUtf8Bytes(plan));
        if (replace) File.Replace(tempPlan, Resolve(control, StateFile), null);
        else File.Move(tempPlan, Resolve(control, StateFile));
    }

    private void VerifyPackages(string root, string pack, Plan plan)
    {
        foreach (var file in catalog.Manifest.Where(x => x.Path.StartsWith(PackBase, StringComparison.Ordinal)))
        {
            var name = file.Path[PackBase.Length..];
            var path = Resolve(pack, name);
            if (plan.Packages.TryGetValue(name, out string? hash))
                RequireHash(path, hash);
            else if (PlatformFiles.Identity(path) != PlatformFiles.Identity(Resolve(root, file.Path)))
                RequireHash(path, file.Sha256);
        }
    }

    private static void PrepareClient(string source, string target)
    {
        var bytes = File.ReadAllBytes(source);
        foreach (var (offset, encoding) in new[]
        {
            (0x21ee971, Encoding.ASCII), (0x2281560, Encoding.Unicode),
            (0x228a774, Encoding.Unicode), (0x228a78a, Encoding.Unicode)
        })
        {
            var original = encoding.GetBytes("sqpack");
            if (!bytes.AsSpan(offset, original.Length).SequenceEqual(original))
                throw new InvalidDataException("No coincide la ruta de paquetes del cliente.");
            encoding.GetBytes(SpanishPackName).CopyTo(bytes, offset);
        }
        const int titleOffset = 0x21da0f0;
        var originalTitle = Encoding.Unicode.GetBytes("FINAL FANTASY XIV: Evercold Benchmark\0");
        var title = bytes.AsSpan(titleOffset, originalTitle.Length);
        if (!title.SequenceEqual(originalTitle))
            throw new InvalidDataException("No coincide el título de la ventana del cliente.");
        title.Clear();
        Encoding.Unicode.GetBytes("FFXIV: Evercold · Rendimiento".AsSpan(), title);
        // The client also reads LANGUAGE from ffxivbenchmarklauncher.ini, which holds 7 for Spanish.
        // It knows no effect for that value and skips the final rating, so rename the key it looks up:
        // without it, the client keeps SYS.Language=1 from its arguments.
        const int languageKeyOffset = 0x22800c8;
        var languageKey = bytes.AsSpan(languageKeyOffset, 16);
        if (!languageKey.SequenceEqual(Encoding.Unicode.GetBytes("LANGUAGE")))
            throw new InvalidDataException("No coincide la clave de idioma del cliente.");
        Encoding.Unicode.GetBytes("LANGUAGX").CopyTo(languageKey);
        Write(target, bytes);
    }

    private static Plan? ReadPlan(string root)
    {
        var path = Resolve(root, $"{ControlDir}/{StateFile}");
        if (!File.Exists(path)) return null;
        using var stream = File.OpenRead(path);
        var plan = JsonSerializer.Deserialize<Plan>(stream) ?? throw new InvalidDataException("El estado de la instalación está vacío.");
        if (plan.Version is < 1 or > Revision || plan.LauncherRevision is < 1 or > LauncherRevision)
            throw new InvalidDataException("El estado de la instalación pertenece a otra versión del modificador.");
        return plan;
    }

    private string ProtectTarget(string folder)
    {
        if (!Path.IsPathFullyQualified(folder) || folder.StartsWith(@"\\", StringComparison.Ordinal))
            throw new IOException("Selecciona una carpeta local con una ruta completa.");
        var root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(folder));
        if (!Directory.Exists(root)) throw new DirectoryNotFoundException("No existe la carpeta seleccionada.");
        RejectLinks(root);
        PlatformFiles.ProtectTarget(root, catalog.Manifest);
        return root;
    }

    private static string Resolve(string root, string relative)
    {
        var normalized = relative.Replace('\\', '/');
        if (Path.IsPathRooted(normalized) || normalized.Split('/').Any(x => x is "" or ".." or "." || x.Contains(':')))
            throw new InvalidDataException("Ruta de archivo no admitida.");
        var full = Path.Combine(root, normalized.Replace('/', Path.DirectorySeparatorChar));
        RejectLinks(full);
        return full;
    }

    private static void RejectLinks(string path)
    {
        for (string? item = path; item is not null; item = Path.GetDirectoryName(item))
        {
            try
            {
                if ((File.GetAttributes(item) & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("La carpeta o uno de sus archivos pasa por un enlace o punto de montaje.");
            }
            catch (FileNotFoundException) { }
            catch (DirectoryNotFoundException) { }
        }
    }

    private static void RequireHash(string path, string expected)
    {
        if (!File.Exists(path) || !PatchCatalog.Hash(path).Equals(expected, StringComparison.OrdinalIgnoreCase))
            throw new InvalidDataException($"Huella distinta o archivo ausente: {Path.GetFileName(path)}.");
    }

    private static void Copy(string input, string output)
    {
        using var source = File.OpenRead(input);
        using var target = new FileStream(output, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        source.CopyTo(target);
        target.Flush(true);
    }

    private static void Write(string path, byte[] bytes)
    {
        using var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        stream.Write(bytes);
        stream.Flush(true);
    }
}
