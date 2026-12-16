"""python -m tenjin : le corbeau. python -m tenjin mcp : le corbeau, piloté par Claude Code ou Codex."""
import ctypes
import sys
import tkinter as tk


def main():
    ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # coordonnées réelles sur chaque écran
    from .corbeau import Corbeau

    racine = tk.Tk()
    corbeau = Corbeau(racine)
    if sys.argv[1:] == ["mcp"]:
        from .mcp import brancher

        brancher(corbeau)
    else:
        corbeau.demarrer()
    racine.mainloop()


if __name__ == "__main__":
    main()
