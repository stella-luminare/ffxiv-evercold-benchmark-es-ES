using System.Buffers.Binary;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

namespace EvercoldEs;

internal sealed class SqPack : IDisposable
{
    private const int HeaderSize = 0x400;
    private const int PackHeaders = HeaderSize * 2;
    private const int BlockLimit = 16000;
    private readonly byte[] index;
    private readonly FileStream data;
    private readonly Dictionary<uint, int> entries = [];
    private readonly int indexStart;
    private readonly int indexLength;

    internal SqPack(string basePath)
    {
        index = File.ReadAllBytes(basePath + ".index2");
        data = new FileStream(basePath + ".dat0", FileMode.Open, FileAccess.ReadWrite, FileShare.None);
        indexStart = (int)U32(index, 0x408);
        indexLength = (int)U32(index, 0x40c);
        for (int i = indexStart; i < indexStart + indexLength; i += 8)
            entries.Add(U32(index, i), i + 4);
    }

    public void Dispose() => data.Dispose();

    private int EntryOffset(string path)
    {
        uint crc = uint.MaxValue;
        foreach (byte value in Encoding.ASCII.GetBytes(path.ToLowerInvariant()))
        {
            crc ^= value;
            for (int i = 0; i < 8; i++) crc = (crc >> 1) ^ ((crc & 1) != 0 ? 0xedb88320u : 0);
        }
        return entries.TryGetValue(crc, out var item) ? item : throw new InvalidDataException($"Falta {path}.");
    }

    private (long Start, byte[] Header) OpenFile(string path, int type)
    {
        uint locator = U32(index, EntryOffset(path));
        if ((locator & 15) != 0) throw new InvalidDataException($"Localizador no admitido en {path}.");
        long start = locator * 8L;
        data.Position = start;
        byte[] prefix = ReadBytes(data, 24);
        if (U32(prefix, 4) != type) throw new InvalidDataException($"Formato no admitido en {path}.");
        data.Position = start;
        return (start, ReadBytes(data, (int)U32(prefix, 0)));
    }

    private byte[] ReadStandardFile(string path)
    {
        var (start, header) = OpenFile(path, 2);
        using var output = new MemoryStream();
        int blocks = (int)U32(header, 20);
        for (int i = 0; i < blocks; i++)
        {
            data.Position = start + header.Length + U32(header, 24 + i * 8);
            byte[] block = ReadBytes(data, 16);
            int packed = (int)U32(block, 8);
            int raw = (int)U32(block, 12);
            if (packed == 32000)
                output.Write(ReadBytes(data, raw));
            else
            {
                using var compressed = new MemoryStream(ReadBytes(data, packed));
                using var deflater = new DeflateStream(compressed, CompressionMode.Decompress);
                output.Write(ReadBytes(deflater, raw));
            }
        }
        if (output.Length != U32(header, 8)) throw new InvalidDataException($"Longitud incorrecta en {path}.");
        return output.ToArray();
    }

    private void AppendFile(string path, byte[] header, byte[] prefix, List<Block> blocks)
    {
        data.Position = data.Length;
        if (data.Position % 128 != 0) throw new InvalidDataException("Paquete sin alineación.");
        U32(index, EntryOffset(path), checked((uint)(data.Position / 8)));
        data.Write(header);
        data.Write(prefix);
        foreach (var block in blocks) data.Write(block.Bytes);
        int rest = (int)(data.Position % 128);
        if (rest != 0) data.Write(new byte[128 - rest]);
    }

    private sealed record Block(byte[] Bytes, int RawSize);

    private static List<Block> Compress(byte[] bytes)
    {
        var blocks = new List<Block>();
        for (int offset = 0; offset < bytes.Length; offset += BlockLimit)
        {
            int length = Math.Min(BlockLimit, bytes.Length - offset);
            var raw = bytes.AsSpan(offset, length);
            using var buffer = new MemoryStream();
            using (var deflate = new DeflateStream(buffer, CompressionLevel.Optimal, true)) deflate.Write(raw);
            var compressed = buffer.ToArray();
            bool packed = compressed.Length < raw.Length;
            var contents = packed ? compressed.AsSpan() : raw;
            var block = new byte[Align(16 + contents.Length)];
            U32(block, 0, 16);
            U32(block, 8, packed ? (uint)compressed.Length : 32000u);
            U32(block, 12, (uint)length);
            contents.CopyTo(block.AsSpan(16));
            blocks.Add(new(block, length));
        }
        return blocks;
    }

