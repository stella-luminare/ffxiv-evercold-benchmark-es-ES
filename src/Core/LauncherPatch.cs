using System.Resources;
using System.Text;
using Mono.Cecil;
using Mono.Cecil.Cil;

namespace EvercoldEs;

internal static class LauncherPatch
{
    private const int SpanishLanguage = 6;
    private const int SpanishRegion = 7;
    // Values the launcher stores in ffxivbenchmarklauncher.ini for Español (ES).
    internal const int SpanishIniValue = 7;
    internal const int SpanishIniRegion = 3;
    private const int SpanishLabelId = 442;
    private const string SpanishName = "Español (ES)";
    private const string AgreementResource = "FFXIV_Benchmark_EULA_ES";

    internal static void Build(string source, string target, LauncherLabel[] labels)
    {
        using var resolver = new DefaultAssemblyResolver();
        using var module = ModuleDefinition.ReadModule(source, new ReaderParameters
        {
            AssemblyResolver = resolver,
            MetadataResolver = new LauncherMetadataResolver(resolver)
        });
        TypeDefinition FindType(string name) => module.Types.Single(t => t.Name == name);
        var ini = FindType("BenchmarkIniFile");
        var model = FindType("BenchmarkLanucher_Model");
        var viewModel = FindType("BenchmarkLanucher_ViewModel");
        var initStringTable = FindMethod(FindType("StringTable"), "InitializeStringTable", 1);
        var getPexString = FindMethod(FindType("PexStringTable"), "GetString", 1);
        var resources = FindType("Resources");

        var spanishTable = AddSpanishStringTable(module, labels);
        AddImages(module);

        AddEnumConstant(FindType("AppLanguage"), "SPANISH", SpanishLanguage);
        AddEnumConstant(FindType("RegionWithLanguage"), "EUROPE_SPANISH", SpanishRegion);
        AddEnumConstant(FindType("StringTableID"), "B_STW_LANGUAGESELECT_ES", SpanishLabelId);

        var spanishPex = new VariableDefinition(new ArrayType(module.TypeSystem.Byte));
        initStringTable.Body.Variables.Add(spanishPex);
        var getObject = (MethodReference)FindMethod(resources, "get_StringTableUS", 0).Body.Instructions
            .Single(i => i.Operand is MethodReference m && m.Name == "GetObject").Operand;
        var loadPex = FindMethod(FindType("StringTable"), "LoadStringTableFromRes", 1);
        InsertIfEquals(initStringTable, I(OpCodes.Ldarg_1), SpanishLanguage,
            I(OpCodes.Call, FindMethod(resources, "get_ResourceManager", 0)),
            I(OpCodes.Ldstr, spanishTable), I(OpCodes.Ldnull), I(OpCodes.Callvirt, getObject),
            I(OpCodes.Castclass, spanishPex.VariableType), I(OpCodes.Stloc, spanishPex),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldloca, spanishPex), I(OpCodes.Call, loadPex), I(OpCodes.Ret));
        InsertIfEquals(getPexString, I(OpCodes.Ldarg_1), SpanishLabelId, I(OpCodes.Ldstr, SpanishName), I(OpCodes.Ret));

