"""
Settings GUI for Chiming Clock.
Built with customtkinter for a modern, dark-themed look.
"""

import customtkinter as ctk
import config
import chime


class SettingsWindow(ctk.CTkToplevel):
    """Modal-style settings window."""

    def __init__(self, parent=None, on_save_callback=None):
        super().__init__(parent)
        self.on_save_callback = on_save_callback
        self._settings = config.load()

        # ── Window setup ──────────────────────────────────────────────
        self.title("Chiming Clock – Settings")
        self.geometry("420x620")
        self.resizable(False, False)
        self.attributes("-topmost", True)

        # Try to set icon
        import os
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icon.ico")
        if os.path.isfile(icon_path):
            self.after(200, lambda: self.iconbitmap(icon_path))

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # ── Appearance ────────────────────────────────────────────────
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self._build_ui()
        self._center_window()

    # ──────────────────────────────────────────────────────────────────
    #  UI Construction
    # ──────────────────────────────────────────────────────────────────
    def _build_ui(self):
        # Title
        title = ctk.CTkLabel(
            self, text="⏰  Chiming Clock", font=ctk.CTkFont(size=22, weight="bold")
        )
        title.pack(pady=(24, 4))

        subtitle = ctk.CTkLabel(
            self,
            text="Westminster Quarter chimes configuration",
            font=ctk.CTkFont(size=13),
            text_color="gray",
        )
        subtitle.pack(pady=(0, 20))

        # ── Card frame ───────────────────────────────────────────────
        card = ctk.CTkFrame(self, corner_radius=16, fg_color=("gray92", "gray17"))
        card.pack(padx=28, pady=(0, 16), fill="x")

        # Start hour
        row1 = ctk.CTkFrame(card, fg_color="transparent")
        row1.pack(fill="x", padx=20, pady=(20, 8))

        ctk.CTkLabel(row1, text="Start Hour", font=ctk.CTkFont(size=14)).pack(
            side="left"
        )

        self.start_var = ctk.StringVar(value=str(self._settings["start_hour"]))
        self.start_menu = ctk.CTkOptionMenu(
            row1,
            values=[f"{h:02d}:00" for h in range(24)],
            variable=self.start_var,
            width=100,
            command=self._on_start_changed,
        )
        self.start_menu.set(f"{self._settings['start_hour']:02d}:00")
        self.start_menu.pack(side="right")

        # End hour
        row2 = ctk.CTkFrame(card, fg_color="transparent")
        row2.pack(fill="x", padx=20, pady=(8, 8))

        ctk.CTkLabel(row2, text="End Hour", font=ctk.CTkFont(size=14)).pack(
            side="left"
        )

        self.end_var = ctk.StringVar(value=str(self._settings["end_hour"]))
        self.end_menu = ctk.CTkOptionMenu(
            row2,
            values=[f"{h:02d}:00" for h in range(24)],
            variable=self.end_var,
            width=100,
            command=self._on_end_changed,
        )
        self.end_menu.set(f"{self._settings['end_hour']:02d}:00")
        self.end_menu.pack(side="right")

        # Muted toggle
        row3 = ctk.CTkFrame(card, fg_color="transparent")
        row3.pack(fill="x", padx=20, pady=(8, 20))

        ctk.CTkLabel(row3, text="Muted", font=ctk.CTkFont(size=14)).pack(side="left")

        self.muted_var = ctk.BooleanVar(value=self._settings.get("muted", False))
        self.mute_switch = ctk.CTkSwitch(
            row3, text="", variable=self.muted_var, onvalue=True, offvalue=False
        )
        self.mute_switch.pack(side="right")

        # ── Quarter-timing checkboxes ─────────────────────────────────
        quarter_card = ctk.CTkFrame(self, corner_radius=16, fg_color=("gray92", "gray17"))
        quarter_card.pack(padx=28, pady=(0, 16), fill="x")

        ctk.CTkLabel(
            quarter_card, text="Quarter-Hour Chimes",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(padx=20, pady=(14, 8), anchor="w")

        cb_frame = ctk.CTkFrame(quarter_card, fg_color="transparent")
        cb_frame.pack(fill="x", padx=20, pady=(0, 14))

        self.q00_var = ctk.BooleanVar(value=self._settings.get("chime_at_00", True))
        self.q15_var = ctk.BooleanVar(value=self._settings.get("chime_at_15", True))
        self.q30_var = ctk.BooleanVar(value=self._settings.get("chime_at_30", True))
        self.q45_var = ctk.BooleanVar(value=self._settings.get("chime_at_45", True))

        for label, var in [
            (":00  Full hour + strikes", self.q00_var),
            (":15  1st quarter", self.q15_var),
            (":30  2nd quarter", self.q30_var),
            (":45  3rd quarter", self.q45_var),
        ]:
            ctk.CTkCheckBox(
                cb_frame, text=label, variable=var,
                onvalue=True, offvalue=False,
                font=ctk.CTkFont(size=13),
            ).pack(anchor="w", pady=2)

        # ── Info label ───────────────────────────────────────────────
        self.info_label = ctk.CTkLabel(
            self,
            text=self._range_text(),
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray60"),
        )
        self.info_label.pack(pady=(0, 12))

        # ── Buttons ──────────────────────────────────────────────────
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=28, pady=(0, 8))

        test_btn = ctk.CTkButton(
            btn_frame,
            text="🔔  Test Chime",
            command=self._test_chime,
            fg_color=("gray75", "gray30"),
            hover_color=("gray65", "gray40"),
            width=160,
            height=40,
        )
        test_btn.pack(side="left", expand=True, padx=(0, 6))

        save_btn = ctk.CTkButton(
            btn_frame,
            text="💾  Save",
            command=self._save,
            width=160,
            height=40,
        )
        save_btn.pack(side="right", expand=True, padx=(6, 0))

        # ── Status bar ───────────────────────────────────────────────
        self.status = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=11), text_color="green"
        )
        self.status.pack(pady=(0, 16))

    # ──────────────────────────────────────────────────────────────────
    #  Helpers
    # ──────────────────────────────────────────────────────────────────
    def _parse_hour(self, value: str) -> int:
        """Parse '07:00' → 7."""
        try:
            return int(value.split(":")[0])
        except (ValueError, IndexError):
            return 0

    def _on_start_changed(self, value):
        self._settings["start_hour"] = self._parse_hour(value)
        self.info_label.configure(text=self._range_text())

    def _on_end_changed(self, value):
        self._settings["end_hour"] = self._parse_hour(value)
        self.info_label.configure(text=self._range_text())

    def _range_text(self) -> str:
        s = self._settings["start_hour"]
        e = self._settings["end_hour"]
        if s <= e:
            return f"Chimes will ring from {s:02d}:00 to {e:02d}:00"
        else:
            return f"Chimes will ring from {s:02d}:00 to {e:02d}:00 (overnight)"

    def _test_chime(self):
        chime.play_test()
        self.status.configure(text="🔔 Chime played!", text_color="cyan")
        self.after(2500, lambda: self.status.configure(text=""))

    def _save(self):
        self._settings["start_hour"] = self._parse_hour(self.start_menu.get())
        self._settings["end_hour"] = self._parse_hour(self.end_menu.get())
        self._settings["muted"] = self.muted_var.get()
        self._settings["chime_at_00"] = self.q00_var.get()
        self._settings["chime_at_15"] = self.q15_var.get()
        self._settings["chime_at_30"] = self.q30_var.get()
        self._settings["chime_at_45"] = self.q45_var.get()
        config.save(self._settings)
        self.status.configure(text="✅ Settings saved!", text_color="lime")
        self.after(2000, lambda: self.status.configure(text=""))
        if self.on_save_callback:
            self.on_save_callback(self._settings)

    def _on_close(self):
        self.destroy()

    def _center_window(self):
        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"+{x}+{y}")
