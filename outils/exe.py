"""Pose Tenjin.exe sur le Bureau : python outils/exe.py

shortcut: un lanceur qui a besoin de ce dossier et de son .venv, à remplacer par un vrai installateur pour distribuer Tenjin.
"""
import pathlib
import subprocess
import tempfile

from PIL import Image, ImageDraw

R = pathlib.Path(__file__).resolve().parent.parent
CSC = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
SOURCE = """using System; using System.Diagnostics; using System.IO; using System.Windows.Forms;
class Tenjin {
  static void Dire(string t) { MessageBox.Show(t, "Tenjin", MessageBoxButtons.OK, MessageBoxIcon.Warning); }
  [STAThread] static void Main() {
    string d = @"DOSSIER", py = Path.Combine(d, @".venv\\Scripts\\pythonw.exe");
    if (!File.Exists(py)) { Dire("Tenjin n'est pas installé dans :\\n" + d + "\\n\\nLance d'abord Tenjin.cmd dans ce dossier."); return; }
    var p = Process.Start(new ProcessStartInfo(py, "-m tenjin") { WorkingDirectory = d, UseShellExecute = false });
    if (p.WaitForExit(6000) && p.ExitCode != 0) Dire("Tenjin s'est arrêté au démarrage.\\n\\nPour voir l'erreur, dans " + d + " :\\n.venv\\\\Scripts\\\\python -m tenjin");
  }
}"""
bureau = pathlib.Path(subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8; [Environment]::GetFolderPath('Desktop')"],
                                     capture_output=True, encoding="utf-8", check=True).stdout.strip())
with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    icone = Image.new("RGBA", (256, 256))
    ImageDraw.Draw(icone).rounded_rectangle((0, 0, 255, 255), 56, (236, 231, 246, 255))
    oiseau = Image.open(R / "tenjin/poses/repos.png").convert("RGBA")
    oiseau = oiseau.crop(oiseau.getbbox())
    h = 220 * oiseau.height // oiseau.width
    icone.alpha_composite(oiseau.resize((220, h), Image.LANCZOS), (18, (256 - h) // 2))
    icone.save(t / "tenjin.ico", sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
    (t / "Tenjin.cs").write_text(SOURCE.replace("DOSSIER", str(R)), encoding="utf-8")
    subprocess.run([CSC, "-nologo", "-codepage:65001", "-target:winexe", f"-win32icon:{t / 'tenjin.ico'}", f"-out:{bureau / 'Tenjin.exe'}", "-r:System.Windows.Forms.dll", str(t / "Tenjin.cs")], check=True)
print(bureau / "Tenjin.exe")
