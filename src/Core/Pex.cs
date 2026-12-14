using System.Text;

namespace EvercoldEs;

internal static class Pex
{
    internal static Dictionary<int, string> Read(ReadOnlySpan<byte> original)
    {
        var buffer = original.ToArray();
        using var input = new BinaryReader(new MemoryStream(buffer));
        if (!input.ReadBytes(4).AsSpan().SequenceEqual("PEX\0"u8))
            throw new InvalidDataException("Cabecera PEX desconocida.");
        int size = input.ReadInt32();
        var raw = new byte[4096 + size];
        int bit = 16 * 8;
        int ReadBits(int count)
        {
            int result = 0;
            for (int n = 0; n < count; ++n, ++bit)
                result |= ((buffer[bit / 8] >> (bit % 8)) & 1) << n;
            return result;
        }
        for (int pos = 4096; pos < raw.Length;)
        {
            if (ReadBits(1) == 0)
            {
                raw[pos++] = (byte)ReadBits(8);
                continue;
            }
            int backwards = ReadBits(12) - 4096;
            int length = ReadBits(4) + 2;
            for (int n = 0; n < length && pos < raw.Length; ++n, ++pos)
                raw[pos] = raw[pos + backwards];
        }
        using var table = new BinaryReader(new MemoryStream(raw, 4096, size, false));
        if (!table.ReadBytes(4).AsSpan().SequenceEqual("STRT"u8))
            throw new InvalidDataException("Falta la cabecera STRT.");
        table.BaseStream.Position = 16;
        var result = new Dictionary<int, string>();
        while (table.ReadUInt16() is var length && length != 0)
        {
            int id = table.ReadUInt16();
            result.Add(id, Encoding.Unicode.GetString(table.ReadBytes(length - 4)).TrimEnd('\0'));
        }
        return result;
    }

    internal static byte[] Create(LauncherLabel[] labels)
    {
        using var table = new MemoryStream();
        using var content = new BinaryWriter(table);
        content.Write("STRT"u8);
        content.Write(new byte[12]);
        foreach (var label in labels)
        {
            string text = label.Text.Replace("\\r\\n", "\r\n").Replace("\\n", "\r\n").Replace("\\t", "\t");
            var bytes = Encoding.Unicode.GetBytes(text + "\0");
            content.Write(checked((ushort)(4 + bytes.Length)));
            content.Write(checked((ushort)label.Id));
            content.Write(bytes);
        }
        content.Write(0);
        using var output = new MemoryStream();
        using var writer = new BinaryWriter(output);
        writer.Write("PEX\0"u8);
        writer.Write((int)table.Length);
        writer.Write((ushort)1);
        writer.Write(new byte[6]);
        uint bits = 0;
        int count = 0;
        foreach (byte value in table.ToArray())
        {
            bits |= (uint)value << (count + 1);
            count += 9;
            while (count >= 8)
            {
                writer.Write((byte)bits);
                bits >>= 8;
                count -= 8;
            }
        }
        if (count != 0) writer.Write((byte)bits);
        var result = output.ToArray();
        if (Read(result).Count != labels.Length) throw new InvalidDataException("PEX español incompleto.");
        return result;
    }
}
