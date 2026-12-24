// Windows portable launcher for Caelum Argenteum.
// The game and GZDoom are separate programs. No registry keys are installed.
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using System.Drawing;
using System.Runtime.InteropServices;

[assembly: AssemblyTitle("Caelum Argenteum")]
[assembly: AssemblyProduct("Caelum Argenteum")]
[assembly: AssemblyDescription("Caelum Argenteum | Portable para Windows")]
[assembly: AssemblyVersion("5.18.111.0")]
[assembly: AssemblyFileVersion("5.18.111.0")]

static class CaelumLauncher
{
    const string Title = "Caelum Argenteum";
    static readonly UTF8Encoding Utf8 = new UTF8Encoding(false);
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr SendMessageTimeout(IntPtr handle, uint message, IntPtr size,
        IntPtr icon, uint flags, uint timeout, out IntPtr result);

    static void Brand(IntPtr window, Icon big, Icon small)
    {
        IntPtr result;
        SendMessageTimeout(window, 0x0080, new IntPtr(1), big.Handle, 2, 250, out result);
        SendMessageTimeout(window, 0x0080, IntPtr.Zero, small.Handle, 2, 250, out result);
    }

    static string Quote(string value)
    {
        return "\"" + Regex.Replace(value, @"(\\*)(""|$)", delegate(Match m) {
            string slash = m.Groups[1].Value;
            return slash + slash + (m.Groups[2].Length == 0 ? "" : "\\\"");
        }) + "\"";
    }

    static void Require(string path)
    {
        if (!File.Exists(path)) throw new FileNotFoundException(
            "Falta " + Path.GetFileName(path) + ". Volvé a abrir el lanzador para verificar la instalación.");
    }

    static string InitProfile(string ipk3, string data, string config)
    {
        string preset;
        using (ZipArchive archive = ZipFile.OpenRead(ipk3))
        using (StreamReader reader = new StreamReader(archive.GetEntry("KEYCONF").Open(), Utf8))
        {
            Match m = Regex.Match(reader.ReadToEnd(), "(?m)^alias ca_controls_defaults \"([^\"\\r\\n]+)\"\\r?$");
            if (!m.Success) throw new InvalidDataException("No se encontró la configuración de controles del juego.");
            preset = m.Groups[1].Value;
        }
        string controls = Path.Combine(data, "initial-controls.cfg");
        File.WriteAllText(controls, preset + "\n", Utf8);
        using (var file = new FileStream(config, FileMode.CreateNew, FileAccess.Write))
        using (var output = new StreamWriter(file, Utf8))
            output.Write("[GlobalSettings]\nvid_fullscreen=false\nvid_activeinbackground=true\ni_pauseinbackground=false\ni_soundinbackground=true\nsnd_mastervolume=0.05\nlanguage=es\nr_models=true\n");
        return controls;
    }

