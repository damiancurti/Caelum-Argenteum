// Build the game executable locally, from the verified GZDoom 4.14.2 distribution.
// The upstream binary, code, trademarks, version and licenses are retained.
using System;
using System.IO;
using System.Text;
using System.ComponentModel;
using System.Diagnostics;
using System.Runtime.InteropServices;

internal static class GameIdentity
{
    const string Title = "Caelum Argenteum";
    public const string FileName = Title + ".exe";
    internal const string Digest = "e352e0f9b002adc7052907ae237e26b6ff78315455980b2eb54a35e4fb681d17";

    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern IntPtr BeginUpdateResource(string path, bool replaceAll);
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool UpdateResource(IntPtr file, IntPtr type, IntPtr name, ushort language, byte[] data, uint length);
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool EndUpdateResource(IntPtr file, bool discard);

    static void Write(IntPtr file, int type, int id, byte[] bytes)
    {
        if (!UpdateResource(file, (IntPtr)type, (IntPtr)id, 1033, bytes, (uint)bytes.Length))
            throw new Win32Exception();
    }

    // VERSIONINFO fields are UTF-16, DWORD aligned, with text lengths in code units.
    static byte[] Block(string key, byte[] data, bool text, params byte[][] children)
    {
        using (var stream = new MemoryStream())
        using (var w = new BinaryWriter(stream))
        {
            w.Write((ushort)0);
            w.Write(checked((ushort)(text ? data.Length/2 : data.Length)));
            w.Write((ushort)(text ? 1 : 0));
            w.Write(Encoding.Unicode.GetBytes(key + "\0"));
            while (stream.Position % 4 != 0) w.Write((byte)0);
            w.Write(data);
            foreach (var child in children)
            {
                while (stream.Position % 4 != 0) w.Write((byte)0);
                w.Write(child);
            }
            stream.Position = 0;
            w.Write(checked((ushort)stream.Length));
            return stream.ToArray();
        }
    }

    static byte[] Field(string key, string value)
    {
        return Block(key, Encoding.Unicode.GetBytes(value + "\0"), true);
    }

    static byte[] VersionInfo(FileVersionInfo v)
    {
        var fixedInfo = new MemoryStream();
        var w = new BinaryWriter(fixedInfo);
        w.Write(0xFEEF04BDu); w.Write(0x10000);
        w.Write(v.FileMajorPart << 16 | v.FileMinorPart);
        w.Write(v.FileBuildPart << 16 | v.FilePrivatePart);
        w.Write(v.ProductMajorPart << 16 | v.ProductMinorPart);
        w.Write(v.ProductBuildPart << 16 | v.ProductPrivatePart);
        w.Write(63); w.Write(0); w.Write(0x40004); w.Write(1);
        w.Write(0); w.Write(0); w.Write(0);
        byte[] empty = new byte[0];
        return Block("VS_VERSION_INFO", fixedInfo.ToArray(), false,
            Block("StringFileInfo", empty, true, Block("040904B0", empty, true,
                Field("FileDescription", Title), Field("ProductName", Title),
                Field("FileVersion", v.FileVersion), Field("ProductVersion", v.ProductVersion),
                Field("OriginalFilename", v.OriginalFilename), Field("InternalName", Title),
                Field("Comments", v.FileDescription + " | Caelum Argenteum - Windows icon and description"),
                Field("LegalCopyright", v.LegalCopyright), Field("LegalTrademarks", v.LegalTrademarks))),
            Block("VarFileInfo", empty, true, Block("Translation", new byte[]{9,4,176,4}, false)));
    }

    // The upstream resource group used by the native main window is 101 (en-US).
    public static void Create(string verifiedFolder, string destination)
    {
        string original = Path.Combine(verifiedFolder, "gzdoom.exe");
        File.Copy(original, destination, false);
        byte[] ico = Runtime.Resource("Caelum.ico");
        int count = BitConverter.ToUInt16(ico,4);
        var group = new MemoryStream();
        var writer = new BinaryWriter(group);
        writer.Write(ico,0,6);
        IntPtr handle = BeginUpdateResource(destination, false);
        if (handle == IntPtr.Zero) throw new Win32Exception();
        bool done = false;
        try
        {
            for (int i = 0; i < count; i++)
            {
                int off = 6 + i*16;
                byte[] frame = new byte[BitConverter.ToInt32(ico,off+8)];
                Buffer.BlockCopy(ico,BitConverter.ToInt32(ico,off+12),frame,0,frame.Length);
                writer.Write(ico,off,12);
                writer.Write((ushort)(i+1));
                Write(handle,3,i+1,frame);
            }
            Write(handle,14,101,group.ToArray());
            Write(handle,16,1,VersionInfo(FileVersionInfo.GetVersionInfo(original)));
            done = true;
        }
        finally
        {
            if (!EndUpdateResource(handle,!done) && done) throw new Win32Exception();
        }
    }
}