    internal void ApplySheet(string sheet, TextCell[] cells)
    {
        if (cells.Length == 0) return;
        string path = $"exd/{sheet}_0_en.exd";
        var header = ReadStandardFile($"exd/{sheet}.exh");
        var original = ReadStandardFile(path);
        var modified = Exd.Translate(header, original, cells);
        AppendStandardFile(path, modified);
        if (!ReadStandardFile(path).AsSpan().SequenceEqual(modified))
            throw new InvalidDataException($"Error al verificar {sheet} en el paquete español.");
    }

    private void AppendStandardFile(string path, byte[] contents)
    {
        var blocks = Compress(contents);
        var packHeader = new byte[Align(24 + blocks.Count * 8)];
        WriteFileHeader(packHeader, 2, contents.Length, blocks.Sum(b => b.Bytes.Length), blocks.Count);
        int offset = 0;
        for (int i = 0; i < blocks.Count; i++)
        {
            var block = blocks[i];
            U32(packHeader, 24 + i * 8, (uint)offset);
            U16(packHeader, 28 + i * 8, (ushort)block.Bytes.Length);
            U16(packHeader, 30 + i * 8, (ushort)block.RawSize);
            offset += block.Bytes.Length;
        }
        AppendFile(path, packHeader, [], blocks);
    }

    // Effect textures (.atex) are stored as standard files that contain a TEX header and
    // every mip level. Replace them with uncompressed A8R8G8B8 levels of the same size.
    internal void ApplyEffectTexture(string resourceName, IEnumerable<string> paths)
    {
        var targets = paths.ToArray();
        string path = targets[0];
        var original = ReadStandardFile(path);
        int width = U16(original, 8);
        int height = U16(original, 10);
        int levels = original[14];
        if (U32(original, 4) != 0x3431 || U16(original, 12) != 1 || levels is < 1 or > 13 || U32(original, 28) != 80)
            throw new InvalidDataException($"Cabecera TEX no admitida en {path}.");

        using var resource = typeof(SqPack).Assembly.GetManifestResourceStream(resourceName)
            ?? throw new InvalidDataException($"Falta el recurso {resourceName}.");
        using var png = new MemoryStream();
        resource.CopyTo(png);
        var level = PngAsset.DecodeBgra(png.GetBuffer().AsSpan(0, checked((int)png.Length)), height, width);

        var tex = original.AsSpan(0, 80).ToArray();
        U32(tex, 4, 0x1450);
        tex.AsSpan(28).Clear();
        using var contents = new MemoryStream();
        contents.Write(tex);
        for (int i = 0; i < levels; i++)
        {
            U32(tex, 28 + 4 * i, (uint)contents.Length);
            contents.Write(level);
            if (i + 1 < levels) (level, width, height) = HalveBgra(level, width, height);
        }
        var bytes = contents.ToArray();
        tex.CopyTo(bytes, 0);
        AppendStandardFile(path, bytes);
        if (!ReadStandardFile(path).AsSpan().SequenceEqual(bytes))
            throw new InvalidDataException($"Error al verificar {path} en el paquete español.");

        // Each language has its own effect; all of them show the Spanish rating in this package.
        uint locator = U32(index, EntryOffset(path));
        foreach (string other in targets.Skip(1)) U32(index, EntryOffset(other), locator);
    }

