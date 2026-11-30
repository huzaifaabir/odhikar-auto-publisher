"""CustomTkinter main window. Pipeline runs in a background thread; the GUI never blocks."""
import queue
import threading
from datetime import datetime
from pathlib import Path

import customtkinter as ctk
from tkinter import messagebox

import config
import database
from modules.news_fetcher import fetch_latest_article
from modules.photocard_downloader import download_photocard
from modules.facebook_publisher import FacebookPublisher, load_selectors
from modules.pipeline import run_pipeline
from modules.settings import load_settings, save_settings

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("green")
TEAL = "#0C373D"


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Odhikar News Auto Publisher")
        self.geometry("720x640")
        self.minsize(640, 560)
        self._set_icon()

        self.settings = load_settings()
        self.events = queue.Queue()
        self.busy = False

        self._build()
        self._refresh_last_publication()
        self.after(100, self._poll_events)

    def _set_icon(self):
        try:
            if config.APP_ICON_PATH.exists():
                self.iconbitmap(str(config.APP_ICON_PATH))
        except Exception:
            pass  # icon is cosmetic; the app still runs

    def _load_logo(self):
        try:
            from PIL import Image
            path = config.ASSETS_DIR / "app_logo_transparent.png"
            img = Image.open(path).convert("RGBA")
            return ctk.CTkImage(light_image=img, dark_image=img, size=(44, 44))
        except Exception:
            return None  # logo is cosmetic; never block startup

    def _build(self):
        header = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=0)
        header.pack(fill="x")
        self._logo = self._load_logo()
        if self._logo:
            ctk.CTkLabel(header, text="", image=self._logo).pack(side="left", padx=(16, 4), pady=8)
        ctk.CTkLabel(header, text="Odhikar News Auto Publisher", text_color=TEAL,
                     font=ctk.CTkFont(size=20, weight="bold")).pack(side="left", padx=20, pady=14)
        self.status_dot = ctk.CTkLabel(header, text="● Ready", text_color="#1B7F4B")
        self.status_dot.pack(side="right", padx=20)

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=16)

        self.publish_btn = ctk.CTkButton(body, text="Publish Latest News", height=56,
                                         font=ctk.CTkFont(size=18, weight="bold"),
                                         command=self.on_publish)
        self.publish_btn.pack(fill="x", pady=(0, 10))

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", pady=(0, 10))
        self.test_switch = ctk.CTkSwitch(row, text="Test Mode (never posts)",
                                         command=self._on_test_toggle)
        if self.settings.get("test_mode", True):
            self.test_switch.select()
        self.test_switch.pack(side="left")
        ctk.CTkButton(row, text="Connect Facebook", width=140,
                      command=self.on_connect_facebook).pack(side="right", padx=(8, 0))
        ctk.CTkButton(row, text="Open Log", width=100, command=self.open_logs).pack(side="right")

        self.progress = ctk.CTkProgressBar(body, mode="determinate")
        self.progress.pack(fill="x", pady=(0, 6))
        self.progress.set(0)
        self.step_label = ctk.CTkLabel(body, text="Waiting to start.", anchor="w")
        self.step_label.pack(fill="x", pady=(0, 10))

        self.last_label = ctk.CTkLabel(body, text="", anchor="w", justify="left", wraplength=660)
        self.last_label.pack(fill="x", pady=(0, 10))

        self.log_box = ctk.CTkTextbox(body, height=240)
        self.log_box.pack(fill="both", expand=True)
        self.log_box.configure(state="disabled")

    # ---- actions -------------------------------------------------------
    def _on_test_toggle(self):
        self.settings["test_mode"] = bool(self.test_switch.get())
        save_settings(self.settings)

    def open_logs(self):
        config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        import os
        if hasattr(os, "startfile"):
            os.startfile(str(config.LOGS_DIR))

    def on_connect_facebook(self):
        """Open the app's own saved browser profile for a one-time manual login."""
        if self.busy:
            return
        try:
            self._log("Opening the app's Facebook browser profile...")
            with FacebookPublisher(load_selectors(), self.settings.get(
                    "facebook_page_name", config.FACEBOOK_PAGE_NAME)) as fb:
                fb.page.goto(config.FACEBOOK_PAGE_URL, wait_until="domcontentloaded", timeout=60000)
                messagebox.showinfo(
                    "Connect Facebook",
                    "Facebook browser window has opened.\n\n"
                    "If needed, log in there and make sure the Odhikar News Page is selected.\n"
                    "Then click OK here to verify the Page.\n\n"
                    "This app saves its own browser session; it cannot directly read the separate Facebook Windows app login.",
                    parent=self,
                )
                fb.ensure_logged_in()
                fb.verify_page()
            self._log("Facebook session and Odhikar News Page verified.")
            messagebox.showinfo("Connected", "Odhikar News Facebook Page verified successfully.", parent=self)
        except Exception as exc:
            self._log(f"Facebook connection failed: {exc}")
            messagebox.showerror("Facebook connection failed", str(exc), parent=self)

    def on_publish(self):
        if self.busy:
            return
        test_mode = bool(self.test_switch.get())
        self._set_busy(True)
        self._log(f"Starting {'Test Mode' if test_mode else 'publish run'}...")
        threading.Thread(target=self._worker, args=(test_mode,), daemon=True).start()

    def _worker(self, test_mode: bool):
        def report(msg):
            self.events.put(("step", msg))

        def confirm(summary):
            """Runs in the worker thread: asks the GUI thread and waits for the answer."""
            answer = {"ok": False}
            done = threading.Event()
            self.events.put(("confirm", (summary, answer, done)))
            done.wait()
            return answer["ok"]

        try:
            result = run_pipeline(
                test_mode=test_mode, confirm_publish=confirm, report=report,
                fetch_latest=fetch_latest_article, download_photocard=download_photocard,
                publisher_factory=self._make_publisher,
            )
            self.events.put(("done", result))
        except Exception as exc:  # defensive: never leave the GUI stuck
            self.events.put(("error", str(exc)))

    def _make_publisher(self):
        return FacebookPublisher(load_selectors(), self.settings.get("facebook_page_name", config.FACEBOOK_PAGE_NAME))

    # ---- event loop ----------------------------------------------------
    def _poll_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "step":
                    self.step_label.configure(text=payload)
                    self._log(payload)
                elif kind == "confirm":
                    self._ask_confirm(*payload)
                elif kind == "done":
                    self._on_done(payload)
                elif kind == "error":
                    self._log(f"Unexpected error: {payload}")
                    self._set_busy(False)
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _ask_confirm(self, summary, answer, done):
        text = (f"Headline:\n{summary['headline']}\n\n"
                f"Hashtags: {summary['hashtags']}\n"
                f"Photocard: {summary['photocard']}\n"
                f"Page: {summary['page']}\n\n"
                "Publish this post to the Odhikar News Facebook Page now?")
        answer["ok"] = messagebox.askyesno("Confirm publishing", text, parent=self)
        if not answer["ok"]:
            self._log("Publishing cancelled by you. Nothing was posted.")
        done.set()

    def _on_done(self, result):
        self._set_busy(False)
        self._log(f"Result: {result.status} - {result.message}")
        self.step_label.configure(text=result.message)
        if result.status in ("published", "comment_failed"):
            self._refresh_last_publication()
        if result.status == "duplicate":
            messagebox.showwarning("Already published", result.message, parent=self)
        elif result.status == "failed":
            messagebox.showerror("Could not complete", result.message, parent=self)

    def _set_busy(self, busy: bool):
        self.busy = busy
        self.publish_btn.configure(state="disabled" if busy else "normal",
                                   text="Working..." if busy else "Publish Latest News")
        self.status_dot.configure(text="● Working" if busy else "● Ready",
                                  text_color="#B7791F" if busy else "#1B7F4B")
        if busy:
            self.progress.configure(mode="indeterminate")
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.configure(mode="determinate")
            self.progress.set(0)

    def _log(self, text: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{datetime.now():%H:%M:%S}] {text}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _refresh_last_publication(self):
        rec = database.get_last_publication(config.DB_PATH)
        if not rec:
            self.last_label.configure(text="Last published: none yet.")
            return
        self.last_label.configure(
            text=f"Last: {rec['headline']}\n{rec['published_at']}  |  status: {rec['publish_status']}  "
                 f"|  comment: {rec['comment_status']}")
