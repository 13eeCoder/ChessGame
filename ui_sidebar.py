import tkinter as tk
from tkinter import ttk


class UISidebar(ttk.Frame):
    def __init__(self, master, callbacks: dict):
        super().__init__(master, style="Card.TFrame", padding=14)

        self.callbacks = callbacks
        self.COL_CARD = callbacks["COL_CARD"]
        self.COL_TEXT = callbacks["COL_TEXT"]
        self.COL_MUTED = callbacks["COL_MUTED"]

        self.columnconfigure(0, weight=1)
        self.rowconfigure(7, weight=1)

        ttk.Label(self, text="Live Info", font=("Segoe UI", 14, "bold"),
                  background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=0, column=0, sticky="w")

        self.status_label = ttk.Label(self, text="Ready", background=self.COL_CARD,
                                      foreground=self.COL_MUTED, wraplength=460)
        self.status_label.grid(row=1, column=0, sticky="ew", pady=(6, 12))

        lan = ttk.LabelFrame(self, text="LAN Status", style="Card.TLabelframe", padding=12)
        lan.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        lan.columnconfigure(1, weight=1)

        ttk.Label(lan, text="Host IP", background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=0, column=0, sticky="w")
        self.host_ip_label = ttk.Label(lan, text="-", background=self.COL_CARD, foreground=self.COL_MUTED)
        self.host_ip_label.grid(row=0, column=1, sticky="e")

        ttk.Label(lan, text="Connected", background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.connected_label = ttk.Label(lan, text="0/2", background=self.COL_CARD, foreground=self.COL_MUTED)
        self.connected_label.grid(row=1, column=1, sticky="e", pady=(8, 0))

        ttk.Label(lan, text="Role", background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.role_label = ttk.Label(lan, text="-", background=self.COL_CARD, foreground=self.COL_MUTED)
        self.role_label.grid(row=2, column=1, sticky="e", pady=(8, 0))

        info = ttk.Frame(self, style="Card.TFrame")
        info.grid(row=3, column=0, sticky="ew")
        info.columnconfigure(1, weight=1)

        ttk.Label(info, text="Material", background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=0, column=0, sticky="w")
        self.material_label = ttk.Label(info, text="Even", background=self.COL_CARD, foreground=self.COL_TEXT)
        self.material_label.grid(row=0, column=1, sticky="e")

        ttk.Label(info, text="White Time", background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.white_timer_label = ttk.Label(info, text="05:00", background=self.COL_CARD, foreground=self.COL_TEXT)
        self.white_timer_label.grid(row=1, column=1, sticky="e", pady=(8, 0))

        ttk.Label(info, text="Black Time", background=self.COL_CARD, foreground=self.COL_TEXT).grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.black_timer_label = ttk.Label(info, text="05:00", background=self.COL_CARD, foreground=self.COL_TEXT)
        self.black_timer_label.grid(row=2, column=1, sticky="e", pady=(8, 0))

        cap = ttk.LabelFrame(self, text="Captured Pieces", style="Card.TLabelframe", padding=12)
        cap.grid(row=4, column=0, sticky="ew", pady=(12, 12))

        ttk.Label(cap, text="Captured by White", background=self.COL_CARD, foreground=self.COL_MUTED).grid(row=0, column=0, sticky="w")
        self.cap_white_lbl = ttk.Label(cap, text="None", background=self.COL_CARD, foreground=self.COL_TEXT, font=("Segoe UI Symbol", 12))
        self.cap_white_lbl.grid(row=1, column=0, sticky="w", pady=(4, 10))

        ttk.Label(cap, text="Captured by Black", background=self.COL_CARD, foreground=self.COL_MUTED).grid(row=2, column=0, sticky="w")
        self.cap_black_lbl = ttk.Label(cap, text="None", background=self.COL_CARD, foreground=self.COL_TEXT, font=("Segoe UI Symbol", 12))
        self.cap_black_lbl.grid(row=3, column=0, sticky="w", pady=(4, 0))

        mode_box = ttk.LabelFrame(self, text="Mode Note", style="Card.TLabelframe", padding=12)
        mode_box.grid(row=5, column=0, sticky="ew", pady=(0, 12))
        self.mode_note_lbl = ttk.Label(mode_box, text="", background=self.COL_CARD, foreground=self.COL_MUTED, wraplength=460)
        self.mode_note_lbl.grid(row=0, column=0, sticky="w")

        btns = ttk.Frame(self, style="Card.TFrame")
        btns.grid(row=6, column=0, sticky="ew", pady=(0, 12))
        btns.columnconfigure((0, 1, 2, 3), weight=1)

        self.btn_start = ttk.Button(btns, text="Start", style="Accent.TButton", command=callbacks["on_start"])
        self.btn_start.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.btn_reset = ttk.Button(btns, text="Reset", style="Ghost.TButton", command=callbacks["on_reset"])
        self.btn_reset.grid(row=0, column=1, sticky="ew", padx=(0, 8))

        self.btn_draw = ttk.Button(btns, text="Draw", style="Ghost.TButton", command=callbacks["on_draw"])
        self.btn_draw.grid(row=0, column=2, sticky="ew", padx=(0, 8))

        self.btn_resign = ttk.Button(btns, text="Resign", style="Danger.TButton", command=callbacks["on_resign"])
        self.btn_resign.grid(row=0, column=3, sticky="ew")

        hist = ttk.LabelFrame(self, text="Move History (SAN)", style="Card.TLabelframe", padding=12)
        hist.grid(row=7, column=0, sticky="nsew")
        hist.columnconfigure(0, weight=1)
        hist.rowconfigure(0, weight=1)

        self.history_list = tk.Listbox(
            hist, bg="#11141A", fg=self.COL_TEXT, bd=0, highlightthickness=0,
            font=("Consolas", 11), activestyle="none"
        )
        self.history_list.grid(row=0, column=0, sticky="nsew")

        sb = ttk.Scrollbar(hist, orient="vertical", command=self.history_list.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.history_list.configure(yscrollcommand=sb.set)

        footer = ttk.Frame(self, style="Card.TFrame")
        footer.grid(row=8, column=0, sticky="ew", pady=(12, 0))
        footer.columnconfigure((0, 1), weight=1)

        ttk.Button(footer, text="Leaderboard", style="Ghost.TButton", command=callbacks["on_leaderboard"]).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(footer, text="Back to Login", style="Ghost.TButton", command=callbacks["on_back"]).grid(row=0, column=1, sticky="ew")

    def set_status(self, text: str):
        self.status_label.config(text=text)

    def set_material(self, text: str):
        self.material_label.config(text=text)

    def set_timers(self, white_txt: str, black_txt: str):
        self.white_timer_label.config(text=white_txt)
        self.black_timer_label.config(text=black_txt)

    def set_captured(self, by_white: str, by_black: str):
        self.cap_white_lbl.config(text=by_white)
        self.cap_black_lbl.config(text=by_black)

    def set_mode_note(self, text: str):
        self.mode_note_lbl.config(text=text)

    def set_lan_info(self, host_ip: str, connected: str, role: str):
        self.host_ip_label.config(text=host_ip)
        self.connected_label.config(text=connected)
        self.role_label.config(text=role)

    def set_buttons_enabled(self, start: bool, reset: bool, draw: bool, resign: bool):
        self.btn_start.config(state=("normal" if start else "disabled"))
        self.btn_reset.config(state=("normal" if reset else "disabled"))
        self.btn_draw.config(state=("normal" if draw else "disabled"))
        self.btn_resign.config(state=("normal" if resign else "disabled"))
