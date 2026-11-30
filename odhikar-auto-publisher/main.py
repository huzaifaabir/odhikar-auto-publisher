"""Entry point. Single-instance: a second launch brings nothing new and exits."""
import socket
import sys
from tkinter import messagebox

import config
from logging_setup import setup_logging
import database


def _acquire_single_instance():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", config.LOCK_PORT))
        sock.listen(1)
        return sock
    except OSError:
        return None


def main() -> int:
    setup_logging()
    if "--install-browser" in sys.argv:
        from modules.browser_setup import install_chromium
        return install_chromium()
    lock = _acquire_single_instance()
    if lock is None:
        try:
            import tkinter
            root = tkinter.Tk(); root.withdraw()
            messagebox.showinfo("Already running",
                                "Odhikar News Auto Publisher is already open. Check your Taskbar.")
            root.destroy()
        except Exception:
            pass
        return 0
    database.init_db(config.DB_PATH)
    from gui.main_window import MainWindow
    app = MainWindow()
    app.mainloop()
    lock.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
