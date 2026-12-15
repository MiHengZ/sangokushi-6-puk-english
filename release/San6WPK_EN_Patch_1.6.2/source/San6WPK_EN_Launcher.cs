// San6WPK_EN_Launcher.cs
// Bilingual launcher for Sangokushi VI with Power Up Kit (Steam).
// It contains none of Koei Tecmo's artwork: the background and button
// bitmaps are read at runtime from the installed San6WPK_Launcher.exe.
//
// Build (done by build_launcher.bat):
//   csc /target:winexe /out:San6WPK_EN_Launcher.exe San6WPK_EN_Launcher.cs
//
// Settings are stored in San6WPK_EN_Launcher.ini next to the EXE:
//   [Launcher]
//   Language=en            (en or ja)
//   GameJP=San6WPK.exe
//   GameEN=San6WPK_EN.exe
//   ReadmeEN=README_EN.txt (optional; Readme.txt is used if missing)

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;
using System.Globalization;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using System.Windows.Forms;

namespace San6Launcher
{
    static class Native
    {
        public const uint LOAD_LIBRARY_AS_DATAFILE = 0x00000002;
        public const uint LOAD_LIBRARY_AS_IMAGE_RESOURCE = 0x00000020;

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        public static extern IntPtr LoadLibraryEx(string lpFileName, IntPtr hFile, uint dwFlags);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern bool FreeLibrary(IntPtr hModule);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
        public static extern IntPtr FindResource(IntPtr hModule, string lpName, IntPtr lpType);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true, EntryPoint = "FindResourceW")]
        public static extern IntPtr FindResourceById(IntPtr hModule, IntPtr lpName, IntPtr lpType);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern IntPtr LoadResource(IntPtr hModule, IntPtr hResInfo);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern IntPtr LockResource(IntPtr hResData);

        [DllImport("kernel32.dll", SetLastError = true)]
        public static extern uint SizeofResource(IntPtr hModule, IntPtr hResInfo);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        public static extern uint GetPrivateProfileString(string section, string key, string def,
            StringBuilder retVal, uint size, string filePath);

        [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
        public static extern bool WritePrivateProfileString(string section, string key, string val, string filePath);
    }

    // Reads RT_BITMAP resources out of another EXE without running it.
    sealed class ResourceSource : IDisposable
    {
        IntPtr module = IntPtr.Zero;

        public ResourceSource(string path)
        {
            if (File.Exists(path))
                module = Native.LoadLibraryEx(path, IntPtr.Zero,
                    Native.LOAD_LIBRARY_AS_DATAFILE | Native.LOAD_LIBRARY_AS_IMAGE_RESOURCE);
        }

        public bool Ok { get { return module != IntPtr.Zero; } }

        public Bitmap GetBitmap(string name)
        {
            if (!Ok) return null;
            return FromResource(Native.FindResource(module, name, (IntPtr)2));
        }

        public Bitmap GetBitmap(int id)
        {
            if (!Ok) return null;
            return FromResource(Native.FindResourceById(module, (IntPtr)id, (IntPtr)2));
        }

        Bitmap FromResource(IntPtr hRes)
        {
            if (hRes == IntPtr.Zero) return null;
            IntPtr hData = Native.LoadResource(module, hRes);
            if (hData == IntPtr.Zero) return null;
            IntPtr p = Native.LockResource(hData);
            int size = (int)Native.SizeofResource(module, hRes);
            if (p == IntPtr.Zero || size < 40) return null;
            byte[] dib = new byte[size];
            Marshal.Copy(p, dib, 0, size);

            // Rebuild a .bmp file: BITMAPFILEHEADER + the DIB from the resource.
            int headerSize = BitConverter.ToInt32(dib, 0);
            int bitCount = BitConverter.ToInt16(dib, 14);
            int compression = headerSize >= 20 ? BitConverter.ToInt32(dib, 16) : 0;
            int clrUsed = headerSize >= 36 ? BitConverter.ToInt32(dib, 32) : 0;
            int palette = clrUsed != 0 ? clrUsed : (bitCount <= 8 ? (1 << bitCount) : 0);
            int masks = (compression == 3 && headerSize == 40) ? 12 : 0;
            int offBits = 14 + headerSize + masks + palette * 4;

            byte[] file = new byte[14 + size];
            file[0] = (byte)'B'; file[1] = (byte)'M';
            BitConverter.GetBytes(file.Length).CopyTo(file, 2);
            BitConverter.GetBytes(offBits).CopyTo(file, 10);
            Buffer.BlockCopy(dib, 0, file, 14, size);
            try
            {
                using (MemoryStream ms = new MemoryStream(file))
                using (Bitmap tmp = new Bitmap(ms))
                {
                    Bitmap copy = new Bitmap(tmp.Width, tmp.Height, PixelFormat.Format32bppArgb);
                    using (Graphics g = Graphics.FromImage(copy)) g.DrawImage(tmp, 0, 0, tmp.Width, tmp.Height);
                    return copy;
                }
            }
            catch { return null; }
        }

        public void Dispose()
        {
            if (module != IntPtr.Zero) { Native.FreeLibrary(module); module = IntPtr.Zero; }
        }
    }

    enum Lang { Japanese, English }

    // A button that draws one of four state images: Up, Hover (Focus), Down, Disabled.
    sealed class ImageButton : Control
    {
        public Bitmap ImgUp, ImgHover, ImgDown, ImgDisabled;
        bool hover, pressed;

        public ImageButton()
        {
            SetStyle(ControlStyles.AllPaintingInWmPaint | ControlStyles.OptimizedDoubleBuffer |
                     ControlStyles.UserPaint | ControlStyles.ResizeRedraw | ControlStyles.Selectable, true);
            // Clicks are raised by OnMouseUp/OnKeyDown below, not by the standard handling.
            SetStyle(ControlStyles.StandardClick | ControlStyles.StandardDoubleClick, false);
            Cursor = Cursors.Hand;
            TabStop = true;
        }

        public void SetImages(Bitmap up, Bitmap hov, Bitmap down, Bitmap dis)
        {
            ImgUp = up; ImgHover = hov; ImgDown = down; ImgDisabled = dis;
            if (up != null) Size = up.Size;
            Invalidate();
        }

        protected override void OnMouseEnter(EventArgs e) { hover = true; Invalidate(); base.OnMouseEnter(e); }
        protected override void OnMouseLeave(EventArgs e) { hover = false; pressed = false; Invalidate(); base.OnMouseLeave(e); }
        protected override void OnGotFocus(EventArgs e) { Invalidate(); base.OnGotFocus(e); }
        protected override void OnLostFocus(EventArgs e) { Invalidate(); base.OnLostFocus(e); }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            if (e.Button == MouseButtons.Left) { pressed = true; Focus(); Invalidate(); }
            base.OnMouseDown(e);
        }

        protected override void OnMouseUp(MouseEventArgs e)
        {
            bool fire = pressed && ClientRectangle.Contains(e.Location);
            pressed = false; Invalidate();
            base.OnMouseUp(e);
            if (fire) OnClick(EventArgs.Empty);
        }

        protected override void OnClick(EventArgs e)
        {
            // Clicks are raised from OnMouseUp / keyboard only.
            if (Enabled) base.OnClick(e);
        }

        protected override bool IsInputKey(Keys keyData)
        {
            return keyData == Keys.Enter || keyData == Keys.Space || base.IsInputKey(keyData);
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            if (e.KeyCode == Keys.Enter || e.KeyCode == Keys.Space) { e.Handled = true; OnClick(EventArgs.Empty); }
            base.OnKeyDown(e);
        }

        protected override void OnPaint(PaintEventArgs e)
        {
            Bitmap img = ImgUp;
            if (!Enabled) img = ImgDisabled ?? ImgUp;
            else if (pressed) img = ImgDown ?? ImgUp;
            else if (hover || Focused) img = ImgHover ?? ImgUp;
            if (img != null) e.Graphics.DrawImageUnscaled(img, 0, 0);
            else e.Graphics.Clear(Color.DimGray);
        }
    }

    sealed class LauncherForm : Form
    {
        const string LINK_REGISTER = "http://www.gamecity.ne.jp/member/steam/index.htm";
        const string LINK_SUPPORT = "http://www.gamecity.ne.jp/support/";
        const string LINK_SURVEY = "http://www.gamecity.ne.jp/member/steam/enquete.htm";
        const string LINK_MYGC = "https://my.gamecity.ne.jp/appmygc/MyGCLogin";

        // Japanese title: 三國志Ⅵ with パワーアップキット
        const string TITLE_JA = "三國志Ⅵ with パワーアップキット";
        const string TITLE_EN = "Romance of the Three Kingdoms VI with Power Up Kit";
        const string LANG_JA = "日本語"; // 日本語

        class ButtonDef
        {
            public string Res; public int Y; public string English; public EventHandler Action;
            public ImageButton Control;
            public Bitmap[] Ja; public Bitmap[] En;
        }

        readonly string baseDir;
        readonly string iniPath;
        readonly List<ButtonDef> buttons = new List<ButtonDef>();
        readonly ComboBox langBox;
        Lang lang;
        Process game;

        public LauncherForm()
        {
            baseDir = AppDomain.CurrentDomain.BaseDirectory;
            iniPath = Path.Combine(baseDir, "San6WPK_EN_Launcher.ini");

            FormBorderStyle = FormBorderStyle.FixedSingle;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            AutoScaleMode = AutoScaleMode.None;
            ClientSize = new Size(620, 400);
            BackColor = Color.FromArgb(23, 14, 11);
            KeyPreview = true;

            string koeiLauncher = Path.Combine(baseDir, "San6WPK_Launcher.exe");
            try { Icon = Icon.ExtractAssociatedIcon(koeiLauncher); } catch { }

            buttons.Add(new ButtonDef { Res = "GAME", Y = 34, English = "Start Game", Action = StartGame });
            buttons.Add(new ButtonDef { Res = "README", Y = 94, English = "Read Me First", Action = OpenReadme });
            buttons.Add(new ButtonDef { Res = "LINK", Y = 128, English = "Online Registration", Action = delegate { OpenUrl(LINK_REGISTER); } });
            buttons.Add(new ButtonDef { Res = "MANUAL", Y = 162, English = "Manual", Action = delegate { OpenFile("San6WPK.pdf"); } });
            buttons.Add(new ButtonDef { Res = "QUERY", Y = 196, English = "Support", Action = delegate { OpenUrl(LINK_SUPPORT); } });
            buttons.Add(new ButtonDef { Res = "LINKEN", Y = 230, English = "Survey", Action = delegate { OpenUrl(LINK_SURVEY); } });
            buttons.Add(new ButtonDef { Res = "LINKMG", Y = 264, English = "My GAMECITY", Action = delegate { OpenUrl(LINK_MYGC); } });
            buttons.Add(new ButtonDef { Res = "EXIT", Y = 304, English = "Exit", Action = delegate { Close(); } });

            using (ResourceSource src = new ResourceSource(koeiLauncher))
            {
                Bitmap bg = src.GetBitmap(200);
                if (bg != null) { BackgroundImage = bg; BackgroundImageLayout = ImageLayout.None; }

                foreach (ButtonDef b in buttons)
                {
                    b.Ja = new Bitmap[4];
                    string[] suffix = { "U", "F", "D", "X" };
                    for (int i = 0; i < 4; i++) b.Ja[i] = src.GetBitmap(b.Res + suffix[i]);
                    if (b.Ja[0] == null)
                    {
                        // Koei launcher not found: draw plain fallback buttons.
                        int h = b.Res == "GAME" ? 46 : 26;
                        for (int i = 0; i < 4; i++) b.Ja[i] = PlainButton(222, h, i);
                    }
                    for (int i = 0; i < 4; i++) if (b.Ja[i] == null) b.Ja[i] = b.Ja[0];
                    b.En = new Bitmap[4];
                    for (int i = 0; i < 4; i++) b.En[i] = RelabelButton(b.Ja[i], b.English, i == 3);

                    ImageButton c = new ImageButton();
                    c.Location = new Point(376, b.Y);
                    c.Size = b.Ja[0].Size;
                    c.Click += b.Action;
                    b.Control = c;
                    Controls.Add(c);
                }
            }

            langBox = new ComboBox();
            langBox.DropDownStyle = ComboBoxStyle.DropDownList;
            langBox.Items.Add(LANG_JA);
            langBox.Items.Add("English");
            langBox.Location = new Point(376, 6);
            langBox.Width = 222;
            langBox.TabIndex = 0;
            Controls.Add(langBox);
            for (int i = 0; i < buttons.Count; i++) buttons[i].Control.TabIndex = i + 1;

            lang = LoadLanguage();
            langBox.SelectedIndex = lang == Lang.English ? 1 : 0;
            langBox.SelectedIndexChanged += delegate
            {
                lang = langBox.SelectedIndex == 1 ? Lang.English : Lang.Japanese;
                WriteIni("Language", lang == Lang.English ? "en" : "ja");
                ApplyLanguage();
            };
            ApplyLanguage();

            Shown += delegate { buttons[0].Control.Focus(); };
        }

        protected override void OnKeyDown(KeyEventArgs e)
        {
            if (e.KeyCode == Keys.Escape) { e.Handled = true; Close(); }
            base.OnKeyDown(e);
        }

        void ApplyLanguage()
        {
            Text = lang == Lang.English ? TITLE_EN : TITLE_JA;
            foreach (ButtonDef b in buttons)
            {
                Bitmap[] s = lang == Lang.English ? b.En : b.Ja;
                b.Control.SetImages(s[0], s[1], s[2], s[3]);
            }
        }

        // ---------- images ----------

        // Erases the Japanese caption by blending each row between the left and
        // right edges of the button face, then draws the English caption.
        static Bitmap RelabelButton(Bitmap src, string text, bool disabled)
        {
            int w = src.Width, h = src.Height;
            Bitmap dst = new Bitmap(src);
            int left = h > 30 ? 9 : 6; // first column of the button face (inside the gold frame)
            int right = w - 1 - left;
            for (int y = 0; y < h; y++)
            {
                Color a = src.GetPixel(left, y), b = src.GetPixel(right, y);
                for (int x = left + 1; x < right; x++)
                {
                    float t = (float)(x - left) / (right - left);
                    dst.SetPixel(x, y, Color.FromArgb(
                        (int)Math.Round(a.R + (b.R - a.R) * t),
                        (int)Math.Round(a.G + (b.G - a.G) * t),
                        (int)Math.Round(a.B + (b.B - a.B) * t)));
                }
            }
            using (Graphics g = Graphics.FromImage(dst))
            {
                g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
                g.SmoothingMode = SmoothingMode.AntiAlias;
                float size = h > 30 ? 24f : 15f;
                Font font = MakeFont(size);
                // Shrink if a caption would not fit.
                while (g.MeasureString(text, font).Width > w - 2 * left - 8 && size > 8f)
                {
                    font.Dispose(); size -= 1f; font = MakeFont(size);
                }
                using (font)
                using (StringFormat sf = new StringFormat())
                using (SolidBrush br = new SolidBrush(disabled ? Color.FromArgb(90, 88, 84) : Color.FromArgb(32, 20, 10)))
                {
                    sf.Alignment = StringAlignment.Center;
                    sf.LineAlignment = StringAlignment.Center;
                    RectangleF r = new RectangleF(0, h > 30 ? 0 : -1, w, h - (h > 30 ? 0 : 1));
                    g.DrawString(text, font, br, r, sf);
                }
            }
            return dst;
        }

        static Font MakeFont(float px)
        {
            string[] families = { "Times New Roman", "Georgia", "Segoe UI" };
            foreach (string f in families)
            {
                try
                {
                    Font font = new Font(f, px, FontStyle.Bold, GraphicsUnit.Pixel);
                    if (font.Name == f) return font;
                    font.Dispose();
                }
                catch { }
            }
            return new Font(FontFamily.GenericSerif, px, FontStyle.Bold, GraphicsUnit.Pixel);
        }

        static Bitmap PlainButton(int w, int h, int state)
        {
            Color top, bottom;
            switch (state)
            {
                case 1: top = Color.FromArgb(255, 220, 90); bottom = Color.FromArgb(240, 180, 20); break;
                case 2: top = Color.FromArgb(255, 180, 40); bottom = Color.FromArgb(250, 150, 0); break;
                case 3: top = Color.FromArgb(150, 148, 144); bottom = Color.FromArgb(120, 118, 114); break;
                default: top = Color.FromArgb(240, 238, 222); bottom = Color.FromArgb(224, 220, 175); break;
            }
            Bitmap bmp = new Bitmap(w, h);
            using (Graphics g = Graphics.FromImage(bmp))
            using (LinearGradientBrush br = new LinearGradientBrush(new Rectangle(0, 0, w, h), top, bottom, 90f))
            using (Pen pen = new Pen(Color.FromArgb(190, 130, 20), 2f))
            {
                g.FillRectangle(br, 0, 0, w, h);
                g.DrawRectangle(pen, 1, 1, w - 2, h - 2);
            }
            return bmp;
        }

        // ---------- settings ----------

        string ReadIni(string key, string def)
        {
            StringBuilder sb = new StringBuilder(512);
            Native.GetPrivateProfileString("Launcher", key, def, sb, (uint)sb.Capacity, iniPath);
            return sb.ToString().Trim();
        }

        void WriteIni(string key, string value)
        {
            try { Native.WritePrivateProfileString("Launcher", key, value, iniPath); } catch { }
        }

        Lang LoadLanguage()
        {
            string v = ReadIni("Language", "").ToLowerInvariant();
            if (v == "ja" || v == "jp" || v == "japanese") return Lang.Japanese;
            if (v == "en" || v == "english") return Lang.English;
            return CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "ja" ? Lang.Japanese : Lang.English;
        }

        // ---------- actions ----------

        void StartGame(object sender, EventArgs e)
        {
            string exe = lang == Lang.English ? ReadIni("GameEN", "San6WPK_EN.exe") : ReadIni("GameJP", "San6WPK.exe");
            string path = Path.IsPathRooted(exe) ? exe : Path.Combine(baseDir, exe);
            if (!File.Exists(path))
            {
                Message(lang == Lang.English
                    ? "The game program was not found:\n" + path
                    : "ゲーム本体が見つかりません。\n" + path);
                return;
            }
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(path);
                psi.WorkingDirectory = Path.GetDirectoryName(path);
                psi.UseShellExecute = false;
                game = Process.Start(psi);
            }
            catch (Exception ex)
            {
                Message(ex.Message);
                return;
            }
            // Stay alive (hidden) until the game closes, so Steam keeps counting play time.
            Hide();
            Thread t = new Thread(WaitForGame);
            t.IsBackground = true;
            t.Start();
        }

        void WaitForGame()
        {
            try { if (game != null) game.WaitForExit(); } catch { }
            try { BeginInvoke((MethodInvoker)delegate { Close(); }); } catch { }
        }

        void OpenReadme(object sender, EventArgs e)
        {
            if (lang == Lang.English)
            {
                string en = ReadIni("ReadmeEN", "README_EN.txt");
                if (File.Exists(Path.Combine(baseDir, en))) { OpenFile(en); return; }
            }
            OpenFile("Readme.txt");
        }

        void OpenFile(string name)
        {
            string path = Path.Combine(baseDir, name);
            if (!File.Exists(path))
            {
                Message(lang == Lang.English
                    ? "File not found:\n" + path
                    : "ファイルが見つかりません。\n" + path);
                return;
            }
            Shell(path);
        }

        void OpenUrl(string url) { Shell(url); }

        void Shell(string target)
        {
            try
            {
                ProcessStartInfo psi = new ProcessStartInfo(target);
                psi.UseShellExecute = true;
                Process.Start(psi);
            }
            catch (Exception ex) { Message(ex.Message); }
        }

        void Message(string text)
        {
            MessageBox.Show(this, text, Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
    }

    static class Program
    {
        [STAThread]
        static void Main(string[] args)
        {
            // Steam passes the original command (%command%) as arguments; they are ignored.
            bool created;
            using (Mutex m = new Mutex(true, "San6WPK_EN_Launcher_SingleInstance", out created))
            {
                if (!created) return;
                Application.EnableVisualStyles();
                Application.SetCompatibleTextRenderingDefault(false);
                Application.Run(new LauncherForm());
            }
        }
    }
}