    // Box filter weighted by alpha, so the glow keeps its colour at smaller sizes.
    private static (byte[] Pixels, int Width, int Height) HalveBgra(byte[] pixels, int width, int height)
    {
        int w = Math.Max(1, width / 2), h = Math.Max(1, height / 2);
        var result = new byte[w * h * 4];
        for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++)
        {
            int b = 0, g = 0, r = 0, a = 0, n = 0;
            for (int dy = 0; dy < (height > 1 ? 2 : 1); dy++)
            for (int dx = 0; dx < (width > 1 ? 2 : 1); dx++)
            {
                int i = (((y * (height > 1 ? 2 : 1)) + dy) * width + x * (width > 1 ? 2 : 1) + dx) * 4;
                int alpha = pixels[i + 3];
                b += pixels[i] * alpha; g += pixels[i + 1] * alpha; r += pixels[i + 2] * alpha;
                a += alpha; n++;
            }
            int o = (y * w + x) * 4;
            if (a > 0)
            {
                result[o] = (byte)((b + a / 2) / a);
                result[o + 1] = (byte)((g + a / 2) / a);
                result[o + 2] = (byte)((r + a / 2) / a);
            }
            result[o + 3] = (byte)((a + n / 2) / n);
        }
        return (result, w, h);
    }

    internal void ApplyTexture(string resourceName, Func<string, string> pathForLanguage, bool fixedWidth = false)
    {
        string path = pathForLanguage("en");
        var (start, header) = OpenFile(path, 4);
        if (U32(header, 20) != 1 || U32(header, 24) != 80)
            throw new InvalidDataException($"Textura con varios niveles no admitida en {path}.");
        data.Position = start + header.Length;
        byte[] tex = ReadBytes(data, 80);
        int width = U16(tex, 8);
        int height = U16(tex, 10);
        if (width <= 0 || height <= 0 || tex[14] != 1 || U32(tex, 28) != 80)
            throw new InvalidDataException($"Cabecera TEX no admitida en {path}.");

        using var resource = typeof(SqPack).Assembly.GetManifestResourceStream(resourceName)
            ?? throw new InvalidDataException($"Falta el recurso {resourceName}.");
        using var png = new MemoryStream();
        resource.CopyTo(png);
        var encoded = png.GetBuffer().AsSpan(0, checked((int)png.Length));
        var pixels = PngAsset.DecodeBgra(encoded, height, fixedWidth ? width : null);
        // Scoreboard widths vary by language, while clan headings use a fixed canvas.
        width = pixels.Length / (height * 4);
        U16(tex, 8, (ushort)width);
        U32(tex, 4, 0x1450); // A8R8G8B8 is stored in BGRA order in little-endian memory.
        var blocks = Compress(pixels);
        int packedSize = blocks.Sum(b => b.Bytes.Length);
        var newHeader = new byte[Align(44 + 2 * blocks.Count)];
        WriteFileHeader(newHeader, 4, tex.Length + pixels.Length, tex.Length + packedSize, 1);
        U32(newHeader, 24, (uint)tex.Length);
        U32(newHeader, 28, (uint)packedSize);
        U32(newHeader, 32, (uint)pixels.Length);
        U32(newHeader, 40, (uint)blocks.Count);
        for (int i = 0; i < blocks.Count; i++) U16(newHeader, 44 + 2 * i, (ushort)blocks[i].Bytes.Length);
        AppendFile(path, newHeader, tex, blocks);

        // The native UI can resolve textures independently of SYS.Language.
        // All language paths in this private package must select the same Spanish image.
        uint locator = U32(index, EntryOffset(path));
        foreach (string language in new[] { "ja", "de", "fr", "chs", "ko" })
            U32(index, EntryOffset(pathForLanguage(language)), locator);
    }

    internal void Save(string basePath)
    {
        data.Position = PackHeaders;
        byte[] datHash = SHA1.HashData(data);
        data.Position = HeaderSize;
        byte[] datHeader = ReadBytes(data, HeaderSize);
        U32(datHeader, 12, (uint)((data.Length - PackHeaders) / 128));
        datHash.CopyTo(datHeader, 0x20);
        SHA1.HashData(datHeader.AsSpan(0, 0x3c0)).CopyTo(datHeader, 0x3c0);
        data.Position = HeaderSize;
        data.Write(datHeader);
        data.Flush(true);

        SHA1.HashData(index.AsSpan(indexStart, indexLength)).CopyTo(index, 0x410);
        SHA1.HashData(index.AsSpan(HeaderSize, 0x3c0)).CopyTo(index, 0x7c0);
        using var output = new FileStream(basePath + ".index2", FileMode.Create, FileAccess.Write, FileShare.None);
        output.Write(index);
        output.Flush(true);
    }

    private static void WriteFileHeader(byte[] header, uint type, int raw, int packed, int blocks)
    {
        U32(header, 0, (uint)header.Length);
        U32(header, 4, type);
        U32(header, 8, (uint)raw);
        U32(header, 12, (uint)(Align(packed) / 128));
        U32(header, 16, (uint)(Align(packed) / 128));
        U32(header, 20, (uint)blocks);
    }

    private static int Align(int value) => (value + 127) & ~127;
    private static uint U32(byte[] bytes, int offset) => BinaryPrimitives.ReadUInt32LittleEndian(bytes.AsSpan(offset));
    private static ushort U16(byte[] bytes, int offset) => BinaryPrimitives.ReadUInt16LittleEndian(bytes.AsSpan(offset));
    private static void U32(byte[] bytes, int offset, uint value) => BinaryPrimitives.WriteUInt32LittleEndian(bytes.AsSpan(offset), value);
    private static void U16(byte[] bytes, int offset, ushort value) => BinaryPrimitives.WriteUInt16LittleEndian(bytes.AsSpan(offset), value);

    private static byte[] ReadBytes(Stream stream, int length)
    {
        var bytes = new byte[length];
        stream.ReadExactly(bytes);
        return bytes;
    }
}