    [STAThread]
    static int Main(string[] args)
    {
        try
        {
            if (!Environment.Is64BitOperatingSystem)
                throw new PlatformNotSupportedException("Se necesita Windows de 64 bits.");
            if (!AllowedArguments(args))
                throw new InvalidDataException("Este lanzador solo admite el juego oficial, los perfiles y el multijugador.");
            var updates = new Updates(Root);
            using (updates.Lock())
            {
                updates.Recover();
                if (args.Length == 0)
                {
                    Application.EnableVisualStyles();
                    Application.SetCompatibleTextRenderingDefault(false);
                    using (var window = new LauncherWindow(updates))
                    {
                        if (window.ShowDialog() != DialogResult.OK) return 0;
                        args = window.Arguments;
                    }
                }
                else
                {
                    updates.Automatic(true);
                    updates.VerifyForPlay();
                }
                if (!updates.Ready || !AllowedArguments(args))
                    throw new InvalidDataException("Verificá la instalación antes de jugar.");
                updates.CheckOverrides();
                return Launch(args);
            }
        }
        catch (OperationCanceledException) { return 2; }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, Title,
                MessageBoxButtons.OK, MessageBoxIcon.Warning);
            return 1;
        }
    }

    internal static bool AllowedArguments(string[] args)
    {
        return args.Length == 0 || (args.Length == 1 && (args[0] == "--perfiles" || args[0] == "--multijugador"));
    }

    static int Launch(string[] args)
    {
        string engine = Path.Combine(Root, "Motor", GameIdentity.FileName);
        string game = Path.Combine(Root, "Juego", "caelum_argenteum.ipk3");
        string icon = Path.Combine(Root, "Juego", "Caelum Argenteum.ico");
        string data = Path.Combine(Root, "Datos");
        string saves = Path.Combine(data, "Partidas");
        string shots = Path.Combine(data, "Capturas");
        string config = Path.Combine(data, "gzdoom.ini");
        string log = Path.Combine(data, "latest.log");
        Require(game);
        Require(engine);
        Require(Path.Combine(Root, "Motor", "gzdoom.pk3"));
        Require(Path.Combine(Root, "Juego", "caelum_art.pk3"));
        Require(Path.Combine(Root, "Juego", "caelum_appearance.pk3"));
        if (!Regex.IsMatch(FileVersionInfo.GetVersionInfo(engine).FileVersion ?? "", @"^g?4\.14\.2(?:\D|$)"))
            throw new InvalidDataException("El motor de esta edición es GZDoom 4.14.2.");
        Directory.CreateDirectory(saves);
        Directory.CreateDirectory(shots);
        if (args.Length == 1 && (args[0] == "--perfiles" || args[0] == "--multijugador"))
        {
            string python = Path.Combine(Root, "Python", "python.exe");
            bool profiles = args[0] == "--perfiles";
            string toolFile = Path.Combine(Root, "Juego", profiles ? "caelum_session_menu.py" : "caelum_standalone.py");
            Require(toolFile);
            string options = "-X utf8 -B " + Quote(toolFile) + " --engine " + Quote(engine)
                + " --iwad " + Quote(game) + " --package " + Quote(game);
            if (profiles)
                options += " --language es --store " + Quote(Path.Combine(data, "profiles.sqlite3"));
            else
                options += " --config " + Quote(Path.Combine(data, "multiplayer.ini"))
                    + " --root " + Quote(Path.Combine(data, "matches"));
            ProcessStartInfo tool = new ProcessStartInfo(python, options);
            tool.WorkingDirectory = data;
            tool.UseShellExecute = true;
            using (Process p = Process.Start(tool))
            {
                p.WaitForExit();
                return p.ExitCode;
            }
        }
        string command = "-noautoload -iwad " + Quote(game)
            + " -config gzdoom.ini -savedir Partidas -shotdir Capturas +logfile latest.log";
        if (!File.Exists(config))
            command += " +exec " + Quote(Path.GetFileName(InitProfile(game, data, config)));
        ProcessStartInfo start = new ProcessStartInfo(engine, command);
        start.WorkingDirectory = data;
        start.UseShellExecute = false;
        start.EnvironmentVariables.Remove("DOOMWADDIR");
        start.EnvironmentVariables.Remove("DOOMWADPATH");
        using (Process gameProcess = Process.Start(start))
        {
            if (File.Exists(icon))
            {
                try
                {
                    using (var input = new MemoryStream(Runtime.Resource("Caelum.ico")))
                    using (Icon large = new Icon(input, 64, 64))
                    using (Icon small = new Icon(large, 16, 16))
                    {
                        IntPtr last = IntPtr.Zero;
                        while (!gameProcess.WaitForExit(750))
                        {
                            gameProcess.Refresh();
                            IntPtr handle = gameProcess.MainWindowHandle;
                            if (handle != IntPtr.Zero && last != handle)
                            {
                                Brand(handle, large, small);
                                last = handle;
                            }
                        }
                    }
                }
                catch (Exception) { /* A missing window icon must never interrupt gameplay. */ }
            }
            gameProcess.WaitForExit();
            if (gameProcess.ExitCode != 0)
                MessageBox.Show("El juego se cerró con un error. Revisá el registro en\n" + log, Title, MessageBoxButtons.OK, MessageBoxIcon.Error);
            return gameProcess.ExitCode;
        }
    }
}
