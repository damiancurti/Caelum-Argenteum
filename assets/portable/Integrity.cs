// The official launch path never accepts a local inventory as its own authority.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;

partial class Updates
{
    public bool Ready { get; private set; }
    public string Bulletin { get; private set; }
    public bool Offline { get; private set; }

    public string LocalVersion
    {
        get
        {
            if (!Directory.Exists(game)) return null;
            Ordinary(game);
            if (!File.Exists(Path.Combine(game, "DELIVERY.json"))) return null;
            try { return Current; }
            catch (InvalidDataException) { return null; }
            catch (ArgumentException) { return null; }
            catch (InvalidOperationException) { return null; }
            catch (OverflowException) { return null; }
            catch (FormatException) { return null; }
        }
    }

    static void Conflict(string path)
    {
        throw new InvalidDataException("Archivo no autorizado en la instalación oficial.\n" + path +
            "\n\nMovelo fuera de la carpeta del juego y volvé a verificar. El lanzador no lo eliminó.");
    }

    internal static void ExactFiles(string folder, IEnumerable<string> relative)
    {
        if (!Directory.Exists(folder)) return;
        var known = new HashSet<string>(relative.Select(n => Path.Combine(folder, n.Replace('/', '\\'))),
                                        StringComparer.OrdinalIgnoreCase);
        foreach (string file in Tree(folder)) if (!known.Contains(file)) Conflict(file);
    }

    void CheckGameFiles(Inventory index)
    {
        ExactFiles(game, index.files.Select(row => row.path).Concat(new[] { IconName }));
    }

    // Saves and multiplayer sessions contain legitimate generated content. Check
    // active search directories only. Do not scan personal folders or backups.
    internal void CheckOverrides()
    {
        foreach (string dir in new[] {root, Path.Combine(root, "Datos")})
        {
            if (!Directory.Exists(dir)) continue;
            Ordinary(dir);
            foreach (string file in Directory.GetFiles(dir))
            {
                string name = Path.GetFileName(file);
                if (dir == root && Runtime.OfficialZip(name)) continue;
                if (Regex.IsMatch(name, @"(?:\.(?:i?wad|pwad|i?pk[347]|pkz|pke|ipkz|deh|bex|zip|7z|dll|zsc|zs)$|^autoexec\.cfg$|^(?:gameinfo|zscript|decorate|mapinfo|loadacs)(?:\.txt)?$)", RegexOptions.IgnoreCase))
                    Conflict(file);
            }
            foreach (string folder in Directory.GetDirectories(dir))
            {
                string name = Path.GetFileName(folder);
                if (!Regex.IsMatch(name, @"^(?:autoload|mods?|skins|.*\.(?:i?pk[347]|wad))$", RegexOptions.IgnoreCase)) continue;
                Ordinary(folder);
                if (Directory.EnumerateFileSystemEntries(folder).Any()) Conflict(folder);
            }
        }
        foreach (string name in new[] { "gzdoom.ini", "multiplayer.ini" })
        {
            string path = Path.Combine(root, "Datos", name);
            if (!File.Exists(path)) continue;
            Ordinary(path);
            bool external = false, startup = false;
            foreach (string line in File.ReadLines(path))
            {
                string value = line.Trim();
                if (value.StartsWith("["))
                {
                    startup = Regex.IsMatch(value, @"^\[\s*(?:[^\]]+\.)?AutoExec\s*\]", RegexOptions.IgnoreCase);
                    external = startup || Regex.IsMatch(value, @"^\[\s*(?:[^\]]+\.)?AutoLoad\s*\]", RegexOptions.IgnoreCase);
                }
                else if (external && Regex.IsMatch(value, @"^Path\s*=\s*\S", RegexOptions.IgnoreCase))
                {
                    // GZDoom writes this placeholder on clean exit. Motor must
                    // still match the official manifest and contain no autoexec.
                    if (startup && String.Equals(value, "Path=$PROGDIR/autoexec.cfg",
                            StringComparison.OrdinalIgnoreCase)) continue;
                    Conflict(path + "\n" + value);
                }
            }
        }
    }

    string CachePath(string version)
    {
        Compare(version,version);
        string directory = Path.Combine(root, "Verificacion");
        Directory.CreateDirectory(directory);
        Ordinary(directory);
        string file = Path.Combine(directory, version + ".dat");
        if (File.Exists(file)) Ordinary(file);
        return file;
    }

    // Windows protects the verified publication across offline launches. On a
    // different PC/account the next online check enrolls the portable again.
    static byte[] Embedded(string version)
    {
        string name = "official-" + version + ".json";
        return typeof(Updates).Assembly.GetManifestResourceInfo(name) == null ? null : Runtime.Resource(name);
    }

    void Remember(Inventory index, byte[] raw)
    {
        byte[] pinned = Embedded(index.version);
        if (pinned != null)
        {
            var known = json.Deserialize<Inventory>(Encoding.UTF8.GetString(pinned));
            Require(SameRelease(index, known), "El índice no coincide con la edición incluida en el lanzador.");
            return;
        }
        string file = CachePath(index.version);
        if (File.Exists(file))
        {
            try { if (SameRelease(Trusted(index.version), index)) return; }
            catch (InvalidDataException) { /* Replace an invalid record after official verification. */ }
        }
        byte[] data = ProtectedData.Protect(raw, null, DataProtectionScope.CurrentUser);
        string next = file + "." + Id();
        File.WriteAllBytes(next, data);
        if (File.Exists(file)) File.Replace(next, file, null);
        else File.Move(next, file);
    }

