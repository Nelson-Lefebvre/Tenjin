"""Start the fake mail app behind other windows, without taking focus."""
import subprocess, pathlib
PS = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"

def start(state, *extra):
    si = subprocess.STARTUPINFO(); si.dwFlags = subprocess.STARTF_USESHOWWINDOW; si.wShowWindow = 4  # SW_SHOWNOACTIVATE
    script = pathlib.Path(__file__).resolve().parent / "fakemail.ps1"
    return subprocess.Popen([PS, "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass", "-File", str(script), "-State", str(state), *extra],
                            startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)