internal static class Exd
{
    internal static byte[] Translate(byte[] schema, byte[] file, TextCell[] changes)
    {
        if (!schema.AsSpan(0, 4).SequenceEqual("EXHF"u8) || !file.AsSpan(0, 4).SequenceEqual("EXDF"u8))
            throw new InvalidDataException("Cabecera EXH/EXD inesperada.");
        ushort fixedSize = U16(schema.AsSpan(6));
        int fields = U16(schema.AsSpan(8));
        var offsets = new List<int>();
        for (int i = 0; i < fields; i++)
            if (U16(schema.AsSpan(32 + i * 4)) == 0) offsets.Add(U16(schema.AsSpan(34 + i * 4)));
        int indexEnd = 32 + (int)U32(file.AsSpan(8));
        var rows = changes.GroupBy(c => c.Row).ToDictionary(g => g.Key, g => g.ToArray());
        var index = file.AsSpan(0, indexEnd).ToArray();
        using var data = new MemoryStream();
        for (int i = 32; i < indexEnd; i += 8)
        {
            int id = (int)U32(file.AsSpan(i));
            int off = (int)U32(file.AsSpan(i + 4));
            int length = (int)U32(file.AsSpan(off));
            var raw = file.AsSpan(off, length + 6);
            U32(index.AsSpan(i + 4), checked((uint)(indexEnd + data.Length)));
            if (!rows.Remove(id, out var edits))
            {
                data.Write(raw);
                continue;
            }
            if (U16(raw[4..]) != 1) throw new InvalidDataException($"Fila no válida: {id}.");
            var body = raw[6..].ToArray();
            using var appended = new MemoryStream();
            foreach (var cell in edits)
            {
                int column = offsets[cell.Column];
                int start = checked(fixedSize + (int)U32(raw[(6 + column)..]));
                int size = body.AsSpan(start).IndexOf((byte)0);
                if (size < 0 || Convert.ToHexStringLower(SHA256.HashData(body.AsSpan(start, size))) != cell.Original)
                    throw new InvalidDataException($"No coincide el original de la fila {id}, columna {cell.Column}.");
                U32(body.AsSpan(column), checked((uint)(body.Length - fixedSize + appended.Length)));
                appended.Write(Convert.FromBase64String(cell.Payload));
                appended.WriteByte(0);
            }
            int newSize = checked((int)(body.Length + appended.Length));
            int padding = (4 - ((newSize - length) & 3)) & 3;
            var rowHeader = raw[..6].ToArray();
            U32(rowHeader, (uint)(newSize + padding));
            data.Write(rowHeader);
            data.Write(body);
            appended.WriteTo(data);
            data.Write(new byte[padding]);
        }
        if (rows.Count != 0) throw new InvalidDataException("Faltan filas del catálogo en la página EXD.");
        U32(index.AsSpan(12), checked((uint)data.Length));
        return [.. index, .. data.ToArray()];
    }

    private static ushort U16(ReadOnlySpan<byte> b) => BinaryPrimitives.ReadUInt16BigEndian(b);
    private static uint U32(ReadOnlySpan<byte> b) => BinaryPrimitives.ReadUInt32BigEndian(b);
    private static void U32(Span<byte> b, uint value) => BinaryPrimitives.WriteUInt32BigEndian(b, value);
}