    Inventory Trusted(string version)
    {
        Require(version != null, "Conectate a Internet para instalar o reparar el juego.");
        byte[] pinned = Embedded(version);
        if (pinned != null)
        {
            var known = json.Deserialize<Inventory>(Encoding.UTF8.GetString(pinned));
            Validate(known, true);
            Require(known.version == version, "El índice integrado no corresponde a la versión.");
            return known;
        }
        string file = CachePath(version);
        Require(File.Exists(file), "Se necesita conexión para validar esta versión por primera vez.");
        byte[] raw;
        try { raw = ProtectedData.Unprotect(File.ReadAllBytes(file), null, DataProtectionScope.CurrentUser); }
        catch (CryptographicException)
        {
            throw new InvalidDataException("Conectate a Internet para renovar la verificación de este equipo.");
        }
        Inventory index = json.Deserialize<Inventory>(Encoding.UTF8.GetString(raw));
        Validate(index, true);
        Require(index.version == version, "El registro local corresponde a otra versión.");
        return index;
    }

    void Runtimes()
    {
        foreach (bool python in new[] {false,true})
        {
            Token.ThrowIfCancellationRequested();
            Status(python ? "Preparando Python para perfiles y multijugador" : "Preparando GZDoom 4.14.2", 0, 0);
            Runtime.Ensure(root, python, Fetch);
        }
    }

    Inventory KnownEdition(string version)
    {
        try { return Trusted(version); }
        catch (InvalidDataException)
        {
            Compare(version, version);
            byte[] raw = null;
            Fetch(Releases + "/tags/v" + version, s => raw = Metadata(s));
            return OfficialIndex(json.Deserialize<Publication>(Encoding.UTF8.GetString(raw)), version);
        }
    }

    static bool SameRelease(Inventory index, Inventory other)
    {
        return index.version == other.version && index.files.Length == other.files.Length &&
            index.files.All(file => other.files.Any(f => f.path == file.path &&
                f.sha256 == file.sha256 && f.bytes == file.bytes));
    }

    public UpdatePlan LocalOfficial(string path)
    {
        var plan = Local(path);
        if (plan == null) return null;
        var index = KnownEdition(plan.Index.version);
        Require(SameRelease(index, plan.Index),
            "El paquete local no coincide con la edición oficial.");
        return plan;
    }

    public void RestoreOfficial(string previous)
    {
        Require(Backups().ContainsKey(previous), "Respaldo inexistente.");
        CheckInstalled(previous, KnownEdition(Installed(previous).version));
        Restore(previous);
        VerifyForPlay();
    }

    void CheckInstalled(string folder, Inventory index)
    {
        ExactFiles(folder, index.files.Select(f => f.path).Concat(new[] {IconName}));
        long done = 0, total = index.files.Sum(row => row.bytes);
        foreach (GameFile row in index.files)
        {
            Token.ThrowIfCancellationRequested();
            Require(Matches(folder, row, done, total),
                "Falta o cambió " + row.path + ". Usá Verificar y reparar con conexión.");
            done += row.bytes;
        }
    }

    public void VerifyForPlay()
    {
        Ready = false;
        CheckOverrides();
        CheckInstalled(game, Trusted(LocalVersion));
        Runtimes();
        Ready = true;
    }

    // A shared connection can exhaust the anonymous GitHub API quota even
    // while official release downloads work. Bootstrap only the newest edition
    // whose full inventory was embedded when the launcher was built.
    Inventory BootstrapEdition()
    {
        string newest = null;
        foreach (string name in typeof(Updates).Assembly.GetManifestResourceNames())
        {
            var match = Regex.Match(name, @"^official-(\d+\.\d+\.\d+[a-z]?)\.json$");
            if (!match.Success) continue;
            string version = match.Groups[1].Value;
            if (newest == null || Compare(version, newest) > 0) newest = version;
        }
        return Trusted(newest);
    }

    public void Automatic(bool useDeltas)
    {
        Ready = false;
        Offline = false;
        Bulletin = "";
        CheckOverrides();
        Status("Consultando la edición oficial en GitHub", 0, 0);
        Publication release;
        try { release = Latest(); }
        catch (Exception error)
        {
            if (Token.IsCancellationRequested || !(error is WebException || error is IOException)) throw;
            if (LocalVersion == null)
            {
                var known = BootstrapEdition();
                CheckGameFiles(known);
                Bulletin = "Instalación verificada con el inventario oficial incluido en el lanzador. " +
                    "Las novedades se comprobarán en la próxima conexión.\r\n" + error.Message;
                Install(Plan(known, Bulletin, null));
                VerifyForPlay();
                return;
            }
            Offline = true;
            Bulletin = "No se pudo consultar GitHub. Se verificó la última instalación conocida.\r\n" + error.Message;
            var previous = Trusted(LocalVersion);
            CheckGameFiles(previous);
            var repair = Plan(previous, Bulletin, null, true);
            if (repair.Needed.Count != 0) Install(repair);
            Runtimes();
            CheckOverrides();
            Ready = true;
            return;
        }
        Require(release != null, "Todavía no hay una edición estable disponible.");
        Bulletin = release.body;
        if (LocalVersion != null && Compare(release.tag_name.Substring(1), LocalVersion) < 0)
        {
            VerifyForPlay();
            return;
        }
        try
        {
            var plan = Published(release, false, useDeltas, true);
            if (plan != null) Install(plan);
        }
        catch (WebException error)
        {
            if (Token.IsCancellationRequested || LocalVersion == null) throw;
            Offline = true;
            Bulletin = "La descarga se interrumpió. Se conservó la versión verificada.\r\n" + error.Message;
            VerifyForPlay();
            return;
        }
        Runtimes();
        CheckOverrides();
        Ready = true;
    }
}
