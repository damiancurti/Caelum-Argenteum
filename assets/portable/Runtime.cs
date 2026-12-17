// First-run preparation on Windows. Only the two pinned official releases are accepted.
using System;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;

static class Runtime
{
    const string EngineUrl = "https://github.com/ZDoom/gzdoom/releases/download/g4.14.2/gzdoom-4-14-2-windows.zip";
    const string EngineHash = "6d01c5bb48610cebfa9dfd0b7705a1e20bfd56032a74484ac256d8c4e3c51bee";
    const string PythonUrl = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip";
    const string PythonHash = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3";
    const string FileListHash = "5b118bec3f6bda297c59c27cfb7fa9cb120b358b3751ffdfd45b8deec59b9b05";

    static string Sha(byte[] b)
    {
        using (var hash = SHA256.Create())
            return BitConverter.ToString(hash.ComputeHash(b)).Replace("-", "").ToLowerInvariant();
    }

    static byte[] Get(string root, string url, string hash, string label)
    {
        var uri = new Uri(url);
        string file = Path.Combine(root, Path.GetFileName(uri.AbsolutePath));
        byte[] data;
        if (File.Exists(file))
            data = File.ReadAllBytes(file);
        else
        {
            string message = "Para continuar se necesita " + label + ".\n\n¿Querés descargarlo ahora desde "
                + uri.Host + "?\n\nSe verificará su suma SHA-256 y quedará dentro de esta carpeta. No se instala en Windows."
                + "\n\nPara prepararlo sin conexión, copiá el archivo oficial junto al lanzador y volvé a abrirlo.\n" + Path.GetFileName(file);
            if (MessageBox.Show(message, "Caelum Argenteum", MessageBoxButtons.YesNo, MessageBoxIcon.Information)
                != DialogResult.Yes) throw new OperationCanceledException();
            ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
            using (WebClient client = new WebClient())
            {
                client.Headers["User-Agent"] = "Caelum-Argenteum-Portable";
                try { data = client.DownloadData(uri); }
                catch (WebException ex) { throw new IOException("No se pudo descargar " + label + ".\n" + ex.Message
                    + "\n\nTambién podés descargar el ZIP oficial y colocarlo junto al lanzador.\n" + url); }
            }
        }
        if (Sha(data) != hash) throw new InvalidDataException(
            "La suma SHA-256 no coincide con la del archivo oficial. No se extrajo el archivo.\n" + url);
        return data;
    }

    static void Extract(byte[] data, string folder)
    {
        using (var stream = new MemoryStream(data, false))
        using (var archive = new ZipArchive(stream, ZipArchiveMode.Read))
            archive.ExtractToDirectory(folder);
    }

    // Accept only official files with matching hashes. Never copy local IWADs,
    // configuration, mods, or any unlisted content from an installed engine.
    static bool UseInstalled(string root, string next)
    {
        string table = Path.Combine(root, "Herramientas", "GZDoom.sha256");
        if (!File.Exists(table) || Sha(File.ReadAllBytes(table)) != FileListHash) return false;
        string[] manifest = File.ReadAllLines(table);
        foreach (var parent in new[] {Environment.SpecialFolder.ProgramFilesX86, Environment.SpecialFolder.ProgramFiles})
        {
            string folder = Path.Combine(Environment.GetFolderPath(parent), "GZDoom");
            if (!Directory.Exists(folder)) continue;
            bool valid = true;
            foreach (string row in manifest)
            {
                string original = Path.Combine(folder, row.Substring(66));
                if (!File.Exists(original) || Sha(File.ReadAllBytes(original)) != row.Substring(0,64)) { valid = false; break; }
            }
            if (!valid) continue;
            foreach (string row in manifest)
            {
                string destination = Path.Combine(next, row.Substring(66));
                Directory.CreateDirectory(Path.GetDirectoryName(destination));
                var contents = File.ReadAllBytes(Path.Combine(folder, row.Substring(66)));
                if (Sha(contents) != row.Substring(0,64)) throw new InvalidDataException("Cambió un archivo del motor.");
                File.WriteAllBytes(destination, contents);
            }
            return true;
        }
        return false;
    }

    public static void EnsureEngine(string root, string directory)
    {
        if (Directory.Exists(directory)) return;
        string next = directory + "-" + Guid.NewGuid().ToString("N");
        if (File.Exists(Path.Combine(root,"gzdoom-4-14-2-windows.zip")) || !UseInstalled(root, next))
            Extract(Get(root, EngineUrl, EngineHash, "GZDoom 4.14.2 para Windows (21 MB)"), next);
        Directory.Move(next, directory);
    }

    public static string EnsurePython(string root)
    {
        string directory = Path.Combine(root,"Python");
        if (!Directory.Exists(directory))
        {
            string next = directory + "-" + Guid.NewGuid().ToString("N");
            Extract(Get(root, PythonUrl, PythonHash, "Python 3.12.10 portable (11 MB) para los modos adicionales"), next);
            File.WriteAllText(Path.Combine(next, "python312._pth"), "python312.zip\r\n.\r\n..\\Juego\r\n", Encoding.ASCII);
            Directory.Move(next, directory);
        }
        return Path.Combine(directory,"python.exe");
    }
}
