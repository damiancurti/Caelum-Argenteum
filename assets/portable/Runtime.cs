// First-run preparation on Windows. Only the two pinned official releases are accepted.
using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

static class Runtime
{
    const string EngineUrl = "https://github.com/ZDoom/gzdoom/releases/download/g4.14.2/gzdoom-4-14-2-windows.zip";
    const string EngineHash = "6d01c5bb48610cebfa9dfd0b7705a1e20bfd56032a74484ac256d8c4e3c51bee";
    internal const string PythonUrl = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip";
    const string PythonHash = "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3";

    static string Sha(byte[] b)
    {
        using (var hash = SHA256.Create())
            return BitConverter.ToString(hash.ComputeHash(b)).Replace("-", "").ToLowerInvariant();
    }

    public static byte[] Resource(string name)
    {
        using (var input = typeof(Runtime).Assembly.GetManifestResourceStream(name))
        using (var buffer = new MemoryStream())
        {
            if (input == null) throw new InvalidDataException("El lanzador está incompleto. Falta " + name);
            input.CopyTo(buffer);
            return buffer.ToArray();
        }
    }

    static string[] Manifest(bool python)
    {
        return Encoding.ASCII.GetString(Resource(python ? "Python.sha256" : "GZDoom.sha256"))
            .Split(new[] {'\r','\n'}, StringSplitOptions.RemoveEmptyEntries);
    }

    public static bool OfficialZip(string name)
    {
        return String.Equals(name, Path.GetFileName(EngineUrl), StringComparison.OrdinalIgnoreCase)
            || String.Equals(name, Path.GetFileName(PythonUrl), StringComparison.OrdinalIgnoreCase);
    }

    static byte[] Get(string root, string url, string hash, Action<string,Action<Stream>> fetch)
    {
        string file = Path.Combine(root, Path.GetFileName(url));
        byte[] data = null;
        if (File.Exists(file))
        {
            Updates.Ordinary(file);
            data = File.ReadAllBytes(file);
        }
        else fetch(url, source => {
            using (var buffer = new MemoryStream())
            {
                source.CopyTo(buffer);
                data = buffer.ToArray();
            }
        });
        if (Sha(data) != hash) throw new InvalidDataException(
            "El archivo no coincide con la distribución oficial. No se extrajo.\n" + url);
        return data;
    }

    static bool Intact(string folder, string[] manifest, bool game = false)
    {
        var expected = new System.Collections.Generic.List<string>(Array.ConvertAll(manifest, row => row.Substring(66)));
        if (game) expected.Add(GameIdentity.FileName);
        Updates.ExactFiles(folder, expected);
        foreach (string row in manifest)
        {
            string path = Path.Combine(folder, row.Substring(66));
            if (!File.Exists(path) || Sha(File.ReadAllBytes(path)) != row.Substring(0,64))
                return false;
        }
        return true;
    }

    // Only copy the known files of an installed GZDoom. Leave IWADs and user content behind.
    static bool UseInstalled(string next, string[] manifest)
    {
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
                File.Copy(Path.Combine(folder, row.Substring(66)), destination);
            }
            return true;
        }
        return false;
    }

    // Only prepare a copy after every upstream file passes verification.
    // A previous installation can acquire the new identity completely offline.
    static void PrepareGame(string folder)
    {
        string target = Path.Combine(folder, GameIdentity.FileName);
        if (File.Exists(target) && Sha(File.ReadAllBytes(target)) == GameIdentity.Digest) return;
        string root = Path.GetDirectoryName(folder);
        string id = Guid.NewGuid().ToString("N");
        string stage = Path.Combine(root, "Identidad-" + id + ".tmp");
        GameIdentity.Create(folder, stage);
        if (Sha(File.ReadAllBytes(stage)) != GameIdentity.Digest)
            throw new InvalidDataException("No se pudo verificar el ejecutable de Caelum Argenteum.");
        if (File.Exists(target))
            File.Replace(stage, target, Path.Combine(root, "Identidad-anterior-" + id + ".bak"));
        else File.Move(stage, target);
    }

    public static void Ensure(string root, bool python, Action<string,Action<Stream>> fetch)
    {
        string directory = Path.Combine(root, python ? "Python" : "Motor");
        string[] manifest = Manifest(python);
        if (!Directory.Exists(directory) || !Intact(directory, manifest, !python))
        {
            string next = directory + "-" + Guid.NewGuid().ToString("N");
            if (python || File.Exists(Path.Combine(root, Path.GetFileName(EngineUrl))) || !UseInstalled(next, manifest))
            {
                byte[] data = Get(root, python ? PythonUrl : EngineUrl, python ? PythonHash : EngineHash, fetch);
                using (var stream = new MemoryStream(data, false))
                using (var archive = new ZipArchive(stream, ZipArchiveMode.Read))
                    archive.ExtractToDirectory(next);
                if (python)
                    File.WriteAllText(Path.Combine(next, "python312._pth"), "python312.zip\r\n.\r\n..\\Juego\r\n", Encoding.ASCII);
            }
            if (!Intact(next, manifest)) throw new InvalidDataException("La descarga del componente está incompleta.");
            if (!python) PrepareGame(next);
            string prior = directory + "-anterior-" + Guid.NewGuid().ToString("N");
            if (Directory.Exists(directory)) Directory.Move(directory, prior);
            try { Directory.Move(next, directory); }
            catch
            {
                if (!Directory.Exists(directory) && Directory.Exists(prior)) Directory.Move(prior, directory);
                throw;
            }
        }
        else if (!python) PrepareGame(directory);
    }
}
