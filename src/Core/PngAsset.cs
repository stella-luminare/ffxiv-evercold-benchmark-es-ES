using System.Buffers.Binary;
using System.IO.Compression;

namespace EvercoldEs;

internal static class PngAsset
{
    private static ReadOnlySpan<byte> Signature => [137, 80, 78, 71, 13, 10, 26, 10];

    internal static (int Width, int Height) Dimensions(ReadOnlySpan<byte> png)
    {
        if (png.Length < 33 || !png.StartsWith(Signature) ||
            BinaryPrimitives.ReadUInt32BigEndian(png[8..]) != 13 || !png.Slice(12, 4).SequenceEqual("IHDR"u8))
            throw new InvalidDataException("Cabecera PNG no válida.");

        int width = BinaryPrimitives.ReadInt32BigEndian(png[16..]);
        int height = BinaryPrimitives.ReadInt32BigEndian(png[20..]);
        if (width <= 0 || height <= 0) throw new InvalidDataException("Dimensiones PNG no válidas.");
        return (width, height);
    }

    // Only the bundled, non-interlaced RGBA8 textures are decoded. The launcher
    // keeps its PNG resources unchanged and only uses Dimensions to check layout.
    internal static byte[] DecodeBgra(ReadOnlySpan<byte> png, int expectedHeight, int? expectedWidth)
    {
        var (width, height) = Dimensions(png);
        if (height != expectedHeight || width < 4 || width > 2048 || width % 4 != 0 ||
            (expectedWidth.HasValue && width != expectedWidth.Value))
            throw new InvalidDataException("Dimensiones incorrectas en el rótulo.");
        if (!png.Slice(24, 5).SequenceEqual((ReadOnlySpan<byte>)[8, 6, 0, 0, 0]))
            throw new InvalidDataException("El rótulo debe ser un PNG RGBA de 8 bits sin entrelazar.");

        using var idat = new MemoryStream();
        int offset = 33;
        while (true)
        {
            if (png.Length - offset < 12) throw new InvalidDataException("Falta el final del PNG.");
            int size = BinaryPrimitives.ReadInt32BigEndian(png[offset..]);
            if (size < 0 || size > png.Length - offset - 12) throw new InvalidDataException("Bloque PNG incompleto.");
            var tag = png.Slice(offset + 4, 4);
            if (tag.SequenceEqual("IEND"u8)) break;
            if (tag.SequenceEqual("IDAT"u8)) idat.Write(png.Slice(offset + 8, size));
            offset += size + 12;
        }

        idat.Position = 0;
        using var inflater = new ZLibStream(idat, CompressionMode.Decompress);
        int stride = width * 4;
        var pixels = new byte[checked(stride * height)];
        for (int row = 0; row < height; row++)
        {
            int filter = inflater.ReadByte();
            if ((uint)filter > 4) throw new InvalidDataException("Filtro PNG desconocido.");
            int start = row * stride;
            inflater.ReadExactly(pixels.AsSpan(start, stride));
            if (filter == 0) continue;
            for (int i = start; i < start + stride; i++)
            {
                int left = i >= start + 4 ? pixels[i - 4] : 0;
                int up = row > 0 ? pixels[i - stride] : 0;
                int diagonal = row > 0 && i >= start + 4 ? pixels[i - stride - 4] : 0;
                int prediction = filter switch
                {
                    1 => left,
                    2 => up,
                    3 => (left + up) / 2,
                    _ => Paeth(left, up, diagonal)
                };
                pixels[i] = unchecked((byte)(pixels[i] + prediction));
            }
        }
        if (inflater.ReadByte() != -1) throw new InvalidDataException("Tamaño de píxeles PNG incorrecto.");

        // Unfilter first: the preceding scanline must still be in PNG channel order.
        for (int i = 0; i < pixels.Length; i += 4)
            (pixels[i], pixels[i + 2]) = (pixels[i + 2], pixels[i]);
        return pixels;
    }

    private static int Paeth(int left, int up, int diagonal)
    {
        int p = left + up - diagonal;
        int a = Math.Abs(p - left);
        int b = Math.Abs(p - up);
        int c = Math.Abs(p - diagonal);
        if (a <= b && a <= c) return left;
        return b <= c ? up : diagonal;
    }
}
