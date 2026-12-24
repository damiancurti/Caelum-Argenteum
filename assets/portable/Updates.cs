// Windows portable updater. Only the game tree is replaceable.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Web.Script.Serialization;

sealed class GameFile
{
    public string path { get; set; }
    public string sha256 { get; set; }
    public long bytes { get; set; }
    public string Asset { get { return path.Replace("/", "--"); } }
}

sealed class Inventory
{
    public int schema { get; set; }
    public string version { get; set; }
    public string variant { get; set; }
    public bool engine_bundled { get; set; }
    public bool commercial_iwad_required { get; set; }
    public GameFile[] files { get; set; }
}

sealed class PublishedAsset
{
    public string name { get; set; }
    public string digest { get; set; }
    public long size { get; set; }
}

sealed class Publication
{
    public string tag_name { get; set; }
    public string body { get; set; }
    public bool draft { get; set; }
    public bool prerelease { get; set; }
    public PublishedAsset[] assets { get; set; }
}

sealed class UpdatePlan
{
    public Inventory Index;
    public string Notes, LocalDirectory, Previous;
    public HashSet<string> Needed = new HashSet<string>();
    public bool Repair;
    public Dictionary<string, PublishedAsset> Patches = new Dictionary<string, PublishedAsset>();
    public long Bytes { get { return Index.files.Where(f => Needed.Contains(f.path)).Sum(f =>
        Patches.ContainsKey(f.path) ? Patches[f.path].size : f.bytes); } }
}

partial class Updates
{
    public const string IndexName = "caelum-update-v1.json";
    const string Repo = "damiancurti/Caelum-Argenteum";
    const string Releases = "https://api.github.com/repos/" + Repo + "/releases";
    const string Downloads = "https://github.com/" + Repo + "/releases/download/v";
    const string IconName = "Caelum Argenteum.ico";
    const int MetadataLimit = 1024 * 1024;
    static readonly string[] Required = {
        "caelum_argenteum.ipk3", "caelum_art.pk3", "caelum_appearance.pk3",
        "LICENSE.md", "MANIFEST.json", "ORIGINS.json", "PLAYER_GUIDE.txt",
        "caelum_standalone.py", "caelum_session_menu.py"
    };
    readonly string root, game, swap, history;
    readonly JavaScriptSerializer json = new JavaScriptSerializer();
    public CancellationToken Token;
    public Action<string, long, long> Status = delegate {};

    public Updates(string directory)
    {
        root = Path.GetFullPath(directory);
        game = Path.Combine(root, "Juego");
        swap = Path.Combine(root, "Cambio");
        history = Path.Combine(root, "Respaldos");
    }

    static void Require(bool valid, string message)
    {
        if (!valid) throw new InvalidDataException(message);
    }

    internal static void Ordinary(string path)
    {
        Require((File.GetAttributes(path) & FileAttributes.ReparsePoint) == 0,
                "No se admiten enlaces en esta operación. Revisá " + path);
    }

