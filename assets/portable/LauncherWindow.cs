using System;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

sealed class LauncherWindow : Form
{
    readonly Updates updates;
    readonly Color paper = Color.FromArgb(244, 236, 214);
    readonly Color gold = Color.FromArgb(236, 190, 104);
    readonly Color muted = Color.FromArgb(177, 196, 209);
    readonly Color panel = Color.FromArgb(27, 44, 61);
    readonly Label edition, title, status;
    readonly TextBox details;
    readonly Button play, check, install, local, restore, cancel;
    readonly ComboBox backups;
    readonly Button retire, saveLimit, repair;
    readonly CheckBox differential;
    readonly NumericUpDown limit;
    readonly CancellationTokenSource bulletin = new CancellationTokenSource();
    string pendingCheck;
    readonly ProgressBar progress;
    CancellationTokenSource work;
    UpdatePlan plan;

    public LauncherWindow(Updates updater)
    {
        updates = updater;
        Text = "Caelum Argenteum";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        BackColor = Color.FromArgb(15, 27, 40);
        ForeColor = paper;
        Font = new Font("Segoe UI", 10f);
        AutoScaleMode = AutoScaleMode.Dpi;
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        ClientSize = new Size(736, 671);

        using (var seal = new Icon(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,
                "Juego", "Caelum Argenteum.ico"), 96, 96))
            Place(new PictureBox { Image = Icon.FromHandle(seal.Handle).ToBitmap(), SizeMode = PictureBoxSizeMode.Zoom }, 23, 16, 88, 88);
        Place(new Label { Text = "Caelum Argenteum", Font = new Font("Georgia", 25, FontStyle.Bold),
            ForeColor = paper }, 123, 23, 564, 48);
        edition = Caption("", 126, 71, 560, 26, gold);
        Place(new Panel { BackColor = Color.FromArgb(96, 83, 64) }, 28, 119, 680, 1);
        title = Caption("", 27, 138, 676, 32, paper);
        title.Font = new Font("Segoe UI Semibold", 14);
        var notes = Place(new Panel { BackColor = panel }, 28, 181, 680, 129);
        details = Place(new TextBox { ReadOnly = true, BorderStyle = BorderStyle.None, Multiline = true,
            BackColor = panel, ForeColor = paper, ScrollBars = ScrollBars.Vertical, TabStop = false },
            43, 193, 654, 104);
        details.Parent = notes;
        details.Location = new Point(15, 12);
        progress = Place(new ProgressBar { Visible = false }, 28, 316, 680, 6);
        status = Caption("", 26, 329, 683, 26, muted);
        status.AutoEllipsis = true;
        play = ActionButton("Jugar", 28, 364, 139, true);
        check = ActionButton("Buscar actualizaciones", 179, 364, 218, false);
        local = ActionButton("Desde archivo…", 409, 364, 150, false);
        cancel = ActionButton("Cancelar", 571, 364, 137, false);
        cancel.Visible = false;
        install = ActionButton("Actualizar juego", 179, 364, 218, true);
        install.Visible = false;
        backups = Place(new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList,
            FlatStyle = FlatStyle.Flat, BackColor = panel, ForeColor = paper }, 28, 449, 451, 32);
        restore = ActionButton("Restaurar versión", 493, 443, 215, false);
        Caption("Respaldos del juego    /    0 conserva todos", 28, 417, 560, 26, muted);
        Caption("Conservar", 28, 508, 95, 29, muted);
        limit = Place(new NumericUpDown { Minimum = 0, Maximum = Int32.MaxValue, Value = updates.Keep,
            BackColor = panel, ForeColor = paper, BorderStyle = BorderStyle.FixedSingle }, 132, 507, 81, 30);
        saveLimit = ActionButton("Aplicar límite", 227, 499, 180, false);
        retire = ActionButton("Eliminar copia elegida", 421, 499, 287, false);
        retire.Click += delegate {
            if (backups.SelectedValue != null) Cleanup(new[] { (string)backups.SelectedValue });
        };
        saveLimit.Click += delegate {
            try
            {
                updates.Keep = (int)limit.Value;
                status.Text = updates.Keep == 0 ? "Se conservarán todos los respaldos." : "Se conservarán los últimos " + updates.Keep + " respaldos.";
                Cleanup(updates.Excess());
            }
            catch (Exception ex) { MessageBox.Show(this, ex.Message, Text); }
        };
        differential = Place(new CheckBox { Text = "Usar descargas diferenciales", Checked = true,
            ForeColor = paper, BackColor = BackColor }, 28, 556, 360, 36);
        repair = ActionButton("Verificar y reparar", 421, 553, 287, false);
        repair.Click += async delegate {
            await Run(() => updates.Online(true), "Archivos del juego verificados");
        };
        var report = ActionButton("Informe local…", 421, 610, 287, false);
        Place(new Label { Text = "Datos técnicos sin partidas ni registros", ForeColor = muted }, 28, 621, 391, 28);
        report.Click += delegate {
            try
            {
                string text = updates.LocalReport();
                if (MessageBox.Show(this, text + "\r\n¿Guardar el informe en este equipo? No se envía nada.",
                    "Informe local", MessageBoxButtons.YesNo) != DialogResult.Yes) return;
                using (var dialog = new SaveFileDialog { Filter = "Texto|*.txt", FileName = "Caelum-informe.txt" })
                {
                    if (dialog.ShowDialog(this) == DialogResult.OK)
                        using (var stream = new FileStream(dialog.FileName, FileMode.CreateNew, FileAccess.Write))
                        using (var writer = new StreamWriter(stream, System.Text.Encoding.UTF8)) writer.Write(text);
                }
            }
            catch (Exception ex) { MessageBox.Show(this, ex.Message, Text); }
        };
        Shown += async delegate { await CheckOnStart(); };
        FormClosed += delegate { bulletin.Cancel(); };
        play.Click += delegate { DialogResult = DialogResult.OK; };
        check.Click += async delegate { await Search(null); };
        local.Click += async delegate {
            using (var dialog = new OpenFileDialog { Filter = "Índice de Caelum|" + Updates.IndexName,
                     Title = "Abrir una actualización local de confianza", RestoreDirectory = true })
                if (dialog.ShowDialog(this) == DialogResult.OK) await Search(dialog.FileName);
        };
        cancel.Click += delegate {
            if (work == null) Home();
            else { cancel.Enabled = false; work.Cancel(); status.Text = "Cancelando…"; }
        };
        install.Click += async delegate {
            string message = plan.LocalDirectory == null ? "" :
                "Este paquete puede contener programas. Instalalo solo si confiás en su origen.\n\n";
            if (plan.Repair) message += "¿Reparar los archivos modificados o faltantes? Se conservarán tus datos y se guardará una copia.";
            else message += "Se guardará una copia de la versión actual y de Datos en Respaldos.\n\n¿Actualizar a " +
                plan.Index.version + "?";
            if (Confirm(message)) await Run(() => { updates.Install(plan); return null; }, plan.Repair ? "Reparación completada" : "Actualización completada");
        };
        restore.Click += async delegate {
            string previous = (string)backups.SelectedValue;
            if (Confirm("¿Restaurar " + backups.Text + "?\n\nSe conservarán tus datos actuales. Algunas partidas recientes podrían requerir una versión posterior."))
                await Run(() => { updates.Restore(previous); return null; }, "Versión restaurada");
        };
        FormClosing += delegate(object sender, FormClosingEventArgs e) {
            if (work != null) { e.Cancel = true; cancel.PerformClick(); }
        };
        Home();
    }

    T Place<T>(T control, int x, int y, int width, int height) where T : Control
    {
        control.SetBounds(x, y, width, height);
        Controls.Add(control);
        return control;
    }

    Label Caption(string text, int x, int y, int width, int height, Color color)
    {
        return Place(new Label { Text = text, ForeColor = color, UseMnemonic = false }, x, y, width, height);
    }

    Button ActionButton(string text, int x, int y, int width, bool primary)
    {
        var button = new Button { Text = text, BackColor = primary ? gold : panel, FlatStyle = FlatStyle.Flat,
            ForeColor = primary ? BackColor : paper, Cursor = Cursors.Hand, Font = new Font("Segoe UI Semibold", 10) };
        button.FlatAppearance.BorderSize = 0;
        return Place(button, x, y, width, 42);
    }

    bool Confirm(string message)
    {
        return MessageBox.Show(this, message, Text, MessageBoxButtons.YesNo, MessageBoxIcon.Question,
                               MessageBoxDefaultButton.Button2) == DialogResult.Yes;
    }

    void Cleanup(string[] folders)
    {
        if (folders.Length == 0) return;
        try
        {
            var all = updates.Backups();
            foreach (string folder in folders) updates.CheckRemoval(folder);
            long bytes = folders.Sum(p => updates.BackupSize(p));
            string names = String.Join("\r\n", folders.Take(6).Select(p => all[p]));
            if (folders.Length > 6) names += "\r\n…";
            if (!Confirm("¿Eliminar " + folders.Length + " copias del juego (" + Amount(bytes) + ")?\r\n\r\n" + names +
                "\r\n\r\nSe conservarán el juego activo, tus datos y las copias de Datos. No se puede deshacer.")) return;
            foreach (string folder in folders) updates.Retire(folder);
            Home();
            status.Text = "Espacio liberado   " + Amount(bytes);
        }
        catch (Exception ex) { Home(); MessageBox.Show(this, ex.Message, Text); }
    }

    // Only fetch the news on startup. The user can play without waiting for the network.
    async Task CheckOnStart()
    {
        pendingCheck = updates.Current;
        string editionAtStart = pendingCheck;
        status.Text = "Consultando novedades… Podés jugar mientras tanto.";
        try
        {
            var copy = new Updates(AppDomain.CurrentDomain.BaseDirectory) { Token = bulletin.Token };
            var note = await Task.Run(() => copy.Latest());
            if (IsDisposed || bulletin.IsCancellationRequested || pendingCheck != editionAtStart) return;
            if (note == null) { status.Text = "Todavía no hay novedades publicadas."; return; }
            string available = note.tag_name.Substring(1);
            bool newer = Updates.Compare(available, editionAtStart) > 0;
            title.Text = newer ? "Versión disponible   " + available : "Novedades de la versión " + available;
            if (!String.IsNullOrWhiteSpace(note.body)) details.Text = note.body.Replace("\r\n","\n").Replace("\n","\r\n");
            status.Text = newer ? "Elegí Buscar actualizaciones para revisar la descarga." : "Ya tenés la última versión disponible.";
        }
        catch (Exception ex)
        {
            if (IsDisposed || bulletin.IsCancellationRequested || pendingCheck != editionAtStart) return;
            status.Text = "No se pudieron consultar las novedades. Podés jugar sin conexión.";
            if (ex is IOException) details.Text = ex.Message;
        }
    }

    void Home()
    {
        edition.Text = "EDICIÓN PORTABLE     /     VERSIÓN " + updates.Current;
        title.Text = "Todo listo para jugar";
        details.Text = "Podés jugar sin conexión con el motor preparado. Buscá nuevas versiones en GitHub o abrí un índice local de confianza.\r\n\r\nAntes de actualizar, el lanzador guarda una copia del juego y de tus datos.";
        status.Text = "Todavía no se buscaron actualizaciones.";
        plan = null;
        var items = updates.Backups().ToArray();
        backups.DataSource = null;
        backups.Items.Clear();
        if (items.Length > 0)
        {
            backups.DisplayMember = "Value";
            backups.ValueMember = "Key";
            backups.DataSource = items;
        }
        else { backups.Items.Add("Sin versiones anteriores"); backups.SelectedIndex = 0; }
        restore.Enabled = backups.Enabled = retire.Enabled = items.Length > 0;
        repair.Enabled = differential.Enabled = saveLimit.Enabled = limit.Enabled = true;
        install.Text = "Actualizar juego";
        play.Enabled = check.Enabled = local.Enabled = check.Visible = true;
        install.Visible = cancel.Visible = progress.Visible = false;
        AcceptButton = play;
    }

    Task Search(string file)
    {
        bool useDeltas = differential.Checked;
        return Run(() => file == null ? updates.Online(false, useDeltas) : updates.Local(file),
                   "No hay una versión posterior disponible");
    }

    static string Amount(long bytes)
    {
        if (bytes >= 1073741824) return (bytes / 1073741824.0).ToString("N2") + " GiB";
        return bytes < 1024 * 1024 ? (bytes / 1024.0).ToString("N1") + " KB" :
                                     (bytes / 1048576.0).ToString("N1") + " MB";
    }

    async Task Run(Func<UpdatePlan> job, string success)
    {
        pendingCheck = null;
        bulletin.Cancel();
        work = new CancellationTokenSource();
        updates.Token = work.Token;
        repair.Enabled = differential.Enabled = retire.Enabled = saveLimit.Enabled = limit.Enabled = false;
        play.Enabled = local.Enabled = check.Enabled = restore.Enabled = backups.Enabled = false;
        cancel.Visible = cancel.Enabled = progress.Visible = true;
        install.Visible = false;
        check.Visible = true;
        title.Text = "Comprobando archivos";
        status.Text = "Preparando la operación…";
        progress.Style = ProgressBarStyle.Marquee;
        var current = work;
        updates.Status = (label, done, total) => BeginInvoke((Action)delegate {
            if (work != current || current.IsCancellationRequested) return;
            progress.Style = total == 0 ? ProgressBarStyle.Marquee : ProgressBarStyle.Continuous;
            progress.Value = total == 0 ? 0 : (int)(done * 100 / total);
            status.Text = label + (total == 0 ? "" : "   ·   " + progress.Value + " %");
        });
        try
        {
            var result = await Task.Run(job);
            Home();
            if (result == null)
            {
                title.Text = success;
                status.Text = "Versión instalada   " + updates.Current;
                if (success == "Actualización completada" || success == "Versión restaurada") Cleanup(updates.Excess());
                return;
            }
            plan = result;
            title.Text = (plan.Repair ? "Reparar versión   " : "Versión disponible   ") + plan.Index.version;
            if (plan.Repair) install.Text = "Reparar juego";
            details.Text = String.IsNullOrWhiteSpace(plan.Notes) ? "Sin notas de publicación." :
                plan.Notes.Replace("\r\n", "\n").Replace("\n", "\r\n");
            status.Text = (plan.LocalDirectory == null ? "Descarga" : "Archivos locales") + "   " +
                Amount(plan.Bytes) + "   ·   " + plan.Needed.Count + " archivos nuevos o modificados";
            if (plan.Repair) details.Text = "Archivos dañados o faltantes:\r\n" + String.Join("\r\n", plan.Needed);
            if (plan.Patches.Count != 0) details.AppendText("\r\n\r\nDescarga diferencial: " + String.Join(", ", plan.Patches.Keys));
            play.Enabled = true;
            repair.Enabled = differential.Enabled = false;
            check.Visible = false;
            install.Visible = cancel.Visible = cancel.Enabled = true;
            retire.Enabled = limit.Enabled = saveLimit.Enabled = false;
            restore.Enabled = backups.Enabled = local.Enabled = false;
        }
        catch (Exception error)
        {
            Home();
            title.Text = work.IsCancellationRequested ? "Operación cancelada" : "No se pudo completar la operación";
            if (!work.IsCancellationRequested)
                details.Text = (error is WebException ? "Revisá tu conexión o intentá más tarde.\r\n\r\n" : "") + error.Message;
            status.Text = "Versión instalada   " + updates.Current;
        }
        finally
        {
            updates.Status = delegate {};
            work.Dispose();
            work = null;
        }
    }
}
