using System.Diagnostics;

namespace EvercoldEs;

internal sealed class WizardForm : Form
{
    private readonly TextBox folder = new() { Dock = DockStyle.Fill, AccessibleName = "Carpeta de la copia" };
    private readonly Label status = new() { Dock = DockStyle.Fill, AutoEllipsis = true };
    private readonly Label heading = new() { AutoSize = true, Font = new("Segoe UI", 13, FontStyle.Bold) };
    private readonly Button browseButton = new() { Text = "Examinar…", AutoSize = true };
    private readonly Button advanceButton = new() { Text = "Validar carpeta", AutoSize = true };
    private readonly Button closeButton = new() { Text = "Cerrar", AutoSize = true };
    private readonly Button openButton = new() { Text = "Ejecutar prueba", AutoSize = true, Visible = false };
    private readonly Label version = new()
    {
        Text = $"Versión {Branding.Version}", Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft, ForeColor = SystemColors.GrayText
    };
    private readonly LinkLabel credits = new() { AutoSize = true };
    private readonly PatchInstaller installer = new(PatchCatalog.Load());
    private bool validated, busy;

    internal WizardForm()
    {
        Text = Branding.Title;
        using (var ico = typeof(WizardForm).Assembly.GetManifestResourceStream("WindowIcon")!) Icon = new Icon(ico);
        Font = new("Segoe UI", 10);
        StartPosition = FormStartPosition.CenterScreen;
        FormBorderStyle = FormBorderStyle.FixedSingle;
        MaximizeBox = false;
        ClientSize = new(680, 470);
        AutoScaleMode = AutoScaleMode.Font;

        // The artwork keeps its 928 × 280 proportions across DPI scales.
        var banner = new PictureBox
        {
            Dock = DockStyle.Top, Height = 205, SizeMode = PictureBoxSizeMode.Zoom,
            BackColor = Color.FromArgb(7, 18, 38), AccessibleName = "Imagen promocional de FINAL FANTASY XIV: Evercold"
        };
        // GDI+ reads lazily from the source stream, so keep an independent copy.
        using (var png = Branding.Banner())
        using (var original = Image.FromStream(png)) banner.Image = new Bitmap(original);

        var layout = new TableLayoutPanel
        {
            Dock = DockStyle.Fill, Padding = new(22), ColumnCount = 2, RowCount = 5
        };
        layout.ColumnStyles.Add(new(SizeType.Percent, 100));
        layout.ColumnStyles.Add(new(SizeType.AutoSize));
        layout.RowStyles.Add(new(SizeType.AutoSize));
        layout.RowStyles.Add(new(SizeType.AutoSize));
        layout.RowStyles.Add(new(SizeType.Percent, 100));
        layout.RowStyles.Add(new(SizeType.AutoSize));
        layout.RowStyles.Add(new(SizeType.AutoSize));
        Controls.Add(layout);
        Controls.Add(banner);
        layout.Controls.Add(heading, 0, 0);
        layout.SetColumnSpan(heading, 2);
        layout.Controls.Add(folder, 0, 1);
        layout.Controls.Add(browseButton, 1, 1);
        layout.Controls.Add(status, 0, 2);
        layout.SetColumnSpan(status, 2);
        status.Margin = new(3, 12, 3, 8);

        void OpenSupport()
        {
            try { Process.Start(new ProcessStartInfo(Branding.SupportUrl) { UseShellExecute = true }); }
            catch (Exception ex) { status.Text = ex.Message; }
        }
        var author = new Label
        {
            Text = $"Créditos: {Branding.Author} ·", AutoSize = true, Anchor = AnchorStyles.Left, Margin = new(0, 0, 2, 0)
        };
        var supportIcon = new PictureBox
        {
            Size = new(14, 20), SizeMode = PictureBoxSizeMode.Zoom, Cursor = Cursors.Hand, Anchor = AnchorStyles.Left,
            Margin = new(2, 0, 0, 0), AccessibleName = "Buy Me a Coffee"
        };
        using (var png = typeof(WizardForm).Assembly.GetManifestResourceStream("SupportIcon")!)
        using (var original = Image.FromStream(png)) supportIcon.Image = new Bitmap(original);
        supportIcon.Click += (_, _) => OpenSupport();
        credits.Text = Branding.SupportText;
        credits.Anchor = AnchorStyles.Left;
        credits.Margin = Padding.Empty;
        credits.AccessibleName = $"{Branding.SupportText}. Abre la página de {Branding.Author}";
        credits.LinkClicked += (_, _) => OpenSupport();
        var creditsRow = new FlowLayoutPanel
        {
            AutoSize = true, Dock = DockStyle.Fill, WrapContents = false, Margin = new(3, 0, 3, 10)
        };
        creditsRow.Controls.AddRange([author, supportIcon, credits]);
        layout.Controls.Add(creditsRow, 0, 3);
        layout.SetColumnSpan(creditsRow, 2);

        var buttons = new FlowLayoutPanel
        {
            AutoSize = true, Dock = DockStyle.Fill, FlowDirection = FlowDirection.RightToLeft, WrapContents = false
        };
        buttons.Controls.AddRange([closeButton, advanceButton, openButton]);
        var footer = new TableLayoutPanel { AutoSize = true, Dock = DockStyle.Fill, ColumnCount = 2, Margin = Padding.Empty };
        footer.ColumnStyles.Add(new(SizeType.Percent, 100));
        footer.ColumnStyles.Add(new(SizeType.AutoSize));
        footer.Controls.Add(version, 0, 0);
        footer.Controls.Add(buttons, 1, 0);
        layout.Controls.Add(footer, 0, 4);
        layout.SetColumnSpan(footer, 2);
        AcceptButton = advanceButton;
        closeButton.Click += (_, _) => Close();
        folder.TextChanged += (_, _) => Reset();
        browseButton.Click += (_, _) =>
        {
            using var dialog = new FolderBrowserDialog
            {
                Description = "Elige la carpeta de la copia que contiene ffxiv-evercold-bench.exe.",
                UseDescriptionForTitle = true,
                ShowNewFolderButton = false
            };
            if (Directory.Exists(Target)) dialog.SelectedPath = Target;
            if (dialog.ShowDialog(this) == DialogResult.OK) folder.Text = dialog.SelectedPath;
        };
        advanceButton.Click += async (_, _) => await RunStep();
        openButton.Click += (_, _) =>
        {
            try
            {
                var target = Path.GetFullPath(Target);
                Process.Start(new ProcessStartInfo(Path.Combine(target, PatchInstaller.LauncherFile))
                    { WorkingDirectory = target, UseShellExecute = false });
            }
            catch (Exception ex) { status.Text = ex.Message; }
        };
        FormClosing += (_, e) => { if (busy) e.Cancel = true; };
        Reset();
    }

