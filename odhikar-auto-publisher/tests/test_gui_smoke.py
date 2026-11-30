"""GUI smoke test under a display (run with xvfb on Linux, or normally on Windows)."""
import os
import unittest

try:
    import tkinter
    tkinter.Tk().destroy()
    HAS_DISPLAY = True
except Exception:
    HAS_DISPLAY = False


@unittest.skipUnless(HAS_DISPLAY, "no display available")
class GuiSmokeTests(unittest.TestCase):
    def test_window_builds_and_has_publish_button(self):
        from gui.main_window import MainWindow
        app = MainWindow()
        app.update()
        self.assertEqual(app.publish_btn.cget("text"), "Publish Latest News")
        self.assertFalse(app.busy)
        app.destroy()


if __name__ == "__main__":
    unittest.main()
