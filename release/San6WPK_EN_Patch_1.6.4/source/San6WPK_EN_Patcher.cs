// San6WPK_EN_Patcher.cs
// Installs the English patch for Sangokushi VI with Power Up Kit (Steam).
//
// Everything English is built on the player's PC from the player's own game files:
//  - San6WPK_EN.exe: SteamStub DRM removed from a copy of San6WPK.exe, then San6WPK_EN.patch applied
//  - MESSAGE.EN and the graphics .EN files: San6WPK_EN.patch applied to the original .S6 files
// The patch file holds only "copy these bytes from your file" instructions and our own new data.
// No original game file is modified.
//
// Build: csc /target:winexe /out:San6WPK_EN_Patcher.exe San6WPK_EN_Patcher.cs  (see build_release.bat)

using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace San6Patcher
{
    // ------------------------------------------------------------------ patch file
    sealed class PatchFile
    {
        public const string Magic = "RTK6PAT1";
        public string Version;
        public byte[] ExeSha;
        public List<Entry> Files = new List<Entry>();

        public sealed class Op { public bool Add; public long Offset; public long Length; public byte[] Data; }
        public sealed class Entry
        {
            public string Target, Source;
            public byte[] SourceSha, TargetSha;
            public long TargetSize;
            public int Mode;                  // 0 = plain, 1 = LS11 archive
            public List<Op> Ops;              // mode 0
            public List<List<Op>> Blocks;     // mode 1: null = keep compressed block
        }

        public static PatchFile Load(string path)
        {
            byte[] all = File.ReadAllBytes(path);
            if (all.Length < 8 || Encoding.ASCII.GetString(all, 0, 8) != Magic)
                throw new Exception("Not a patch file: " + path);
            MemoryStream body = new MemoryStream();
            using (DeflateStream z = new DeflateStream(new MemoryStream(all, 8, all.Length - 8), CompressionMode.Decompress))
                z.CopyTo(body);
            body.Position = 0;
            PatchFile p = new PatchFile();
            p.Version = ReadStr(body);
            p.ExeSha = ReadBytes(body, 32);
            long n = ReadVar(body);
            for (long i = 0; i < n; i++)
            {
                Entry e = new Entry();
                e.Target = ReadStr(body); e.Source = ReadStr(body);
                e.SourceSha = ReadBytes(body, 32);
                e.TargetSize = ReadVar(body);
                e.TargetSha = ReadBytes(body, 32);
                e.Mode = (int)ReadVar(body);
                if (e.Mode == 0) e.Ops = ReadOps(body);
                else
                {
                    e.Blocks = new List<List<Op>>();
                    long nb = ReadVar(body);
                    for (long b = 0; b < nb; b++)
                        e.Blocks.Add(ReadVar(body) == 0 ? null : ReadOps(body));
                }
                p.Files.Add(e);
            }
            return p;
        }

        static List<Op> ReadOps(Stream s)
        {
            List<Op> ops = new List<Op>();
            long n = ReadVar(s);
            for (long i = 0; i < n; i++)
            {
                Op o = new Op();
                if (ReadVar(s) == 0) { o.Offset = ReadVar(s); o.Length = ReadVar(s); }
                else { o.Add = true; o.Length = ReadVar(s); o.Data = ReadBytes(s, (int)o.Length); }
                ops.Add(o);
            }
            return ops;
        }

        static long ReadVar(Stream s)
        {
            long n = 0; int shift = 0;
            while (true)
            {
                int b = s.ReadByte();
                if (b < 0) throw new EndOfStreamException();
                n |= (long)(b & 0x7F) << shift; shift += 7;
                if (b < 0x80) return n;
            }
        }

        static byte[] ReadBytes(Stream s, int n)
        {
            byte[] b = new byte[n]; int got = 0;
            while (got < n) { int r = s.Read(b, got, n - got); if (r <= 0) throw new EndOfStreamException(); got += r; }
            return b;
        }

        static string ReadStr(Stream s) { return Encoding.UTF8.GetString(ReadBytes(s, (int)ReadVar(s))); }

        public static byte[] Apply(byte[] src, List<Op> ops)
        {
            MemoryStream o = new MemoryStream();
            foreach (Op op in ops)
            {
                if (op.Add) o.Write(op.Data, 0, op.Data.Length);
                else
                {
                    if (op.Offset < 0 || op.Offset + op.Length > src.Length) throw new Exception("Patch refers outside the source file.");
                    o.Write(src, (int)op.Offset, (int)op.Length);
                }
            }
            return o.ToArray();
        }
    }

    // ------------------------------------------------------------------ Koei LS11 archive (as tools/ls11.py)
    static class Ls11
    {
        public struct Ent { public int C, U, O; }

        static int BE(byte[] d, int p) { return (d[p] << 24) | (d[p + 1] << 16) | (d[p + 2] << 8) | d[p + 3]; }
        static void PutBE(List<byte> l, int v) { l.Add((byte)(v >> 24)); l.Add((byte)(v >> 16)); l.Add((byte)(v >> 8)); l.Add((byte)v); }

        public static List<Ent> Parse(byte[] d)
        {
            if (d.Length < 272 || d[0] != 'L' || d[1] != 'S' || d[2] != '1' || d[3] != '1') throw new Exception("Not an LS11 archive.");
            List<Ent> e = new List<Ent>(); int p = 16 + 256;
            while (true)
            {
                Ent x; x.C = BE(d, p); x.U = BE(d, p + 4); x.O = BE(d, p + 8);
                if (x.C == 0) break;
                e.Add(x); p += 12;
            }
            return e;
        }

        sealed class BitReader
        {
            readonly byte[] d; int p, b;
            public BitReader(byte[] data, int start) { d = data; p = start; }
            int Bit() { int v = (d[p] >> (7 - b)) & 1; b++; if (b == 8) { b = 0; p++; } return v; }
            public int Num()
            {
                int c1 = 0, n = 0;
                while (true) { int bit = Bit(); c1 = (c1 << 1) | bit; n++; if (bit == 0) break; }
                int c2 = 0;
                for (int i = 0; i < n; i++) c2 = (c2 << 1) | Bit();
                return c1 + c2;
            }
        }

        public static byte[] Decode(byte[] file, Ent e, byte[] dic)
        {
            byte[] outb = new byte[e.U];
            if (e.C == e.U) { Buffer.BlockCopy(file, e.O, outb, 0, e.U); return outb; }
            BitReader r = new BitReader(file, e.O); int n = 0;
            while (n < e.U)
            {
                int c = r.Num();
                if (c < 256) outb[n++] = dic[c];
                else
                {
                    int off = c - 256, len = r.Num() + 3, st = n - off;
                    for (int i = 0; i < len; i++) outb[n++] = outb[st + i];
                }
            }
            return outb;
        }

        sealed class BitWriter
        {
            readonly List<byte> o = new List<byte>(); int cur, n;
            void Bit(int v) { cur = (cur << 1) | v; n++; if (n == 8) { o.Add((byte)cur); cur = 0; n = 0; } }
            public void Num(int v)
            {
                int k = 1;
                while (v >= (1 << k) - 2 + (1 << k)) k++;
                int c1 = (1 << k) - 2, c2 = v - c1;
                for (int i = k - 1; i >= 0; i--) Bit((c1 >> i) & 1);
                for (int i = k - 1; i >= 0; i--) Bit((c2 >> i) & 1);
            }
            public byte[] Done() { while (n != 0) Bit(0); return o.ToArray(); }
        }

        // identical to tools/ls11.py encode_block (window 4096, max length 258, most recent match first)
        public static byte[] Encode(byte[] raw, byte[] dic)
        {
            int[] inv = new int[256];
            for (int i = 0; i < 256; i++) inv[i] = -1;
            for (int i = 0; i < 256; i++) inv[dic[i]] = i;      // last index wins, as in the Python dict
            BitWriter w = new BitWriter();
            Dictionary<int, List<int>> heads = new Dictionary<int, List<int>>();
            int n = raw.Length, pos = 0;
            while (pos < n)
            {
                int best = 0, bo = 0;
                if (pos + 3 <= n)
                {
                    List<int> lst;
                    if (heads.TryGetValue(Key(raw, pos), out lst))
                    {
                        for (int j = lst.Count - 1; j >= 0; j--)
                        {
                            int c = lst[j];
                            if (pos - c > 4096) break;
                            int l = 3;
                            while (pos + l < n && l < 258 && raw[c + l] == raw[pos + l]) l++;
                            if (l > best) { best = l; bo = pos - c; }
                            if (l == 258) break;
                        }
                    }
                }
                if (best >= 3)
                {
                    w.Num(256 + bo); w.Num(best - 3);
                    for (int k = 0; k < best; k++) AddHead(heads, raw, pos + k);
                    pos += best;
                }
                else
                {
                    if (inv[raw[pos]] < 0) throw new Exception("LS11: byte not in dictionary.");
                    w.Num(inv[raw[pos]]); AddHead(heads, raw, pos); pos++;
                }
            }
            return w.Done();
        }

        static int Key(byte[] r, int p) { return (r[p] << 16) | (r[p + 1] << 8) | r[p + 2]; }
        static void AddHead(Dictionary<int, List<int>> h, byte[] r, int p)
        {
            if (p + 3 > r.Length) return;
            int k = Key(r, p); List<int> l;
            if (!h.TryGetValue(k, out l)) { l = new List<int>(); h[k] = l; }
            l.Add(p);
        }

        // same layout as tools/msgbuild.py: original header + dictionary, kept blocks verbatim, others re-encoded
        public static byte[] Rebuild(byte[] src, List<List<PatchFile.Op>> blocks)
        {
            List<Ent> ents = Parse(src);
            if (ents.Count != blocks.Count) throw new Exception("LS11: block count differs.");
            byte[] dic = new byte[256]; Buffer.BlockCopy(src, 16, dic, 0, 256);
            List<byte[]> enc = new List<byte[]>(); List<int> rawLen = new List<int>();
            for (int i = 0; i < ents.Count; i++)
            {
                Ent e = ents[i];
                if (blocks[i] == null)
                {
                    byte[] c = new byte[e.C]; Buffer.BlockCopy(src, e.O, c, 0, e.C);
                    enc.Add(c); rawLen.Add(e.U);
                }
                else
                {
                    byte[] raw = PatchFile.Apply(Decode(src, e, dic), blocks[i]);
                    enc.Add(Encode(raw, dic)); rawLen.Add(raw.Length);
                }
            }
            List<byte> outb = new List<byte>();
            for (int i = 0; i < 272; i++) outb.Add(src[i]);
            int off = 16 + 256 + 12 * enc.Count + 4;
            for (int i = 0; i < enc.Count; i++) { PutBE(outb, enc[i].Length); PutBE(outb, rawLen[i]); PutBE(outb, off); off += enc[i].Length; }
            for (int i = 0; i < 4; i++) outb.Add(0);
            foreach (byte[] e in enc) outb.AddRange(e);
            return outb.ToArray();
        }
    }

    // ------------------------------------------------------------------ SteamStub 3.1 (x86) removal (as tools/unsteamstub.py)
    static class SteamStub
    {
        static uint U32(byte[] d, int p) { return BitConverter.ToUInt32(d, p); }

        public static byte[] Remove(byte[] exe)
        {
            byte[] d = (byte[])exe.Clone();
            int pe = (int)U32(d, 0x3C);
            int nsec = BitConverter.ToUInt16(d, pe + 6);
            int opt = pe + 24;
            int sec = opt + BitConverter.ToUInt16(d, pe + 20);
            uint ep = U32(d, opt + 16);
            int epOff = RvaToOff(d, sec, nsec, ep);
            if (epOff < 0xF0) throw new Exception("DRM header not found.");

            byte[] h = new byte[0xF0];
            Buffer.BlockCopy(d, epOff - 0xF0, h, 0, 0xF0);
            uint key = U32(h, 0);
            for (int x = 4; x < 0xF0; x += 4)
            {
                uint v = U32(h, x);
                BitConverter.GetBytes(v ^ key).CopyTo(h, x);
                key = v;
            }
            if (U32(h, 4) != 0xC0DEC0DF) throw new Exception("Unknown DRM version (expected SteamStub 3.1).");
            uint oep = U32(h, 0x20);
            uint codeVa = U32(h, 0x48);
            byte[] aesKey = new byte[32]; Buffer.BlockCopy(h, 0x58, aesKey, 0, 32);
            byte[] iv = new byte[16]; Buffer.BlockCopy(h, 0x78, iv, 0, 16);
            byte[] stolen = new byte[16]; Buffer.BlockCopy(h, 0x88, stolen, 0, 16);

            int raw = -1, rsize = 0;
            for (int i = 0; i < nsec; i++)
            {
                int s = sec + 40 * i;
                if (U32(d, s + 12) == codeVa) { rsize = (int)U32(d, s + 16); raw = (int)U32(d, s + 20); }
            }
            if (raw < 0) throw new Exception("Code section not found.");

            byte[] ivd;
            using (Aes a = new AesManaged())
            {
                a.Key = aesKey; a.Mode = CipherMode.ECB; a.Padding = PaddingMode.None;
                using (ICryptoTransform t = a.CreateDecryptor()) ivd = t.TransformFinalBlock(iv, 0, 16);
            }
            int total = (16 + rsize) / 16 * 16;
            byte[] enc = new byte[total];
            Buffer.BlockCopy(stolen, 0, enc, 0, 16);
            Buffer.BlockCopy(d, raw, enc, 16, total - 16);
            byte[] dec;
            using (Aes a = new AesManaged())
            {
                a.Key = aesKey; a.IV = ivd; a.Mode = CipherMode.CBC; a.Padding = PaddingMode.None;
                using (ICryptoTransform t = a.CreateDecryptor()) dec = t.TransformFinalBlock(enc, 0, total);
            }
            int copy = Math.Min(rsize, dec.Length);
            Buffer.BlockCopy(dec, 0, d, raw, copy);
            for (int i = copy; i < rsize; i++) d[raw + i] = 0;
            BitConverter.GetBytes(oep).CopyTo(d, opt + 16);
            return d;
        }

        static int RvaToOff(byte[] d, int sec, int nsec, uint rva)
        {
            for (int i = 0; i < nsec; i++)
            {
                int s = sec + 40 * i;
                uint vs = U32(d, s + 8), va = U32(d, s + 12), rs = U32(d, s + 16), ra = U32(d, s + 20);
                if (rva >= va && rva < va + Math.Max(vs, rs)) return (int)(rva - va + ra);
            }
            throw new Exception("Entry point outside the sections.");
        }
    }

    // ------------------------------------------------------------------ installer
    static class Installer
    {
        public const string PatchName = "San6WPK_EN.patch";
        public const string LauncherName = "San6WPK_EN_Launcher.exe";
        public const string ReadmeName = "README_EN.txt";
        public static readonly string[] Extra = { LauncherName, ReadmeName };
        public static readonly string[] Generated = { "San6WPK_EN_Launcher.ini" };

        public static string Hex(byte[] b) { StringBuilder s = new StringBuilder(); foreach (byte x in b) s.Append(x.ToString("x2")); return s.ToString(); }
        public static byte[] Sha(byte[] b) { using (SHA256 h = SHA256.Create()) return h.ComputeHash(b); }
        static bool Same(byte[] a, byte[] b) { if (a.Length != b.Length) return false; for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false; return true; }

        public static string FindFile(string dir, string name)
        {
            foreach (string f in Directory.GetFiles(dir))
                if (string.Equals(Path.GetFileName(f), name, StringComparison.OrdinalIgnoreCase)) return f;
            return null;
        }

        public static void Install(string game, string here, Action<string> log)
        {
            PatchFile p = PatchFile.Load(Path.Combine(here, PatchName));
            log("English Patch " + p.Version);
            string exePath = FindFile(game, "San6WPK.exe");
            if (exePath == null) throw new Exception("San6WPK.exe was not found in this folder.");
            byte[] exe = File.ReadAllBytes(exePath);
            if (!Same(Sha(exe), p.ExeSha))
                throw new Exception("San6WPK.exe is not the Steam version this patch was made for.\r\n" +
                                    "If Steam updated the game, please look for a newer patch. Nothing was changed.");
            log("San6WPK.exe: Steam version found.");

            // build everything in memory first, write only when all results check out
            Dictionary<string, byte[]> sources = new Dictionary<string, byte[]>(StringComparer.OrdinalIgnoreCase);
            List<KeyValuePair<string, byte[]>> results = new List<KeyValuePair<string, byte[]>>();
            foreach (PatchFile.Entry e in p.Files)
            {
                byte[] src;
                if (!sources.TryGetValue(e.Source, out src))
                {
                    if (string.Equals(e.Source, "San6WPK.exe", StringComparison.OrdinalIgnoreCase))
                    {
                        log("Removing the DRM from a copy of San6WPK.exe...");
                        src = SteamStub.Remove(exe);
                    }
                    else
                    {
                        string sp = FindFile(game, e.Source);
                        if (sp == null) throw new Exception(e.Source + " was not found in the game folder. Nothing was changed.");
                        src = File.ReadAllBytes(sp);
                    }
                    sources[e.Source] = src;
                }
                if (!Same(Sha(src), e.SourceSha))
                    throw new Exception(e.Source + " differs from the Steam version (modified or damaged file?).\r\n" +
                                        "Use Steam's \"Verify integrity of game files\" and try again. Nothing was changed.");
                log("Building " + e.Target + "...");
                byte[] outb = e.Mode == 0 ? PatchFile.Apply(src, e.Ops) : Ls11.Rebuild(src, e.Blocks);
                byte[] h = Sha(outb);
                if (outb.Length != e.TargetSize || !Same(h, e.TargetSha))
                    throw new Exception(e.Target + ": the result does not match the expected file. Nothing was changed.");
                log("  " + e.Target + "  OK  (" + Hex(h).Substring(0, 16) + ")");
                results.Add(new KeyValuePair<string, byte[]>(e.Target, outb));
            }

            foreach (KeyValuePair<string, byte[]> r in results)
                File.WriteAllBytes(Path.Combine(game, r.Key), r.Value);
            foreach (string x in Extra)
            {
                string s = Path.Combine(here, x), dst = Path.Combine(game, x);
                if (string.Equals(Path.GetFullPath(s), Path.GetFullPath(dst), StringComparison.OrdinalIgnoreCase)) continue;
                if (File.Exists(s)) File.Copy(s, dst, true);
                else log("Note: " + x + " not found next to the patcher, skipped.");
            }
            log("Installed " + results.Count + " files and the launcher.");
        }

        public static int Uninstall(string game, string here, Action<string> log)
        {
            List<string> names = new List<string>();
            try { foreach (PatchFile.Entry e in PatchFile.Load(Path.Combine(here, PatchName)).Files) names.Add(e.Target); }
            catch
            {
                names.AddRange(new string[] { "San6WPK_EN.exe", "MESSAGE.EN", "MAINSPR.EN", "MAINSMR.EN", "MAINAUT.EN",
                    "MAINWIN.EN", "TOSHI.EN", "HEXUNIT.EN", "IKBKGND.EN", "IKMODE.EN", "SSLG.EN" });
            }
            bool sameFolder = string.Equals(Path.GetFullPath(game).TrimEnd('\\'), Path.GetFullPath(here).TrimEnd('\\'), StringComparison.OrdinalIgnoreCase);
            if (!sameFolder) names.AddRange(Extra);       // don't delete the patcher's own companions
            names.AddRange(Generated);
            int n = 0;
            foreach (string name in names)
            {
                string f = FindFile(game, name);
                if (f == null) continue;
                File.Delete(f); n++; log("Deleted " + name);
            }
            return n;
        }

        // Steam library folders that contain San6WPK
        public static string Detect(string here)
        {
            if (FindFile(here, "San6WPK.exe") != null) return here;
            List<string> roots = new List<string>();
            foreach (string key in new string[] { @"HKEY_CURRENT_USER\Software\Valve\Steam", @"HKEY_LOCAL_MACHINE\SOFTWARE\WOW6432Node\Valve\Steam", @"HKEY_LOCAL_MACHINE\SOFTWARE\Valve\Steam" })
            {
                foreach (string val in new string[] { "SteamPath", "InstallPath" })
                {
                    try { string v = Registry.GetValue(key, val, null) as string; if (!string.IsNullOrEmpty(v)) roots.Add(v.Replace('/', '\\')); }
                    catch { }
                }
            }
            List<string> libs = new List<string>();
            foreach (string r in roots)
            {
                libs.Add(r);
                string vdf = Path.Combine(r, @"steamapps\libraryfolders.vdf");
                if (!File.Exists(vdf)) continue;
                try
                {
                    foreach (string line in File.ReadAllLines(vdf))
                    {
                        string t = line.Trim();
                        if (!t.StartsWith("\"path\"", StringComparison.OrdinalIgnoreCase)) continue;
                        int a = t.IndexOf('"', 6), b = t.LastIndexOf('"');
                        if (a >= 0 && b > a) libs.Add(t.Substring(a + 1, b - a - 1).Replace(@"\\", @"\"));
                    }
                }
                catch { }
            }
            foreach (string l in libs)
            {
                string g = Path.Combine(l, @"steamapps\common\San6WPK");
                if (Directory.Exists(g) && FindFile(g, "San6WPK.exe") != null) return g;
            }
            return "";
        }
    }

    // ------------------------------------------------------------------ window
    sealed class PatcherForm : Form
    {
        readonly string here = AppDomain.CurrentDomain.BaseDirectory;
        readonly TextBox folder, logBox, optionBox;
        readonly Button browse, install, uninstall, close, copy;
        readonly Label optionLabel;

        public PatcherForm()
        {
            string version = "";
            try { version = " " + PatchFile.Load(Path.Combine(here, Installer.PatchName)).Version; } catch { }
            Text = "Romance of the Three Kingdoms VI with Power Up Kit - English Patch" + version;
            FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            Font = new Font("Tahoma", 8.25f);
            ClientSize = new Size(600, 430);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            Label l1 = new Label(); l1.Text = "Game folder (the folder that contains San6WPK.exe):";
            l1.SetBounds(12, 12, 576, 16); Controls.Add(l1);
            folder = new TextBox(); folder.SetBounds(12, 30, 490, 22); Controls.Add(folder);
            browse = new Button(); browse.Text = "Browse..."; browse.SetBounds(508, 29, 80, 24); Controls.Add(browse);
            browse.Click += delegate { Browse(); };

            install = new Button(); install.Text = "Install"; install.SetBounds(12, 62, 100, 28); Controls.Add(install);
            uninstall = new Button(); uninstall.Text = "Uninstall"; uninstall.SetBounds(118, 62, 100, 28); Controls.Add(uninstall);
            close = new Button(); close.Text = "Close"; close.SetBounds(488, 62, 100, 28); Controls.Add(close);
            install.Click += delegate { Run(true); };
            uninstall.Click += delegate { Run(false); };
            close.Click += delegate { Close(); };

            logBox = new TextBox(); logBox.Multiline = true; logBox.ReadOnly = true; logBox.ScrollBars = ScrollBars.Vertical;
            logBox.BackColor = SystemColors.Window; logBox.SetBounds(12, 100, 576, 220); Controls.Add(logBox);

            optionLabel = new Label(); optionLabel.SetBounds(12, 330, 576, 44);
            optionLabel.Text = "After installing: in Steam, right-click the game > Properties > General > Launch Options,\r\n" +
                               "and paste this line (it is copied to the clipboard). Clear it again to go back to the original launcher.";
            Controls.Add(optionLabel);
            optionBox = new TextBox(); optionBox.ReadOnly = true; optionBox.SetBounds(12, 378, 490, 22); Controls.Add(optionBox);
            copy = new Button(); copy.Text = "Copy"; copy.SetBounds(508, 377, 80, 24); Controls.Add(copy);
            copy.Click += delegate { CopyLine(); };
            optionLabel.Enabled = optionBox.Enabled = copy.Enabled = false;

            folder.Text = Installer.Detect(here);
            Log(folder.Text.Length > 0 ? "Game found: " + folder.Text : "The game folder was not found automatically. Use Browse... to choose it.");
            if (!File.Exists(Path.Combine(here, Installer.PatchName)))
                Log("Warning: " + Installer.PatchName + " must be in the same folder as this program.");
        }

        void Browse()
        {
            using (FolderBrowserDialog d = new FolderBrowserDialog())
            {
                d.Description = "Choose the San6WPK game folder (it contains San6WPK.exe).";
                if (Directory.Exists(folder.Text)) d.SelectedPath = folder.Text;
                if (d.ShowDialog(this) == DialogResult.OK) folder.Text = d.SelectedPath;
            }
        }

        void Log(string s)
        {
            if (InvokeRequired) { BeginInvoke((MethodInvoker)delegate { Log(s); }); return; }
            logBox.AppendText(s + "\r\n");
        }

        void Busy(bool b)
        {
            install.Enabled = uninstall.Enabled = browse.Enabled = close.Enabled = folder.Enabled = !b;
            UseWaitCursor = b;
        }

        void Run(bool doInstall)
        {
            string game = folder.Text.Trim();
            if (!Directory.Exists(game) || Installer.FindFile(game, "San6WPK.exe") == null)
            {
                MessageBox.Show(this, "San6WPK.exe was not found in this folder.", Text, MessageBoxButtons.OK, MessageBoxIcon.Warning);
                return;
            }
            if (!doInstall && MessageBox.Show(this, "Remove the English patch files from this folder?\r\nThe original game files are not touched.",
                    Text, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return;
            Busy(true);
            Thread t = new Thread(delegate ()
            {
                string error = null; int removed = 0;
                try
                {
                    if (doInstall) Installer.Install(game, here, Log);
                    else removed = Installer.Uninstall(game, here, Log);
                }
                catch (Exception ex) { error = ex.Message; }
                BeginInvoke((MethodInvoker)delegate
                {
                    Busy(false);
                    if (error != null)
                    {
                        Log("Error: " + error);
                        MessageBox.Show(this, error, Text, MessageBoxButtons.OK, MessageBoxIcon.Error);
                    }
                    else if (doInstall) Done(game);
                    else
                    {
                        Log(removed + " files removed. Remember to clear the Launch Options in Steam.");
                        optionBox.Text = ""; optionLabel.Enabled = optionBox.Enabled = copy.Enabled = false;
                    }
                });
            });
            t.IsBackground = true;
            t.Start();
        }

        void Done(string game)
        {
            optionBox.Text = "\"" + Path.Combine(game, Installer.LauncherName) + "\" %command%";
            optionLabel.Enabled = optionBox.Enabled = copy.Enabled = true;
            CopyLine();
            Log("Done. The Launch Options line below is on the clipboard.");
            MessageBox.Show(this, "The English patch is installed.\r\n\r\nLast step: in Steam, right-click the game > Properties > General >\r\n" +
                "Launch Options, and paste the line (already copied to the clipboard).", Text, MessageBoxButtons.OK, MessageBoxIcon.Information);
        }

        void CopyLine()
        {
            if (optionBox.Text.Length == 0) return;
            try { Clipboard.SetText(optionBox.Text); } catch { }
        }
    }

    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new PatcherForm());
        }
    }
}