    // Accepts paths such as %USERPROFILE%\Downloads\ffxiv-evercold-bench-es-ES.
    private string Target => Environment.ExpandEnvironmentVariables(folder.Text.Trim());

    private void Reset()
    {
        heading.Text = "Elige una copia de la prueba";
        status.Text = "Selecciona la carpeta que contiene el ejecutable de la prueba y la carpeta game.";
        advanceButton.Text = "Validar carpeta";
        advanceButton.Visible = true;
        advanceButton.Enabled = !string.IsNullOrWhiteSpace(folder.Text);
        openButton.Visible = false;
        validated = false;
    }

    private async Task RunStep()
    {
        var target = Target;
        var apply = validated;
        busy = true;
        advanceButton.Enabled = browseButton.Enabled = folder.Enabled = closeButton.Enabled = false;
        status.Text = apply ? "Preparando y verificando los archivos de la modificación…" : "Comprobando los archivos con el manifiesto…";
        try
        {
            var result = await Task.Run(() => apply ? installer.Apply(target) : installer.Validate(target));
            if (result is PatchState.Installed or PatchState.Applied)
            {
                heading.Text = "Español disponible";
                status.Text = "Ejecuta la prueba: se mostrará en español. Si aparece en otro idioma, elige «Español (ES)» en su selector.";
                openButton.Visible = true;
                validated = false;
                return;
            }
            heading.Text = "Copia validada";
            status.Text = result switch
            {
                PatchState.Pending => "Hay una instalación interrumpida. Pulsa «Aplicar modificación» para completarla.",
                PatchState.Outdated => "La copia se modificó con una versión anterior del modificador. Pulsa «Aplicar modificación» para actualizarla.",
                _ => "Pulsa «Aplicar modificación» para añadir el español a esta copia."
            };
            advanceButton.Text = "Aplicar modificación";
            validated = true;
        }
        catch (Exception ex)
        {
            MessageBox.Show(this, ex.Message, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
            Reset();
            status.Text = ex.Message;
        }
        finally
        {
            busy = false;
            // Once Spanish is available, the only next step is opening the benchmark.
            advanceButton.Visible = advanceButton.Enabled = !openButton.Visible;
            browseButton.Enabled = folder.Enabled = closeButton.Enabled = true;
        }
    }
}