        var getLanguage = FindMethod(model, "get_Language", 0);
        var getRegion = FindMethod(model, "GetRegionWithLanguage", 0);
        var first = getRegion.Body.Instructions[0];
        InsertBefore(getRegion, first, I(OpCodes.Ldarg_0), I(OpCodes.Call, getLanguage),
            I(OpCodes.Ldc_I4, SpanishLanguage), I(OpCodes.Bne_Un, first), I(OpCodes.Ldc_I4, SpanishRegion), I(OpCodes.Ret));
        InsertIfEquals(FindMethod(model, "GetLanguageDirName", 1), I(OpCodes.Ldarg_0), SpanishLanguage,
            I(OpCodes.Ldstr, "es"), I(OpCodes.Ret));
        InsertIfEquals(FindMethod(model, "SetRegionWithLanguage", 1), I(OpCodes.Ldarg_1), SpanishRegion,
            I(OpCodes.Ldarg_0), I(OpCodes.Ldc_I4_3), I(OpCodes.Call, FindMethod(model, "set_Region", 1)),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldc_I4, SpanishLanguage), I(OpCodes.Call, FindMethod(model, "set_Language", 1)),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldc_I4_M1), I(OpCodes.Call, FindMethod(model, "ChangeStringTableLanguage", 1)),
            I(OpCodes.Pop), I(OpCodes.Ldarg_0), I(OpCodes.Call, FindMethod(model, "Save_RegionLanguage", 0)), I(OpCodes.Ret));

        DetectSpanishSystem(module, model);

        var iniStaticCtor = FindMethod(ini, ".cctor", 0);
        var languageMap = ini.Fields.Single(f => f.Name == "_languageValues");
        var storeMap = iniStaticCtor.Body.Instructions.Single(i => i.OpCode == OpCodes.Stsfld && i.Operand == languageMap);
        var add = (MethodReference)storeMap.Previous.Operand;
        InsertBefore(iniStaticCtor, storeMap, I(OpCodes.Dup), I(OpCodes.Ldc_I4, SpanishLanguage), I(OpCodes.Ldc_I4, SpanishIniValue),
            I(OpCodes.Callvirt, add));

        var ctor = viewModel.Methods.Single(m => m.IsConstructor && !m.IsStatic);
        var select = ctor.Body.Instructions.Single(i => i.OpCode == OpCodes.Stfld &&
            i.Operand is FieldReference f && f.Name == "LanguageSelectListStringID");
        var size = select;
        while (size.OpCode != OpCodes.Newarr) size = size.Previous;
        if (size.Previous.OpCode != OpCodes.Ldc_I4_7) throw new InvalidDataException("Selector inesperado.");
        size.Previous.OpCode = OpCodes.Ldc_I4_8;
        InsertBefore(ctor, select, I(OpCodes.Dup), I(OpCodes.Ldc_I4_7), I(OpCodes.Ldc_I4, SpanishLabelId), I(OpCodes.Stelem_I4));

        var regionForLinks = new MethodDefinition("RegionForLinks", MethodAttributes.Assembly | MethodAttributes.Static,
            module.TypeSystem.Int32);
        regionForLinks.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));
        viewModel.Methods.Add(regionForLinks);
        var returnOriginal = I(OpCodes.Ldarg_0);
        foreach (var item in new[] { I(OpCodes.Ldarg_0), I(OpCodes.Ldc_I4, SpanishRegion), I(OpCodes.Bne_Un, returnOriginal),
                     I(OpCodes.Ldc_I4_2), I(OpCodes.Ret), returnOriginal, I(OpCodes.Ret) })
            regionForLinks.Body.Instructions.Add(item);

        foreach (var method in viewModel.Methods.Where(m => m.HasBody && m.Name != "InitializeOnOpenMainWindow")
                     .Concat(FindType("ScoreReportMaker").Methods.Where(m => m.HasBody))
                     .Concat(FindType("MainWindow").Methods.Where(m => m.HasBody)))
        {
            var calls = method.Body.Instructions.Where(i => i.Operand == getRegion).ToArray();
            foreach (var call in calls)
                method.Body.GetILProcessor().InsertAfter(call, I(OpCodes.Call, regionForLinks));
        }

        var eula = FindMethod(FindType("EURA_Dialog"), "SetEURA_Text", 1);
        var getString = (MethodReference)FindMethod(resources, "get_FFXIV_Benchmark_EULA_EN_GB_", 0).Body.Instructions
            .Single(i => i.Operand is MethodReference m && m.Name == "GetString").Operand;
        var afterSelector = eula.Body.Instructions
            .First(i => i.Operand is MethodReference m && m.Name == "op_Equality").Previous.Previous;
        InsertIfEquals(eula, I(OpCodes.Ldarg_1), SpanishRegion,
            I(OpCodes.Call, FindMethod(resources, "get_ResourceManager", 0)), I(OpCodes.Ldstr, AgreementResource), I(OpCodes.Ldnull),
            I(OpCodes.Callvirt, getString), I(OpCodes.Stloc, eula.Body.Variables[0]), I(OpCodes.Br, afterSelector));
        var formatDate = FindMethod(FindType("Util"), "MakeDateTimeString", 7);
        InsertBefore(formatDate, formatDate.Body.Instructions[0], I(OpCodes.Ldarg_0), I(OpCodes.Call, regionForLinks),
            I(OpCodes.Starg, formatDate.Parameters[0]));

        var launch = FindMethod(viewModel, "ExecClientProcess_Async", 3);
        var changeExtension = module.Types.SelectMany(t => t.Methods).Where(m => m.HasBody)
            .SelectMany(m => m.Body.Instructions).Select(i => i.Operand).OfType<MethodReference>()
            .FirstOrDefault(m => m.Name == "ChangeExtension" && m.DeclaringType.FullName == "System.IO.Path")
            ?? StaticStringMethod(module, "System.IO", "Path", "ChangeExtension");
        var replace = FindMethod(viewModel, "MakeSystemArgs", 2).Body.Instructions.Select(i => i.Operand)
            .OfType<MethodReference>().Single(m => m.Name == "Replace" && m.DeclaringType.FullName == "System.String");
        var start = launch.Body.Instructions[0];
        InsertBefore(launch, start, I(OpCodes.Ldarg_0), I(OpCodes.Call, FindMethod(viewModel, "get_Model", 0)),
            I(OpCodes.Callvirt, getLanguage), I(OpCodes.Ldc_I4, SpanishLanguage), I(OpCodes.Bne_Un, start),
            I(OpCodes.Ldarg_1), I(OpCodes.Ldstr, PatchInstaller.SpanishClientSuffix), I(OpCodes.Call, changeExtension),
            I(OpCodes.Starg, launch.Parameters[0]),
            I(OpCodes.Ldarg_2), I(OpCodes.Ldstr, "SYS.Language=7 "), I(OpCodes.Ldstr, "SYS.Language=1 "),
            I(OpCodes.Callvirt, replace), I(OpCodes.Starg, launch.Parameters[1]));

        TruncateDisplayNames(module, model);
        DescribeHostSystem(module, model);
        AdjustWineText(module, model, getLanguage);
        module.Write(target);
    }

    // The launcher never sets a font, so its text uses the system message font. Under Wine that is
    // Wine's Tahoma, which is hard to read at the launcher's size and breaks WPF's "fi" ligature:
    // every ligature leaves a missing-glyph box at the end of the line ("Ajustes gráficos 1□",
    // "Grafik 1□"). Under Wine or Proton (Wine always sets WINEDATADIR), give every window a font
    // that the Proton prefix provides for the selected language, no standard ligatures and display
    // text formatting, which renders small text sharper. On Windows nothing changes.
    private const string WesternFonts = "Arial, MS UI Gothic, Microsoft YaHei, Malgun Gothic";
    private const string JapaneseFonts = "MS UI Gothic, Microsoft YaHei, Malgun Gothic";
    private const string ChineseFonts = "Microsoft YaHei, MS UI Gothic, Malgun Gothic";
    private const string KoreanFonts = "Malgun Gothic, Microsoft YaHei, MS UI Gothic";

    private static void AdjustWineText(ModuleDefinition module, TypeDefinition model, MethodDefinition getLanguage)
    {
        AssemblyNameReference Assembly(string name) => module.AssemblyReferences.Single(a => a.Name == name);
        var framework = Assembly("PresentationFramework");
        var core = Assembly("PresentationCore");
        var windowsBase = Assembly("WindowsBase");
        TypeReference ExternalType(IMetadataScope scope, string ns, string name, bool valueType = false) =>
            new(ns, name, module, scope, valueType);
        var voidType = module.TypeSystem.Void;
        var objectType = module.TypeSystem.Object;
        var stringType = module.TypeSystem.String;
        var intType = module.TypeSystem.Int32;
        var window = ExternalType(framework, "System.Windows", "Window");
        var application = ExternalType(framework, "System.Windows", "Application");
        var windows = ExternalType(framework, "System.Windows", "WindowCollection");
        var frameworkElement = ExternalType(framework, "System.Windows", "FrameworkElement");
        var textElement = ExternalType(framework, "System.Windows.Documents", "TextElement");
        var typography = ExternalType(framework, "System.Windows.Documents", "Typography");
        var textOptions = ExternalType(framework, "System.Windows.Media", "TextOptions");
        var fontFamily = ExternalType(core, "System.Windows.Media", "FontFamily");
        var formattingMode = ExternalType(core, "System.Windows.Media", "TextFormattingMode", valueType: true);
        var routedEvent = ExternalType(core, "System.Windows", "RoutedEvent");
        var routedEventArgs = ExternalType(core, "System.Windows", "RoutedEventArgs");
        var routedEventHandler = ExternalType(core, "System.Windows", "RoutedEventHandler");
        var eventManager = ExternalType(core, "System.Windows", "EventManager");
        var dependencyObject = ExternalType(windowsBase, "System.Windows", "DependencyObject");
        var dependencyProperty = ExternalType(windowsBase, "System.Windows", "DependencyProperty");
        var corlib = module.TypeSystem.CoreLibrary;
        var typeType = ExternalType(corlib, "System", "Type");
        var typeHandle = ExternalType(corlib, "System", "RuntimeTypeHandle", valueType: true);
        var exception = ExternalType(corlib, "System", "Exception");
        var environment = ExternalType(corlib, "System", "Environment");
        FieldReference Property(TypeReference owner, string name) => new(name, dependencyProperty, owner);
        var setValue = Ref(dependencyObject, "SetValue", voidType, true, dependencyProperty, objectType);
        var getCurrent = Ref(application, "get_Current", application, false);

        var app = module.Types.Single(t => t.Name == "App");
        var getModel = FindMethod(app, "get_Model", 0);

        // ApplyWineText(window): under Wine, set the font for the selected language, no ligatures and
        // display formatting. The language defaults to English before the model exists.
        var apply = AddStaticMethod(app, "ApplyWineText", voidType, window);
        var language = new VariableDefinition(intType);
        var current = new VariableDefinition(model);
        var fonts = new VariableDefinition(stringType);
        foreach (var local in new[] { language, current, fonts }) apply.Body.Variables.Add(local);
        var done = I(OpCodes.Ret);
        var pick = I(OpCodes.Ldstr, WesternFonts);
        var hasApp = I(OpCodes.Call, getModel);
        Emit(apply,
            I(OpCodes.Ldstr, "WINEDATADIR"),
            I(OpCodes.Call, Ref(environment, "GetEnvironmentVariable", stringType, false, stringType)),
            I(OpCodes.Brfalse, done),
            I(OpCodes.Ldc_I4_1), I(OpCodes.Stloc, language),
            I(OpCodes.Call, getCurrent), I(OpCodes.Isinst, app), I(OpCodes.Dup), I(OpCodes.Brtrue, hasApp),
            I(OpCodes.Pop), I(OpCodes.Br, pick),
            hasApp, I(OpCodes.Stloc, current),
            I(OpCodes.Ldloc, current), I(OpCodes.Brfalse, pick),
            I(OpCodes.Ldloc, current), I(OpCodes.Callvirt, getLanguage), I(OpCodes.Stloc, language),
            pick, I(OpCodes.Stloc, fonts));
        foreach (var (value, names) in new[] { (0, JapaneseFonts), (4, ChineseFonts), (5, KoreanFonts) })
        {
            var next = I(OpCodes.Nop);
            Emit(apply, I(OpCodes.Ldloc, language), I(OpCodes.Ldc_I4, value), I(OpCodes.Bne_Un, next),
                I(OpCodes.Ldstr, names), I(OpCodes.Stloc, fonts), next);
        }
        Emit(apply,
            I(OpCodes.Ldarg_0), I(OpCodes.Ldsfld, Property(textElement, "FontFamilyProperty")), I(OpCodes.Ldloc, fonts),
            I(OpCodes.Newobj, Ref(fontFamily, ".ctor", voidType, true, stringType)), I(OpCodes.Callvirt, setValue),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldsfld, Property(typography, "StandardLigaturesProperty")), I(OpCodes.Ldc_I4_0),
            I(OpCodes.Box, module.TypeSystem.Boolean), I(OpCodes.Callvirt, setValue),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldsfld, Property(textOptions, "TextFormattingModeProperty")), I(OpCodes.Ldc_I4_1),
            I(OpCodes.Box, formattingMode), I(OpCodes.Callvirt, setValue),
            done);

        // OnWindowLoaded(sender, e): class handler for every window the launcher opens.
        var loaded = AddStaticMethod(app, "OnWindowLoaded", voidType, objectType, routedEventArgs);
        var notWindow = I(OpCodes.Pop);
        var loadedEnd = I(OpCodes.Ret);
        var call = I(OpCodes.Call, apply);
        Emit(loaded, I(OpCodes.Ldarg_0), I(OpCodes.Isinst, window), I(OpCodes.Dup), I(OpCodes.Brtrue, call),
            notWindow, I(OpCodes.Br, loadedEnd), call, loadedEnd);

        // ApplyWineTextToWindows(): refresh the open windows after a language change.
        var refresh = AddStaticMethod(app, "ApplyWineTextToWindows", voidType);
        var list = new VariableDefinition(windows);
        var index = new VariableDefinition(module.TypeSystem.Int32);
        refresh.Body.Variables.Add(list);
        refresh.Body.Variables.Add(index);
        var refreshEnd = I(OpCodes.Ret);
        var check = I(OpCodes.Ldloc, index);
        var body = I(OpCodes.Ldloc, list);
        var refreshCatch = I(OpCodes.Pop);
        var leave = I(OpCodes.Leave, refreshEnd);
        var getWindows = I(OpCodes.Callvirt, Ref(application, "get_Windows", windows, true));
        var noCurrent = I(OpCodes.Pop);
        Emit(refresh,
            I(OpCodes.Call, getCurrent), I(OpCodes.Dup), I(OpCodes.Brtrue, getWindows),
            noCurrent, I(OpCodes.Leave, refreshEnd),
            getWindows, I(OpCodes.Stloc, list), I(OpCodes.Ldc_I4_0), I(OpCodes.Stloc, index), I(OpCodes.Br, check),
            body, I(OpCodes.Ldloc, index), I(OpCodes.Callvirt, Ref(windows, "get_Item", window, true, module.TypeSystem.Int32)),
            I(OpCodes.Call, apply),
            I(OpCodes.Ldloc, index), I(OpCodes.Ldc_I4_1), I(OpCodes.Add), I(OpCodes.Stloc, index),
            check, I(OpCodes.Ldloc, list), I(OpCodes.Callvirt, Ref(windows, "get_Count", module.TypeSystem.Int32, true)),
            I(OpCodes.Blt, body),
            leave,
            refreshCatch, I(OpCodes.Leave, refreshEnd),
            refreshEnd);
        refresh.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch)
        {
            TryStart = refresh.Body.Instructions[0], TryEnd = refreshCatch,
            HandlerStart = refreshCatch, HandlerEnd = refreshEnd, CatchType = exception
        });

        // App.OnStartup: register the handler before any window exists.
        var startup = FindMethod(app, "OnStartup", 1);
        InsertBefore(startup, startup.Body.Instructions[0],
            I(OpCodes.Ldtoken, window),
            I(OpCodes.Call, Ref(typeType, "GetTypeFromHandle", typeType, false, typeHandle)),
            I(OpCodes.Ldsfld, new FieldReference("LoadedEvent", routedEvent, frameworkElement)),
            I(OpCodes.Ldnull), I(OpCodes.Ldftn, loaded),
            I(OpCodes.Newobj, Ref(routedEventHandler, ".ctor", voidType, true, objectType, module.TypeSystem.IntPtr)),
            I(OpCodes.Call, Ref(eventManager, "RegisterClassHandler", voidType, false, typeType, routedEvent,
                ExternalType(module.TypeSystem.CoreLibrary, "System", "Delegate"))));

        // Model.set_Language: refresh the open windows whenever the language changes.
        var setLanguage = FindMethod(model, "set_Language", 1);
        var setEnd = setLanguage.Body.Instructions.Last();
        if (setEnd.OpCode != OpCodes.Ret) throw new InvalidDataException("set_Language inesperado.");
        var refreshCall = I(OpCodes.Call, refresh);
        InsertBefore(setLanguage, setEnd, refreshCall);
        foreach (var jump in setLanguage.Body.Instructions.Where(i => i.Operand == setEnd))
            jump.Operand = refreshCall;
    }

    // On first start, without a saved language, the launcher maps the system culture through a fixed
    // list of ja, en, de, fr, zh and ko names and turns any other European system into English (UK).
    // Make every Spanish culture (es-ES, es-MX…) start in Spanish and keep Spanish for that region.
    private static void DetectSpanishSystem(ModuleDefinition module, TypeDefinition model)
    {
        var osLanguage = FindMethod(model, "GetOSLanguage", 0);
        var instructions = osLanguage.Body.Instructions;
        var currentCulture = (MethodReference)instructions.First(i => i.Operand is MethodReference m &&
            m.Name == "get_CurrentCulture").Operand;
        var equality = (MethodReference)instructions.First(i => i.Operand is MethodReference m &&
            m.Name == "op_Equality").Operand;
        var isoName = Ref(currentCulture.ReturnType, "get_TwoLetterISOLanguageName", module.TypeSystem.String, true);
        var start = instructions[0];
        InsertBefore(osLanguage, start, I(OpCodes.Call, currentCulture), I(OpCodes.Callvirt, isoName),
            I(OpCodes.Ldstr, "es"), I(OpCodes.Call, equality), I(OpCodes.Brfalse, start),
            I(OpCodes.Ldc_I4, SpanishLanguage), I(OpCodes.Ret));

        // Region 3 (Europe) keeps English, German and French and replaces anything else with English.
        var initialize = FindMethod(model, "Initialize_RegionLanguage", 0);
        var fallbacks = initialize.Body.Instructions.Where(i => i.OpCode == OpCodes.Ldc_I4_1 &&
            i.Next?.OpCode == OpCodes.Stloc_0 && i.Previous is { Operand: Instruction } keep &&
            keep.OpCode.FlowControl == FlowControl.Cond_Branch && keep.Previous?.OpCode == OpCodes.Ldc_I4_3).ToArray();
        if (fallbacks.Length != 1) throw new InvalidDataException("No se encontró la elección de idioma inicial.");
        var keepLanguage = (Instruction)fallbacks[0].Previous.Operand;
        InsertBefore(initialize, fallbacks[0], I(OpCodes.Ldloc_0), I(OpCodes.Ldc_I4, SpanishLanguage),
            I(OpCodes.Beq, keepLanguage));
    }

    // The launcher reads DXGI_OUTPUT_DESC.DeviceName as 64 bytes and only trims trailing NULs.
    // Under Proton the bytes after the terminator are not zeroed, so "\\.\DISPLAY1\0…" reached
    // SYS.MainAdapter and CreateProcess cut the client arguments there (resolution, quality,
    // screen mode and character creation were lost). Cut every trimmed name at its first NUL.
    private static void TruncateDisplayNames(ModuleDefinition module, TypeDefinition host)
    {
        var stringType = module.TypeSystem.String;
        var indexOf = Ref(stringType, "IndexOf", module.TypeSystem.Int32, true, module.TypeSystem.Char);
        var substring = Ref(stringType, "Substring", stringType, true, module.TypeSystem.Int32, module.TypeSystem.Int32);
        var method = AddStaticMethod(host, "TruncateAtNul", stringType, stringType);
        var position = new VariableDefinition(module.TypeSystem.Int32);
        method.Body.Variables.Add(position);
        var whole = I(OpCodes.Ldarg_0);
        Emit(method, I(OpCodes.Ldarg_0), I(OpCodes.Ldc_I4_0), I(OpCodes.Callvirt, indexOf), I(OpCodes.Stloc, position),
            I(OpCodes.Ldloc, position), I(OpCodes.Ldc_I4_0), I(OpCodes.Blt, whole),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldc_I4_0), I(OpCodes.Ldloc, position), I(OpCodes.Callvirt, substring), I(OpCodes.Ret),
            whole, I(OpCodes.Ret));

        int cuts = 0;
        var readers = module.GetTypes().Where(t => t.Name == "GraphicAdapterDescription" ||
            t.DeclaringType?.Name == "GraphicAdapterDescription");
        foreach (var readerMethod in readers.SelectMany(t => t.Methods).Where(m => m.HasBody))
        {
            var trims = readerMethod.Body.Instructions.Where(i => i.Operand is MethodReference r && r.Name == "TrimEnd" &&
                r.DeclaringType.FullName == "System.String").ToArray();
            foreach (var trim in trims)
                readerMethod.Body.GetILProcessor().InsertAfter(trim, I(OpCodes.Call, method));
            cuts += trims.Length;
        }
        if (cuts == 0) throw new InvalidDataException("No se encontró la lectura del nombre de la pantalla.");
    }

    // WMI under Wine always answers "Microsoft Windows 10". When the launcher runs under Wine or
    // Proton, show the Linux distribution from os-release (Proton exposes the host file under
    // /run/host) and name the Steam Deck APUs. On Windows neither file exists and nothing changes.
    private static void DescribeHostSystem(ModuleDefinition module, TypeDefinition model)
    {
        var stringType = module.TypeSystem.String;
        var corlib = module.TypeSystem.CoreLibrary;
        var systemAssembly = module.AssemblyReferences.Single(a => a.Name == "System");
        TypeReference ExternalType(IMetadataScope scope, string ns, string name) => new(ns, name, module, scope);
        var regex = ExternalType(systemAssembly, "System.Text.RegularExpressions", "Regex");
        var match = ExternalType(systemAssembly, "System.Text.RegularExpressions", "Match");
        var groups = ExternalType(systemAssembly, "System.Text.RegularExpressions", "GroupCollection");
        var group = ExternalType(systemAssembly, "System.Text.RegularExpressions", "Group");
        var capture = ExternalType(systemAssembly, "System.Text.RegularExpressions", "Capture");
        var fileType = ExternalType(corlib, "System.IO", "File");
        var environment = ExternalType(corlib, "System", "Environment");
        var exception = ExternalType(corlib, "System", "Exception");
        var concat2 = Ref(stringType, "Concat", stringType, false, stringType, stringType);
        var concat3 = Ref(stringType, "Concat", stringType, false, stringType, stringType, stringType);
        var isNullOrEmpty = Ref(stringType, "IsNullOrEmpty", module.TypeSystem.Boolean, false, stringType);
        var contains = Ref(stringType, "Contains", module.TypeSystem.Boolean, true, stringType);
        var replace = Ref(stringType, "Replace", stringType, true, stringType, stringType);
        var exists = Ref(fileType, "Exists", module.TypeSystem.Boolean, false, stringType);
        var readAllText = Ref(fileType, "ReadAllText", stringType, false, stringType);
        var getEnvironmentVariable = Ref(environment, "GetEnvironmentVariable", stringType, false, stringType);

        // ReadOsReleaseValue(text, key) => Regex.Match(text, "(?m)^" + key + "=\"?([^\"\r\n]*)").Groups[1].Value
        var osReleaseValue = AddStaticMethod(model, "ReadOsReleaseValue", stringType, stringType, stringType);
        Emit(osReleaseValue, I(OpCodes.Ldarg_0), I(OpCodes.Ldstr, "(?m)^"), I(OpCodes.Ldarg_1), I(OpCodes.Ldstr, "=\"?([^\"\\r\\n]*)"),
            I(OpCodes.Call, concat3), I(OpCodes.Call, Ref(regex, "Match", match, false, stringType, stringType)),
            I(OpCodes.Callvirt, Ref(match, "get_Groups", groups, true)), I(OpCodes.Ldc_I4_1),
            I(OpCodes.Callvirt, Ref(groups, "get_Item", group, true, module.TypeSystem.Int32)),
            I(OpCodes.Callvirt, Ref(capture, "get_Value", stringType, true)), I(OpCodes.Ret));

        // ProtonVersion(): Proton sets WINEDATADIR to <Proton>\files\share\wine, and <Proton>\version
        // reads "<timestamp> proton-10.0-4". Builds without that file show "Proton".
        var proton = AddStaticMethod(model, "ProtonVersion", stringType);
        var dataDir = new VariableDefinition(stringType);
        var label = new VariableDefinition(stringType);
        proton.Body.Variables.Add(dataDir);
        proton.Body.Variables.Add(label);
        var getDirectoryName = Ref(ExternalType(corlib, "System.IO", "Path"), "GetDirectoryName", stringType, false, stringType);
        var protonEnd = I(OpCodes.Ldloc, label);
        var fallback = I(OpCodes.Ldstr, "Proton");
        var protonCatch = I(OpCodes.Pop);
        Emit(proton,
            I(OpCodes.Ldstr, "WINEDATADIR"), I(OpCodes.Call, getEnvironmentVariable), I(OpCodes.Stloc, dataDir),
            I(OpCodes.Ldloc, dataDir), I(OpCodes.Call, isNullOrEmpty), I(OpCodes.Brtrue, fallback),
            I(OpCodes.Ldloc, dataDir), I(OpCodes.Ldstr, @"\??\"), I(OpCodes.Ldstr, ""), I(OpCodes.Callvirt, replace),
            I(OpCodes.Call, getDirectoryName), I(OpCodes.Call, getDirectoryName), I(OpCodes.Call, getDirectoryName),
            I(OpCodes.Ldstr, @"\version"), I(OpCodes.Call, concat2), I(OpCodes.Stloc, dataDir),
            I(OpCodes.Ldloc, dataDir), I(OpCodes.Call, exists), I(OpCodes.Brfalse, fallback),
            I(OpCodes.Ldloc, dataDir), I(OpCodes.Call, readAllText), I(OpCodes.Callvirt, Ref(stringType, "Trim", stringType, true)),
            I(OpCodes.Stloc, label),
            I(OpCodes.Ldloc, label), I(OpCodes.Ldloc, label), I(OpCodes.Ldc_I4, ' '),
            I(OpCodes.Callvirt, Ref(stringType, "IndexOf", module.TypeSystem.Int32, true, module.TypeSystem.Char)),
            I(OpCodes.Ldc_I4_1), I(OpCodes.Add),
            I(OpCodes.Callvirt, Ref(stringType, "Substring", stringType, true, module.TypeSystem.Int32)),
            I(OpCodes.Ldstr, "proton-"), I(OpCodes.Ldstr, "Proton "), I(OpCodes.Callvirt, replace), I(OpCodes.Stloc, label),
            I(OpCodes.Ldloc, label), I(OpCodes.Call, isNullOrEmpty), I(OpCodes.Brtrue, fallback),
            I(OpCodes.Leave, protonEnd),
            fallback, I(OpCodes.Stloc, label), I(OpCodes.Leave, protonEnd),
            protonCatch, I(OpCodes.Ldstr, "Proton"), I(OpCodes.Stloc, label), I(OpCodes.Leave, protonEnd),
            protonEnd, I(OpCodes.Ret));
        proton.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch)
        {
            TryStart = proton.Body.Instructions[0], TryEnd = protonCatch,
            HandlerStart = protonCatch, HandlerEnd = protonEnd, CatchType = exception
        });

        var host = AddStaticMethod(model, "DescribeHost", stringType, stringType);
        var releasePath = new VariableDefinition(stringType);
        var releaseText = new VariableDefinition(stringType);
        var name = new VariableDefinition(stringType);
        var version = new VariableDefinition(stringType);
        foreach (var local in new[] { releasePath, releaseText, name, version }) host.Body.Variables.Add(local);
        var end = I(OpCodes.Ldloc, name);
        var original = I(OpCodes.Ldarg_0);
        var readFile = I(OpCodes.Ldloc, releasePath);
        var suffix = I(OpCodes.Ldstr, "STEAM_COMPAT_DATA_PATH");
        var wine = I(OpCodes.Ldloc, name);
        var hostCatch = I(OpCodes.Pop);
        Emit(host,
            I(OpCodes.Ldstr, @"Z:\run\host\os-release"), I(OpCodes.Stloc, releasePath),
            I(OpCodes.Ldloc, releasePath), I(OpCodes.Call, exists), I(OpCodes.Brtrue, readFile),
            I(OpCodes.Ldstr, @"Z:\etc\os-release"), I(OpCodes.Stloc, releasePath),
            I(OpCodes.Ldloc, releasePath), I(OpCodes.Call, exists), I(OpCodes.Brfalse, original),
            readFile, I(OpCodes.Call, readAllText), I(OpCodes.Stloc, releaseText),
            I(OpCodes.Ldloc, releaseText), I(OpCodes.Ldstr, "PRETTY_NAME"), I(OpCodes.Call, osReleaseValue), I(OpCodes.Stloc, name),
            I(OpCodes.Ldloc, name), I(OpCodes.Call, isNullOrEmpty), I(OpCodes.Brtrue, original),
            I(OpCodes.Ldloc, releaseText), I(OpCodes.Ldstr, "VERSION_ID"), I(OpCodes.Call, osReleaseValue), I(OpCodes.Stloc, version),
            I(OpCodes.Ldloc, version), I(OpCodes.Call, isNullOrEmpty), I(OpCodes.Brtrue, suffix),
            I(OpCodes.Ldloc, name), I(OpCodes.Ldloc, version), I(OpCodes.Callvirt, contains), I(OpCodes.Brtrue, suffix),
            I(OpCodes.Ldloc, name), I(OpCodes.Ldstr, " "), I(OpCodes.Ldloc, version), I(OpCodes.Call, concat3),
            I(OpCodes.Stloc, name),
            suffix, I(OpCodes.Call, getEnvironmentVariable), I(OpCodes.Brfalse, wine),
            I(OpCodes.Ldloc, name), I(OpCodes.Ldstr, " ("), I(OpCodes.Call, proton), I(OpCodes.Call, concat3),
            I(OpCodes.Ldstr, ")"), I(OpCodes.Call, concat2), I(OpCodes.Stloc, name),
            I(OpCodes.Leave, end),
            wine, I(OpCodes.Ldstr, " (Wine)"), I(OpCodes.Call, concat2), I(OpCodes.Stloc, name), I(OpCodes.Leave, end),
            original, I(OpCodes.Stloc, name), I(OpCodes.Leave, end),
            hostCatch, I(OpCodes.Ldarg_0), I(OpCodes.Stloc, name), I(OpCodes.Leave, end),
            end, I(OpCodes.Ret));
        host.Body.ExceptionHandlers.Add(new ExceptionHandler(ExceptionHandlerType.Catch)
        {
            TryStart = host.Body.Instructions[0], TryEnd = hostCatch,
            HandlerStart = hostCatch, HandlerEnd = end, CatchType = exception
        });

        var cpu = AddStaticMethod(model, "DescribeCpu", stringType, stringType);
        Emit(cpu, I(OpCodes.Ldarg_0),
            I(OpCodes.Ldstr, "AMD Custom APU 0405"), I(OpCodes.Ldstr, "Steam Deck LCD (AMD Custom APU 0405)"),
            I(OpCodes.Callvirt, replace),
            I(OpCodes.Ldstr, "AMD Custom APU 0932"), I(OpCodes.Ldstr, "Steam Deck OLED (AMD Custom APU 0932)"),
            I(OpCodes.Callvirt, replace), I(OpCodes.Ret));

        var info = FindMethod(model, "GetSystemInfo", 0);
        var lastRet = info.Body.Instructions.Last();
        if (lastRet.OpCode != OpCodes.Ret) throw new InvalidDataException("GetSystemInfo inesperado.");
        var start = I(OpCodes.Ldarg_0);
        InsertBefore(info, lastRet, start, I(OpCodes.Ldarg_0), I(OpCodes.Call, FindMethod(model, "get_OS_Info", 0)),
            I(OpCodes.Call, host), I(OpCodes.Call, FindMethod(model, "set_OS_Info", 1)),
            I(OpCodes.Ldarg_0), I(OpCodes.Ldarg_0), I(OpCodes.Call, FindMethod(model, "get_CPU_Info", 0)),
            I(OpCodes.Call, cpu), I(OpCodes.Call, FindMethod(model, "set_CPU_Info", 1)));
        foreach (var jump in info.Body.Instructions.Where(i => i.Operand == lastRet && i != lastRet))
            jump.Operand = start;
    }

    private static MethodReference Ref(TypeReference type, string name, TypeReference returnType, bool instance,
        params TypeReference[] parameters)
    {
        var method = new MethodReference(name, returnType, type) { HasThis = instance };
        foreach (var parameter in parameters) method.Parameters.Add(new ParameterDefinition(parameter));
        return method;
    }

    private static MethodDefinition AddStaticMethod(TypeDefinition type, string name, TypeReference returnType,
        params TypeReference[] parameters)
    {
        var method = new MethodDefinition(name, MethodAttributes.Assembly | MethodAttributes.Static | MethodAttributes.HideBySig,
            returnType);
        foreach (var parameter in parameters) method.Parameters.Add(new ParameterDefinition(parameter));
        method.Body.InitLocals = true;
        type.Methods.Add(method);
        return method;
    }

    private static void Emit(MethodDefinition method, params Instruction[] items)
    {
        foreach (var item in items) method.Body.Instructions.Add(item);
    }

    // Cecil asks for the underlying type when it copies an optional parameter's
    // enum constant. Visibility is the only external enum it needs to resolve
    // in the supported launcher. Its WPF metadata defines value__ as a byte.
    // The definition below is read only by Cecil; it is not added to the PE.
    private sealed class LauncherMetadataResolver(IAssemblyResolver resolver) : MetadataResolver(resolver)
    {
        public override TypeDefinition Resolve(TypeReference type)
        {
            if (type.FullName != "System.Windows.Visibility" || type.Scope.Name != "PresentationCore")
                return base.Resolve(type);

            var module = type.Module;
            var enumType = new TypeReference("System", "Enum", module, module.TypeSystem.CoreLibrary);
            var definition = new TypeDefinition(type.Namespace, type.Name, TypeAttributes.Public | TypeAttributes.Sealed, enumType);
            definition.Fields.Add(new FieldDefinition("value__", FieldAttributes.Public | FieldAttributes.SpecialName |
                FieldAttributes.RTSpecialName, module.TypeSystem.Byte));
            return definition;
        }
    }

    private static MethodReference StaticStringMethod(ModuleDefinition module, string ns, string type, string name)
    {
        var method = new MethodReference(name, module.TypeSystem.String, new TypeReference(ns, type, module, module.TypeSystem.CoreLibrary));
        method.Parameters.Add(new ParameterDefinition(module.TypeSystem.String));
        method.Parameters.Add(new ParameterDefinition(module.TypeSystem.String));
        return method;
    }

    private static MethodDefinition FindMethod(TypeDefinition type, string name, int count) =>
        type.Methods.Single(m => m.Name == name && m.Parameters.Count == count);

    private static void AddEnumConstant(TypeDefinition type, string name, object value)
    {
        var max = type.Fields.FirstOrDefault(f => f.Name == "MAX");
        if (max is not null) max.Constant = (int)value + 1;
        type.Fields.Add(new FieldDefinition(name, FieldAttributes.Public | FieldAttributes.Static | FieldAttributes.Literal |
            FieldAttributes.HasDefault, type) { Constant = value });
    }

    private static void InsertIfEquals(MethodDefinition method, Instruction load, int value, params Instruction[] body)
    {
        var start = method.Body.Instructions[0];
        InsertBefore(method, start, [load, I(OpCodes.Ldc_I4, value), I(OpCodes.Bne_Un, start), .. body]);
    }

    private static void InsertBefore(MethodDefinition method, Instruction target, params Instruction[] items)
    {
        var il = method.Body.GetILProcessor();
        foreach (var item in items) il.InsertBefore(target, item);
    }

    private static Instruction I(OpCode op) => Instruction.Create(op);
    private static Instruction I(OpCode op, int value) => Instruction.Create(op, value);
    private static Instruction I(OpCode op, string value) => Instruction.Create(op, value);
    private static Instruction I(OpCode op, Instruction target) => Instruction.Create(op, target);
    private static Instruction I(OpCode op, MethodReference method) => Instruction.Create(op, method);
    private static Instruction I(OpCode op, TypeReference type) => Instruction.Create(op, type);
    private static Instruction I(OpCode op, FieldReference field) => Instruction.Create(op, field);
    private static Instruction I(OpCode op, VariableDefinition getEnvironmentVariable) => Instruction.Create(op, getEnvironmentVariable);
    private static Instruction I(OpCode op, ParameterDefinition parameter) => Instruction.Create(op, parameter);

    private static string AddSpanishStringTable(ModuleDefinition module, LauncherLabel[] labels)
    {
        const string name = "StringTableES";
        RewriteResources(module, ".Properties.Resources.resources", (reader, writer, keys) =>
        {
            var languageKeys = new[] { "JP", "US", "DE", "FR", "CHS", "KO" };
            for (int language = 0; language < languageKeys.Length; language++)
            {
                reader.GetResourceData("StringTable" + languageKeys[language], out _, out var raw);
                var table = Pex.Read(raw.AsSpan(4));
                if (table.Count != labels.Length) throw new InvalidDataException("El recuento PEX no coincide.");
                foreach (var label in labels)
                {
                    if (!table.TryGetValue(label.Id, out var text) ||
                        Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(
                            Encoding.UTF8.GetBytes(Normalize(text)))) != label.Originals[language])
                        throw new InvalidDataException($"Original del lanzador distinto en {languageKeys[language]} / {label.Id}.");
                }
            }
            writer.AddResource(name, Pex.Create(labels));
            writer.AddResource(AgreementResource, AgreementRtf());
        });
        return name;
    }

    private static string AgreementRtf()
    {
        using var stream = typeof(LauncherPatch).Assembly.GetManifestResourceStream("AgreementEs")
            ?? throw new InvalidDataException("Falta la traducción del acuerdo.");
        using var reader = new StreamReader(stream, Encoding.ASCII);
        return reader.ReadToEnd();
    }

    private static string Normalize(string value) => value.Replace("\r\n", "\n").Replace("\\r\\n", "\n")
        .Replace("\\n", "\n").Replace("\\t", "\t");

    private static void RewriteResources(ModuleDefinition module, string suffix,
        Action<ResourceReader, ResourceWriter, string[]> add)
    {
        var resource = module.Resources.OfType<EmbeddedResource>().Single(r => r.Name.EndsWith(suffix, StringComparison.Ordinal));
        using var reader = new ResourceReader(resource.GetResourceStream());
        using var buffer = new MemoryStream();
        using var writer = new ResourceWriter(buffer);
        var keys = new List<string>();
        var items = reader.GetEnumerator();
        while (items.MoveNext())
        {
            string key = (string)items.Key;
            reader.GetResourceData(key, out var type, out var data);
            writer.AddResourceData(key, type, data);
            keys.Add(key);
        }
        add(reader, writer, keys.ToArray());
        writer.Generate();
        int index = module.Resources.IndexOf(resource);
        module.Resources[index] = new EmbeddedResource(resource.Name, resource.Attributes, buffer.ToArray());
    }

    private static void AddImages(ModuleDefinition module)
    {
        RewriteResources(module, ".g.resources", (reader, writer, keys) =>
        {
            const string prefix = "resources/asset/en/";
            foreach (string key in keys.Where(k => k.StartsWith(prefix, StringComparison.Ordinal)))
            {
                string file = key[prefix.Length..];
                string stem = Path.GetFileNameWithoutExtension(file);
                var spanish = "resources/asset/es/" + file;
                reader.GetResourceData(key, out var type, out var data);
                if (stem is "logo" or "copyright" or "splash" or "btlodestone")
                {
                    writer.AddResourceData(spanish, type, data);
                    continue;
                }
                if (type != "ResourceTypeCode.Stream") throw new InvalidDataException($"Formato de imagen inesperado en {key}.");
                var original = PngAsset.Dimensions(data.AsSpan(4));
                using var artwork = typeof(LauncherPatch).Assembly.GetManifestResourceStream("LauncherImages." + file)
                    ?? throw new InvalidDataException($"Falta el gráfico español de {file}.");
                var png = new MemoryStream();
                artwork.CopyTo(png);
                var replacement = PngAsset.Dimensions(png.GetBuffer().AsSpan(0, checked((int)png.Length)));
                if (replacement.Height != original.Height ||
                    (stem.StartsWith("bt", StringComparison.Ordinal) && replacement.Width != original.Width))
                    throw new InvalidDataException($"El gráfico de {file} no cabe en sus estados originales.");
                png.Position = 0;
                writer.AddResource(spanish, png, true);
            }
        });
    }

}
