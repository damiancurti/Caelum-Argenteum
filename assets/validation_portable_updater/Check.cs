// Compile alongside Updates.cs and LauncherWindow.cs. All mutable inputs are disposable test copies.
using System;
using System.Collections.Generic;
using System.IO;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using System.Windows.Forms;

sealed class Feed : Updates
{
    readonly string source;
    public bool Disconnected;
    public List<string> Requests = new List<string>();
    public Feed(string root, string source) : base(root) { this.source = source; }
    protected override void Fetch(string url, Action<Stream> read)
    {
        if (Disconnected) throw new System.Net.WebException("Disconnected test");
        string name = Path.GetFileName(url);
        Requests.Add(name);
        using (var file = File.OpenRead(Path.Combine(source, name))) read(file);
    }
}

static class Check
{
    static void Assert(bool ok, string label)
    {
        if (!ok) throw new Exception("Failed " + label);
        Console.WriteLine("PASS " + label);
    }

    static void Reject(Action action, string label)
    {
        try { action(); }
        catch (InvalidDataException) { Console.WriteLine("PASS " + label); return; }
        catch (IOException) { Console.WriteLine("PASS " + label); return; }
        throw new Exception("Unexpected success " + label);
    }

    [STAThread]
    static int Main(string[] args)
    {
        string root = Path.GetFullPath(args[1]), game = Path.Combine(root, "Juego");
        var u = new Updates(root);
        using (u.Lock())
        {
            u.Recover();
            if (args[0] == "online")
            {
                var latest = u.Online();
                Console.WriteLine(latest == null ? "No newer publication" : latest.Index.version);
                return 0;
            }
            if (args[0] == "view")
            {
                Application.EnableVisualStyles();
                using (var window = new LauncherWindow(u))
                using (var bitmap = new Bitmap(window.Width, window.Height))
                {
                    window.Opacity = 0;
                    window.ShowInTaskbar = false;
                    window.Show();
                    var until = DateTime.UtcNow.AddSeconds(120);
                    while (!u.Ready && DateTime.UtcNow < until)
                    {
                        Application.DoEvents();
                        Thread.Sleep(20);
                        if (window.Controls.OfType<Button>().Any(b => b.Text == "Buscar actualizaciones" && b.Enabled))
                            break;
                    }
                    Application.DoEvents();
                    window.DrawToBitmap(bitmap, new Rectangle(Point.Empty, window.Size));
                    bitmap.Save(args[2]);
                    Assert(u.Ready, "window ready for play");
                }
                return 0;
            }
            string folder = Path.GetFullPath(args[2]);
            string index = Path.Combine(folder, Updates.IndexName);
            if (args[0] == "runtimes")
            {
                var automatic = new Feed(root, folder);
                automatic.Automatic(true);
                Assert(automatic.Ready && File.Exists(Path.Combine(root,"Python","python.exe"))
                    && File.Exists(Path.Combine(root,"Motor","gzdoom.exe")), "fresh install with pinned runtimes");
                string exe = Path.Combine(root,"Motor",GameIdentity.FileName);
                var version = System.Diagnostics.FileVersionInfo.GetVersionInfo(exe);
                Assert(version.FileDescription == "Caelum Argenteum" && version.ProductName == "Caelum Argenteum" &&
                       version.OriginalFilename == "gzdoom.exe", "game identity and upstream attribution");
                var originalGame = File.ReadAllBytes(exe);
                File.Move(exe, Path.Combine(root,"original-game.bak"));
                var disconnected = new Feed(root, folder) { Disconnected = true };
                disconnected.Automatic(true);
                Assert(disconnected.Ready && disconnected.Offline, "offline play verified");
                Assert(File.ReadAllBytes(exe).SequenceEqual(originalGame), "existing installation upgraded offline");
                File.WriteAllText(exe,"changed");
                disconnected.VerifyForPlay();
                Assert(File.ReadAllBytes(exe).SequenceEqual(originalGame) &&
                    Directory.GetFiles(root, "Identidad-anterior-*.bak").Length == 1, "identity tamper repaired and preserved");
                string pkg = Path.Combine(game,"caelum_art.pk3");
                File.WriteAllText(pkg,"fake");
                Reject(() => disconnected.VerifyForPlay(), "same-size replacement blocked before play");
                automatic.Requests.Clear();
                automatic.Automatic(true);
                Assert(automatic.Ready && File.ReadAllText(pkg) == "same"
                    && automatic.Requests.Count == 3 && automatic.Requests.Contains("caelum_art.pk3"),
                    "repair downloads only the damaged file");
                string dll = Path.Combine(root,"Motor","zmusic.dll");
                File.WriteAllText(dll,"damaged");
                automatic.Automatic(true);
                Assert(automatic.Ready && new FileInfo(dll).Length > 7 &&
                    Directory.GetDirectories(root,"Motor-anterior-*").Length == 1, "damaged engine recovered with backup");
                File.WriteAllText(Path.Combine(root,"Motor","autoexec.cfg"),"test");
                Reject(() => automatic.VerifyForPlay(), "extra engine script blocked");
                Assert(!automatic.Ready, "play disabled on detection");
                return 0;
            }
            if (args[0] == "bootstrap")
            {
                var initial = new Feed(root, folder);
                Assert(initial.LocalVersion == null, "starts without an installation");
                var package = initial.Online();
                Assert(package.Needed.Count == package.Index.files.Length, "fresh installation requests the complete release");
                var stopEarly = new CancellationTokenSource();
                initial.Token = stopEarly.Token;
                initial.Status = (label, done, total) => { if (done > 0) stopEarly.Cancel(); };
                try { initial.Install(package); throw new Exception("Interrupted installation activated"); }
                catch (OperationCanceledException) { Assert(!Directory.Exists(game), "no partial installation"); }
                initial.Token = CancellationToken.None;
                initial.Status = delegate {};
                initial.Requests.Clear();
                initial.Install(package);
                Assert(initial.Requests.Count < package.Index.files.Length, "verified files reused on retry");
                Assert(u.Current == package.Index.version && u.Backups().Count == 0, "first verified install");
                Assert(File.ReadAllBytes(Path.Combine(game, "Caelum Argenteum.ico"))
                        .SequenceEqual(Runtime.Resource("Caelum.ico")), "embedded desktop icon");
                Assert(CaelumLauncher.AllowedArguments(new string[0]) &&
                       CaelumLauncher.AllowedArguments(new[] {"--perfiles"}) &&
                       CaelumLauncher.AllowedArguments(new[] {"--multijugador"}) &&
                       !CaelumLauncher.AllowedArguments(new[] {"-file", "other.pk3"}) &&
                       !CaelumLauncher.AllowedArguments(new[] {"--perfiles", "+exec", "extra.cfg"}),
                       "only official launch modes");
                string dataDir = Path.Combine(root, "Datos");
                Directory.CreateDirectory(dataDir);
                string mod = Path.Combine(game, "additional.Pk4");
                File.WriteAllText(mod, "preserve");
                Reject(() => initial.Automatic(true), "unexpected package blocked");
                Assert(File.ReadAllText(mod) == "preserve", "unknown content kept");
                string outside = Path.Combine(root, "outside");
                Directory.CreateDirectory(outside);
                File.Move(mod, Path.Combine(outside, "extra.pk4"));
                string settings = Path.Combine(dataDir, "gzdoom.ini");
                File.WriteAllText(settings, "[Global.Autoload]\nPath=outside/extra.pk4");
                Reject(() => u.CheckOverrides(), "config autoload blocked");
                File.WriteAllText(settings, "[Caelum.AutoExec]\nPath=other.cfg");
                Reject(() => u.CheckOverrides(), "automatic commands blocked");
                File.WriteAllText(settings, "[GlobalSettings]\nlanguage=es\n[CaelumArgenteum.AutoExec]\nPath=$PROGDIR/autoexec.cfg");
                u.CheckOverrides();
                File.WriteAllText(Path.Combine(root, "extra.wad"), "extra");
                Reject(() => u.CheckOverrides(), "loose WAD blocked");
                return 0;
            }
            string before = u.Current;
            string report = u.LocalReport();
            Assert(report.Contains(before) && report.Contains("caelum_argenteum.ipk3")
                   && !report.Contains(root) && !report.Contains("latest.log") && !report.Contains("gzdoom.ini"),
                   "local report contains only portable observations");
            if (args[0] == "delta")
            {
                var channel = new Feed(root, folder);
                var diff = channel.Online();
                Assert(diff != null && diff.Patches.Count > 0, "selected differential download");
                var full = channel.Online(false, false);
                Assert(full.Patches.Count == 0 && full.Bytes > diff.Bytes, "full fallback available");
                Console.WriteLine("delta transfer {0} vs {1} bytes", diff.Bytes, full.Bytes);
                channel.Install(diff);
                Assert(channel.Current == diff.Index.version, "patched version installed");
                Assert(channel.Online(true) == null, "verified matching installation");
                var guide = Path.Combine(game, "PLAYER_GUIDE.txt");
                File.AppendAllText(guide, "test damage");
                var fix = channel.Online(true);
                Assert(fix != null && fix.Repair && fix.Needed.SetEquals(new[] {"PLAYER_GUIDE.txt"}), "isolated single-file repair");
                channel.Install(fix);
                Assert(channel.Online(true) == null && channel.Current == diff.Index.version, "repair verified");
                return 0;
            }
            if (args[0] == "real")
            {
                var real = u.Local(index);
                Console.WriteLine("{0} -> {1}, transferred {2} bytes: {3}",
                                  before, real.Index.version, real.Bytes, String.Join(", ", real.Needed));
                Assert(!real.Needed.Contains("caelum_appearance.pk3") && !real.Needed.Contains("caelum_art.pk3"),
                       "identical art packages reused");
                u.Install(real);
                Assert(u.Current == real.Index.version, "real update");
                u.Restore(u.Backups().First().Key);
                Assert(u.Current == before, "real restore");
                return 0;
            }
            Assert(Updates.Compare("5.18.9", "5.18.10") < 0 && Updates.Compare("5.18.79a", "5.18.79") > 0 &&
                   Updates.Compare("5.18.79b", "5.18.80") < 0, "numeric and hotfix ordering");
            Reject(() => u.Lock(), "exclusive operation lock");
            string data = Path.Combine(root, "Datos", "Partidas", "demo.zds");
            var feed = new Feed(root, folder);
            var plan = feed.Online();
            Assert(plan.Notes == "Demo" && plan.Needed.Contains("caelum_argenteum.ipk3") &&
                   !plan.Needed.Contains("caelum_art.pk3"), "published notes and per-file plan");
            Assert(feed.Requests.Count == 2, "nothing downloaded before confirmation");
            Reject(() => u.Local(Path.Combine(folder, "unsafe.json")), "unsafe path");
            Reject(() => u.Local(Path.Combine(folder, "duplicate.json")), "duplicate path");
            Reject(() => u.Local(Path.Combine(folder, "missing.json")), "incomplete package set");
            var stop = new CancellationTokenSource();
            u.Token = stop.Token;
            stop.Cancel();
            try { u.Install(plan); throw new Exception("Ignored cancel"); }
            catch (OperationCanceledException) { Assert(u.Current == before, "cancel"); }
            u.Token = CancellationToken.None;
            string file = Path.Combine(folder, "caelum_argenteum.ipk3");
            byte[] correct = File.ReadAllBytes(file);
            File.WriteAllBytes(file, new byte[correct.Length]);
            Reject(() => feed.Install(plan), "incorrect SHA-256");
            File.WriteAllBytes(file, new byte[0]);
            Reject(() => feed.Install(plan), "truncated download");
            File.WriteAllBytes(file, correct);
            Assert(u.Current == before && u.Backups().Count == 0, "failed updates leave active install alone");
            // Interrupted after saving the previous tree but before moving the new tree into place.
            string swap = Path.Combine(root, "Cambio");
            Directory.CreateDirectory(swap);
            Directory.Move(game, Path.Combine(swap, "Juego"));
            u.Recover();
            Assert(u.Current == before, "crash between renames");
            feed.Requests.Clear();
            feed.Install(plan);
            Assert(feed.Requests.Count == plan.Needed.Count && !feed.Requests.Contains("caelum_art.pk3"),
                   "only changed files fetched");
            Assert(u.Current == plan.Index.version && u.Local(index) == null, "new version active, no reinstall");
            string backup = u.Backups().Single().Key;
            Assert(File.ReadAllText(data) == "old" &&
                   File.ReadAllText(Path.Combine(Path.GetDirectoryName(backup), "Datos", "Partidas", "demo.zds")) == "old",
                   "independent player backup");
            File.WriteAllText(data, "new");
            Assert(u.Keep == 0 && u.Excess().Length == 0, "keep all by default");
            u.Keep = 1;
            Assert(new Updates(root).Keep == 1 && u.Excess().Length == 0, "retain selected backup count");
            Assert(u.BackupSize(backup) > 0, "backup size available");
            Reject(() => u.CheckRemoval(game), "active game cannot be removed");
            Reject(() => u.CheckRemoval(Path.GetDirectoryName(backup)), "backup parent cannot be removed");
            u.CheckRemoval(backup);
            Assert(Directory.Exists(backup), "validation never removes a backup");
            u.Keep = 0;
            var previous = Path.Combine(backup, "caelum_art.pk3");
            byte[] original = File.ReadAllBytes(previous);
            File.WriteAllBytes(previous, new byte[original.Length]);
            Reject(() => u.Restore(backup), "damaged rollback rejected");
            File.WriteAllBytes(previous, original);
            u.Restore(backup);
            Assert(u.Current == before && File.ReadAllText(data) == "new" &&
                   File.ReadAllText(Path.Combine(root,"Datos","gzdoom.ini")) == "cfg" &&
                   File.ReadAllText(Path.Combine(root,"Datos","profiles.sqlite3")) == "db", "rollback preserves current data");
            u.Restore(u.Backups().Single().Key);
            Assert(u.Current == plan.Index.version, "undo rollback");
            backup = u.Backups().Single().Key;
            File.WriteAllText(Path.Combine(backup, "personal.txt"), "owned");
            Reject(() => u.CheckRemoval(backup), "do not remove unrecognized files");
        }
        return 0;
    }
}