    public FileStream Lock()
    {
        try { return File.Open(Path.Combine(root, "Uso.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
        catch (IOException) { throw new IOException("Cerrá el otro lanzador o la partida abierta antes de continuar."); }
    }

    static string Id() { return DateTime.UtcNow.ToString("yyyyMMdd-HHmmss-fffffff") + "-" + Guid.NewGuid().ToString("N"); }

    // If interrupted between the two renames, restore the old game before doing anything else.
    public void Recover()
    {
        if (!Directory.Exists(swap)) return;
        Ordinary(swap);
        string previous = Path.Combine(swap, "Juego");
        if (Directory.Exists(previous))
        {
            Ordinary(previous);
            if (!Directory.Exists(game)) Directory.Move(previous, game);
            else
            {
                Directory.CreateDirectory(history);
                Ordinary(history);
                Directory.Move(swap, Path.Combine(history, Id()));
                return;
            }
        }
        Directory.Move(swap, Path.Combine(root, "Interrumpido-" + Id()));
    }

    public static int Compare(string left, string right)
    {
        Func<string, Version> parse = delegate(string input) {
            var m = Regex.Match(input ?? "", @"^(\d+\.\d+\.\d+)([a-z]?)\z");
            Require(m.Success, "Versión no válida.");
            string suffix = m.Groups[2].Value;
            return new Version(m.Groups[1].Value + "." + (suffix == "" ? 0 : suffix[0] - 'a' + 1));
        };
        return parse(left).CompareTo(parse(right));
    }

    static void Validate(Inventory list, bool update)
    {
        Require(list != null && list.schema == 1 && list.files != null && list.files.Length > 0,
                "Formato de actualización incompatible.");
        Compare(list.version, list.version);
        var names = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var assets = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (GameFile row in list.files)
        {
            Require(row != null && Regex.IsMatch(row.path ?? "",
                     @"^(?:assets/(?:campaign|profiles)/)?[A-Za-z0-9_][A-Za-z0-9_.-]*\.(?:pk3|ipk3|py|ps1|md|zs|zip|json|txt)\z")
                     && !Regex.IsMatch(Path.GetFileName(row.path), @"^(?:con|prn|aux|nul|lpt[0-9]|com[0-9])\.", RegexOptions.IgnoreCase)
                     && names.Add(row.path) && assets.Add(row.Asset) && row.Asset != IndexName
                     && row.bytes > 0 && row.bytes <= Int32.MaxValue
                     && Regex.IsMatch(row.sha256 ?? "", @"^[a-f0-9]{64}\z"),
                    "Nombre, tamaño o firma de archivo inválido.");
        }
        Require(Required.All(names.Contains) && names.Contains("DELIVERY.json") == update &&
                names.Contains("SHA256SUMS.txt") == update, "El paquete está incompleto.");
        if (!update)
            Require(list.variant == "current" && !list.engine_bundled && !list.commercial_iwad_required,
                    "Se requiere una edición portable estándar.");
    }

    Inventory Installed(string folder)
    {
        Ordinary(folder);
        string file = Path.Combine(folder, "DELIVERY.json");
        Ordinary(file);
        var info = json.Deserialize<Inventory>(File.ReadAllText(file));
        Validate(info, false);
        return info;
    }

    public string Current { get { return Installed(game).version; } }

    public string LocalReport()
    {
        // Only fixed labels and numeric observations. Never read logs, settings or saved games.
        var info = Installed(game);
        var report = new System.Text.StringBuilder("Caelum Argenteum\r\n");
        report.AppendLine("Juego " + info.version);
        report.AppendLine("Windows " + Environment.OSVersion.Version);
        report.AppendLine("64 bits " + (Environment.Is64BitOperatingSystem ? "sí" : "no"));
        report.AppendLine("Procesadores lógicos " + Environment.ProcessorCount);
        string engine = Path.Combine(root, "Motor", GameIdentity.FileName);
        if (File.Exists(engine))
        {
            var v = System.Diagnostics.FileVersionInfo.GetVersionInfo(engine);
            report.AppendFormat("Motor {0}.{1}.{2}\r\n", v.FileMajorPart, v.FileMinorPart, v.FileBuildPart);
        }
        else report.AppendLine("Motor pendiente");
        foreach (var name in Required)
        {
            var row = info.files.First(f => f.path == name);
            string file = Path.Combine(game, name);
            report.AppendFormat("{0}    {1} / {2} bytes\r\n", name, File.Exists(file) ? new FileInfo(file).Length : 0, row.bytes);
        }
        report.AppendLine("El tamaño no verifica el contenido. Para eso usá Verificar y reparar.");
        return report.ToString();
    }

    // Network locations are derived from the pinned public repository, never from a manifest URL.
    protected virtual void Fetch(string url, Action<Stream> read)
    {
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12;
        Uri uri = new Uri(url);
        for (int hop = 0; hop < 5; hop++)
        {
            Token.ThrowIfCancellationRequested();
            Require(uri.Scheme == "https" && uri.IsDefaultPort && uri.UserInfo == "" &&
                    (uri.Host == "api.github.com" || uri.Host == "github.com" ||
                     uri.Host.EndsWith(".githubusercontent.com", StringComparison.Ordinal) ||
                     uri.AbsoluteUri == Runtime.PythonUrl),
                    "Destino de descarga no autorizado.");
            var request = (HttpWebRequest)WebRequest.Create(uri);
            request.UserAgent = "Caelum-Argenteum-Portable";
            request.AllowAutoRedirect = false;
            request.Timeout = 30000;
            request.ReadWriteTimeout = 60000;
            request.Headers[HttpRequestHeader.CacheControl] = "no-cache";
            using (Token.Register(request.Abort))
            using (var response = (HttpWebResponse)request.GetResponse())
            {
                if ((int)response.StatusCode >= 300 && (int)response.StatusCode < 400)
                {
                    uri = new Uri(uri, response.Headers["Location"]);
                    continue;
                }
                Require(response.StatusCode == HttpStatusCode.OK, "Respuesta inesperada del servidor.");
                using (var source = response.GetResponseStream()) read(source);
                return;
            }
        }
        throw new IOException("Demasiadas redirecciones.");
    }

    static byte[] Metadata(Stream source)
    {
        using (var dest = new MemoryStream())
        {
            var block = new byte[16384];
            int count;
            while ((count = source.Read(block, 0, block.Length)) > 0)
            {
                Require(dest.Length + count <= MetadataLimit, "El índice es demasiado grande.");
                dest.Write(block, 0, count);
            }
            return dest.ToArray();
        }
    }

    static string Hex(byte[] value) { return BitConverter.ToString(value).Replace("-", "").ToLowerInvariant(); }

    public Publication Latest()
    {
        byte[] raw = null;
        try { Fetch(Releases + "/latest", s => raw = Metadata(s)); }
        catch (WebException ex)
        {
            using (var response = ex.Response as HttpWebResponse)
            {
                if (response != null && ((int)response.StatusCode == 429 ||
                    (response.StatusCode == HttpStatusCode.Forbidden && response.Headers["X-RateLimit-Remaining"] == "0")))
                {
                    long stamp;
                    string retry = Int64.TryParse(response.Headers["X-RateLimit-Reset"], out stamp) && stamp > 0 && stamp < 253402300800L
                        ? new DateTime(1970,1,1,0,0,0,DateTimeKind.Utc).AddSeconds(stamp).ToLocalTime().AddMinutes(1).ToString("dd/MM HH:mm") : "más tarde";
                    throw new IOException("GitHub limitó las consultas desde esta red. Volvé a intentar " + retry + ". Podés jugar sin conexión.");
                }
                if (response == null || response.StatusCode != HttpStatusCode.NotFound) throw;
            }
            // Distinguish an empty public channel from an unavailable repository.
            Fetch(Releases + "?per_page=1", s => raw = Metadata(s));
            json.Deserialize<Publication[]>(Encoding.UTF8.GetString(raw));
            return null;
        }
        var release = json.Deserialize<Publication>(Encoding.UTF8.GetString(raw));
        Require(!release.draft && !release.prerelease && release.assets != null &&
                (release.tag_name ?? "").StartsWith("v"), "Versión de GitHub no compatible.");
        Compare(release.tag_name.Substring(1), release.tag_name.Substring(1));
        return release;
    }

    public UpdatePlan Online(bool repair = false, bool useDeltas = true)
    {
        return Published(Latest(), repair, useDeltas, false);
    }

    UpdatePlan Published(Publication release, bool repair, bool useDeltas, bool automatic)
    {
        if (release == null) return null;
        string version = release.tag_name.Substring(1);
        string current = LocalVersion;
        int comparison = current == null ? 1 : Compare(version, current);
        if (automatic) repair = comparison == 0;
        if (repair && comparison != 0)
            throw new InvalidDataException("Solo se puede reparar la edición estable instalada. Buscá actualizaciones.");
        if (comparison < 0 || (!repair && comparison == 0)) return null;
        var index = OfficialIndex(release, version);
        if (automatic) CheckGameFiles(index);
        var plan = Plan(index, release.body, null, repair);
        if (repair) return plan.Needed.Count > 0 ? plan : null;
        if (useDeltas && current != null)
        {
            foreach (var old in Installed(game).files)
            {
                if (!plan.Needed.Contains(old.path) ||
                    !(old.path == "caelum_argenteum.ipk3" || old.path == "caelum_art.pk3" || old.path == "caelum_appearance.pk3")) continue;
                var row = index.files.Single(f => f.path == old.path);
                var patch = release.assets.SingleOrDefault(a => a.name == "delta-v1-" + old.sha256 + "-" + row.Asset + ".bin");
                if (patch != null && patch.size > 0 && patch.size < row.bytes &&
                    Regex.IsMatch(patch.digest ?? "", @"^sha256:[a-f0-9]{64}\z") && Matches(game, old, 0, old.bytes))
                    plan.Patches.Add(old.path, patch);
            }
        }
        return plan;
    }

    Inventory OfficialIndex(Publication release, string version)
    {
        Require(release != null && !release.draft && !release.prerelease && release.tag_name == "v" + version,
                "La edición no está publicada como estable.");
        byte[] raw = null;
        var asset = release.assets.SingleOrDefault(f => f.name == IndexName);
        Require(asset != null && asset.size > 0 && asset.size <= MetadataLimit,
                "La publicación todavía no incluye el índice de actualización.");
        Fetch(Downloads + version + "/" + IndexName, s => raw = Metadata(s));
        using (var sha = SHA256.Create())
            Require(raw.Length == asset.size && asset.digest == "sha256:" + Hex(sha.ComputeHash(raw)),
                    "El índice no coincide con la firma SHA-256 de GitHub.");
        var index = json.Deserialize<Inventory>(Encoding.UTF8.GetString(raw));
        Validate(index, true);
        Require(index.version == version, "El índice pertenece a otra publicación.");
        foreach (var row in index.files)
            Require(release.assets.Any(a => a.name == row.Asset && a.size == row.bytes &&
                    a.digest == "sha256:" + row.sha256), "Falta el archivo verificado " + row.Asset);
        Remember(index, raw);
        return index;
    }

    public UpdatePlan Local(string file)
    {
        byte[] raw;
        using (var source = File.OpenRead(file)) raw = Metadata(source);
        var index = json.Deserialize<Inventory>(Encoding.UTF8.GetString(raw));
        Validate(index, true);
        return Plan(index, "Actualización local desde " + Path.GetDirectoryName(file), Path.GetDirectoryName(file));
    }

    static IEnumerable<string> Tree(string path)
    {
        Ordinary(path);
        foreach (string file in Directory.GetFiles(path)) { Ordinary(file); yield return file; }
        foreach (string child in Directory.GetDirectories(path))
            foreach (string file in Tree(child)) yield return file;
    }

    // Bound transfers by the advertised length, including streams with no Content-Length.
    string Transfer(Stream source, Stream dest, long size, string label, long done, long total)
    {
        using (var sha = new SHA256Cng())
        {
            byte[] buffer = new byte[1024 * 1024];
            long written = 0;
            int count;
            while ((count = source.Read(buffer, 0, buffer.Length)) != 0)
            {
                Token.ThrowIfCancellationRequested();
                written += count;
                Require(written <= size, "El archivo excede el tamaño indicado.");
                if (dest != null) dest.Write(buffer, 0, count);
                sha.TransformBlock(buffer, 0, count, buffer, 0);
                Status(label, done + written, total);
            }
            Require(written == size, "Archivo incompleto. Se conservó la instalación.");
            sha.TransformFinalBlock(new byte[0], 0, 0);
            return Hex(sha.Hash);
        }
    }

    bool Matches(string folder, GameFile row, long done, long total)
    {
        string file = Path.Combine(folder, row.path);
        if (!File.Exists(file) || new FileInfo(file).Length != row.bytes) return false;
        using (var stream = File.OpenRead(file))
            return Transfer(stream, null, row.bytes, "Verificando " + row.path, done, total) == row.sha256;
    }

    UpdatePlan Plan(Inventory list, string notes, string local, bool repair = false)
    {
        string previous = LocalVersion;
        if (previous != null && !repair && Compare(list.version, previous) <= 0) return null;
        // Reject redirected parents before looking up individual game files.
        if (Directory.Exists(game)) Tree(game).Count();
        var plan = new UpdatePlan { Index = list, Notes = notes, LocalDirectory = local, Previous = previous, Repair = repair };
        long done = 0, total = list.files.Sum(f => f.bytes);
        foreach (GameFile row in list.files)
        {
            Token.ThrowIfCancellationRequested();
            if (!Matches(game, row, done, total)) plan.Needed.Add(row.path);
            done += row.bytes;
        }
        return plan;
    }

    void Verify(string folder, bool deep)
    {
        Tree(folder).Count();
        var info = Installed(folder);
        var sums = info.files.ToDictionary(f => f.path, f => f.sha256);
        using (var sha = SHA256.Create())
            sums.Add("DELIVERY.json", Hex(sha.ComputeHash(File.ReadAllBytes(Path.Combine(folder, "DELIVERY.json")))));
        // Path sorting is platform-dependent in build_release.py. Match exact lines once each.
        var expected = sums.Select(p => p.Value + "  " + p.Key).OrderBy(s => s, StringComparer.Ordinal);
        var actual = File.ReadAllLines(Path.Combine(folder, "SHA256SUMS.txt")).OrderBy(s => s, StringComparer.Ordinal);
        Require(expected.SequenceEqual(actual),
                "El inventario de la versión está dañado.");
        long done = 0, total = info.files.Sum(f => f.bytes);
        foreach (GameFile row in info.files)
        {
            Token.ThrowIfCancellationRequested();
            if (deep) Require(Matches(folder, row, done, total), "No se pudo verificar " + row.path);
            done += row.bytes;
        }
    }

    void Space(long required)
    {
        string drive = Path.GetPathRoot(root);
        if (drive.StartsWith(@"\\")) return;
        Require(new DriveInfo(drive).AvailableFreeSpace >= required,
                "Falta espacio para preparar el juego y respaldar tus datos.");
    }

    void Activate(string staged)
    {
        if (!Directory.Exists(game))
        {
            Token.ThrowIfCancellationRequested();
            Directory.Move(staged, game);
            return;
        }
        string data = Path.Combine(root, "Datos");
        Directory.CreateDirectory(history);
        Ordinary(history);
        if (Directory.Exists(data)) Space(Tree(data).Sum(f => new FileInfo(f).Length));
        Require(!Directory.Exists(swap), "Hay un cambio pendiente. Volvé a iniciar el lanzador.");
        Directory.CreateDirectory(swap);
        try
        {
            // Snapshot player files separately. Never restore them over a newer save.
            if (Directory.Exists(data))
                foreach (string file in Tree(data))
                {
                    Token.ThrowIfCancellationRequested();
                    Status("Respaldando tus datos", 0, 0);
                    string target = Path.Combine(swap, "Datos", file.Substring(data.Length + 1));
                    Directory.CreateDirectory(Path.GetDirectoryName(target));
                    File.Copy(file, target);
                }
            Token.ThrowIfCancellationRequested();
            Status("Activando la versión verificada", 0, 0);
            Directory.Move(game, Path.Combine(swap, "Juego"));
            Directory.Move(staged, game);
        }
        finally { Recover(); }
    }

    // Untrusted range instructions refer exclusively to the verified prior archive.
    // Every read is bounded by the incoming patch and the final inventory sizes.
    public void ApplyDelta(Stream remote, Stream old, Stream dest, PublishedAsset patch, GameFile row, long done, long total)
    {
        using (var patchSha = SHA256.Create())
        using (var sha = SHA256.Create())
        using (var input = new CryptoStream(remote, patchSha, CryptoStreamMode.Read))
        using (var commands = new BinaryReader(input))
        {
            Require(commands.ReadUInt32() == 0x31444143, "Formato de parche incompatible.");
            long remaining = patch.size - 4, written = 0;
            byte[] buf = new byte[1024 * 1024];
            while (remaining > 0)
            {
                Token.ThrowIfCancellationRequested();
                Require(remaining >= 8, "Instrucción de parche incompleta.");
                int offset = commands.ReadInt32(), length = commands.ReadInt32();
                remaining -= 8;
                Require(length > 0 && length <= row.bytes - written && offset >= -1,
                        "Rango de parche inválido.");
                Stream source;
                if (offset == -1)
                {
                    Require(length <= remaining, "Contenido incompleto.");
                    remaining -= length;
                    source = input;
                }
                else
                {
                    Require((long)offset + length <= old.Length, "Referencia fuera del paquete.");
                    old.Position = offset;
                    source = old;
                }
                while (length > 0)
                {
                    Token.ThrowIfCancellationRequested();
                    int chunk = source.Read(buf, 0, Math.Min(buf.Length, length));
                    Require(chunk > 0, "Parche truncado.");
                    dest.Write(buf, 0, chunk);
                    sha.TransformBlock(buf, 0, chunk, buf, 0);
                    written += chunk;
                    length -= chunk;
                    Status("Reconstruyendo " + row.path, done + written, total);
                }
            }
            Require(input.ReadByte() == -1 && remaining == 0 && written == row.bytes,
                    "Longitud de parche incorrecta.");
            sha.TransformFinalBlock(buf, 0, 0);
            Require("sha256:" + Hex(patchSha.Hash) == patch.digest && Hex(sha.Hash) == row.sha256,
                    "El parche no coincide. Volvé a buscar sin descarga diferencial.");
        }
    }

    public void Install(UpdatePlan plan)
    {
        Validate(plan.Index, true);
        string current = LocalVersion;
        Require(current == plan.Previous && (current == null ||
                (plan.Repair ? plan.Index.version == current : Compare(plan.Index.version, current) > 0)),
                "La versión local cambió. Volvé a buscar actualizaciones.");
        long total = plan.Index.files.Sum(f => f.bytes), done = 0;
        // Reuse complete, independently verified files after an interrupted
        // first installation. Incomplete bytes never enter the active tree.
        bool first = !Directory.Exists(game);
        string stage = Path.Combine(root, "Preparacion-" + (first ? plan.Index.version : Id()));
        Directory.CreateDirectory(stage);
        ExactFiles(stage, plan.Index.files.Select(f => f.path).Concat(new[] { IconName }));
        var complete = new HashSet<string>();
        if (first)
            foreach (var row in plan.Index.files)
            {
                string partial = Path.Combine(stage, row.path);
                if (!File.Exists(partial)) continue;
                if (!Matches(stage, row, done, total))
                    File.Move(partial, Path.Combine(root, "Interrumpido-" + Id() + ".part"));
                else
                {
                    complete.Add(row.path);
                    done += row.bytes;
                }
            }
        Space(total - done);
        foreach (var row in plan.Index.files)
        {
            Token.ThrowIfCancellationRequested();
            if (complete.Contains(row.path)) continue;
            string target = Path.Combine(stage, row.path);
            Directory.CreateDirectory(Path.GetDirectoryName(target));
            bool changed = plan.Needed.Contains(row.path);
            bool online = changed && plan.LocalDirectory == null;
            string label = (online ? "Descargando " : "Copiando ") + row.path;
            Status(label, done, total);
            using (var dest = new FileStream(target, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                Action<Stream> copy = source => {
                    string hash = Transfer(source, dest, row.bytes, label, done, total);
                    Require(hash == row.sha256, "SHA-256 incorrecto para " + row.path);
                };
                PublishedAsset patch;
                if (online && plan.Patches.TryGetValue(row.path, out patch))
                {
                    string prior = Path.Combine(game, row.path);
                    Ordinary(prior);
                    using (var old = File.OpenRead(prior))
                        Fetch(Downloads + plan.Index.version + "/" + patch.name,
                              stream => ApplyDelta(stream, old, dest, patch, row, done, total));
                }
                else if (online) Fetch(Downloads + plan.Index.version + "/" + row.Asset, copy);
                else
                {
                    string from = changed ? Path.Combine(plan.LocalDirectory, row.Asset) : Path.Combine(game, row.path);
                    Ordinary(from);
                    using (var source = File.OpenRead(from)) copy(source);
                }
                dest.Flush(true);
            }
            done += row.bytes;
        }
        string seal = Path.Combine(stage, IconName);
        if (File.Exists(seal)) File.Move(seal, Path.Combine(root, "Interrumpido-" + Id() + ".ico"));
        byte[] icon = Runtime.Resource("Caelum.ico");
        using (var stream = new FileStream(seal, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            stream.Write(icon, 0, icon.Length);
        var installed = Installed(stage);
        Require(installed.version == plan.Index.version && installed.files.Length + 2 == plan.Index.files.Length &&
                installed.files.All(file => plan.Index.files.Any(row => row.path == file.path &&
                    row.bytes == file.bytes && row.sha256 == file.sha256)), "Los inventarios no coinciden.");
        ExactFiles(stage, plan.Index.files.Select(f => f.path).Concat(new[] { IconName }));
        Verify(stage, false);
        Token.ThrowIfCancellationRequested();
        Activate(stage);
    }

    string Preference(string name)
    {
        string path = Path.Combine(root, name);
        if (!File.Exists(path)) return "";
        Ordinary(path);
        return File.ReadAllText(path).Trim();
    }

    const string KeepFile = "Respaldos-limite.txt";
    public int Keep
    {
        get
        {
            int count;
            try { if (Int32.TryParse(Preference(KeepFile), out count) && count > 0) return count; }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            catch (InvalidDataException) { }
            return 0;
        }
        set
        {
            Require(value >= 0, "Límite incorrecto.");
            string path = Path.Combine(root, KeepFile);
            if (File.Exists(path)) Ordinary(path);
            File.WriteAllText(path, value.ToString());
        }
    }

    public string[] Excess()
    {
        int keep = Keep;
        return keep == 0 ? new string[0] : Backups().Keys.OrderByDescending(
            s => Directory.GetCreationTimeUtc(Path.GetDirectoryName(s))).Skip(keep).ToArray();
    }

    public long BackupSize(string folder)
    {
        Ordinary(folder);
        return Tree(folder).Sum(f => new FileInfo(f).Length);
    }

    public void CheckRemoval(string folder)
    {
        Require(Backups().ContainsKey(folder) && folder != game && Path.GetFileName(folder) == "Juego",
                "El respaldo ya no está disponible.");
        string parent = Path.GetDirectoryName(folder);
        Require(Path.GetDirectoryName(parent) == history &&
                Regex.IsMatch(Path.GetFileName(parent), @"^\d{8}-\d{6}-\d{7}-[0-9a-f]{32}\z"),
                "Esta carpeta no es un respaldo del lanzador.");
        Ordinary(history); Ordinary(parent); Ordinary(folder);
        var known = new HashSet<string>(Installed(folder).files.Select(f => Path.Combine(folder, f.path.Replace('/', Path.DirectorySeparatorChar))),
                                       StringComparer.OrdinalIgnoreCase);
        foreach (string name in new[] { "SHA256SUMS.txt", "DELIVERY.json", IconName }) known.Add(Path.Combine(folder, name));
        Require(Tree(folder).All(file => known.Contains(file)), "Hay archivos personales o desconocidos en la copia. Revisala manualmente.");
    }

    // Called only after an explicit confirmation in the UI. Preserve Datos, even in old snapshots.
    public void Retire(string folder)
    {
        CheckRemoval(folder);
        Directory.Delete(folder, true);
    }

    public Dictionary<string, string> Backups()
    {
        var result = new Dictionary<string, string>();
        if (!Directory.Exists(history)) return result;
        Ordinary(history);
        foreach (string folder in Directory.GetDirectories(history).OrderByDescending(s => s, StringComparer.Ordinal))
        {
            Ordinary(folder);
            string previous = Path.Combine(folder, "Juego");
            if (Directory.Exists(previous))
            {
                string date = Directory.GetCreationTime(folder).ToString("dd/MM/yyyy HH:mm:ss");
                // A damaged backup must not disable offline play or the rest of the history.
                try { result.Add(previous, Installed(previous).version + "   ·   " + date + "   ·   " + (BackupSize(previous) / 1073741824.0).ToString("N2") + " GiB"); }
                catch (IOException) { continue; }
                catch (UnauthorizedAccessException) { continue; }
                catch (InvalidDataException) { continue; }
                catch (ArgumentException) { continue; }
                catch (InvalidOperationException) { continue; }
            }
        }
        return result;
    }

    public void Restore(string previous)
    {
        Require(Backups().ContainsKey(previous), "Respaldo inexistente.");
        Verify(previous, true);
        Activate(previous);
    }
}
