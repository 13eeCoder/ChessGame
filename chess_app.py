import os
import queue
import tkinter as tk
from tkinter import ttk, messagebox

import chess

from utils_paths import resource_path
from database_manager import DatabaseManager
from chess_engine import ChessEngine, PIECE_VALUES
from sound_manager import SoundManager
from ui_board import ChessBoardUI
from game_state import GameState
from lan_controller import LANController
from ui_sidebar import UISidebar
from ai_controller import AIController

# Optional background image support
try:
    from PIL import Image, ImageTk  # pip install pillow
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False


def piece_asset_key(piece: chess.Piece) -> str:
    color = "w" if piece.color == chess.WHITE else "b"
    pt = {
        chess.PAWN: "P",
        chess.KNIGHT: "N",
        chess.BISHOP: "B",
        chess.ROOK: "R",
        chess.QUEEN: "Q",
        chess.KING: "K",
    }[piece.piece_type]
    return f"{color}{pt}"


class ChessApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("Chess Game Full-Scale Project in Python")
        self.configure(bg="#0F1115")

        # Exact structure you specified
        self.sounds_dir = resource_path("src", "resources", "sounds")
        self.sprite_dir = resource_path("src", "resources", "assets", "pieces in png")
        self.start_bg_path = resource_path("src", "resources", "assets", "start_bg.png")
        self.db_path = resource_path("src", "database", "chess_games.db")

        self.db = DatabaseManager(db_path=self.db_path)
        self.engine = ChessEngine()
        self.ai = AIController(self.engine)
        self.lan = LANController()
        self.sounds = SoundManager(self, sounds_dir=self.sounds_dir, enabled=True)

        self.state_obj = GameState()

        self.minimax_depth = tk.IntVar(value=2)
        self.stockfish_time = tk.DoubleVar(value=0.25)

        # Fullscreen keys MUST work even when focus is inside Entry/Listbox:
        self._is_fullscreen = False
        self.bind_all("<F11>", self._toggle_fullscreen, add="+")
        self.bind_all("<Escape>", self._exit_fullscreen, add="+")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        try:
            self.state("zoomed")
        except Exception:
            pass
        self.minsize(1120, 700)

        self.sprite_cache = {}
        self._timer_job = None

        # Login background caches
        self._login_bg_src = None
        self._login_bg_imgtk = None

        self._init_styles()

        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True)

        self._build_login_screen()
        self._build_game_screen()
        self._show_login()

        self.after(60, self._poll_lan_events)
        self.after(60, self._poll_ai_events)

    def _init_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        self.COL_BG = "#0F1115"
        self.COL_CARD = "#171A21"
        self.COL_TEXT = "#E7EAF0"
        self.COL_MUTED = "#A9B0BC"
        self.COL_ACCENT = "#4C8DFF"
        self.COL_DANGER = "#D95C5C"

        style.configure("TFrame", background=self.COL_BG)
        style.configure("Card.TFrame", background=self.COL_CARD)
        style.configure("TLabel", background=self.COL_BG, foreground=self.COL_TEXT, font=("Segoe UI", 11))
        style.configure("Muted.TLabel", background=self.COL_BG, foreground=self.COL_MUTED, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=self.COL_BG, foreground=self.COL_TEXT, font=("Segoe UI", 18, "bold"))

        style.configure("TEntry", fieldbackground="#11141A", foreground=self.COL_TEXT, insertcolor=self.COL_TEXT)
        style.configure("TCombobox", fieldbackground="#11141A", foreground=self.COL_TEXT)

        style.configure("Accent.TButton", background=self.COL_ACCENT, foreground="#FFFFFF",
                        font=("Segoe UI", 11, "bold"), padding=10)
        style.map("Accent.TButton", background=[("active", "#3B7DFF")])

        style.configure("Danger.TButton", background=self.COL_DANGER, foreground="#FFFFFF",
                        font=("Segoe UI", 11, "bold"), padding=10)
        style.map("Danger.TButton", background=[("active", "#C84C4C")])

        style.configure("Ghost.TButton", background="#222631", foreground=self.COL_TEXT,
                        font=("Segoe UI", 11), padding=10)
        style.map("Ghost.TButton", background=[("active", "#2A3040")])

        style.configure("Card.TLabelframe", background=self.COL_CARD, foreground=self.COL_TEXT)
        style.configure("Card.TLabelframe.Label", background=self.COL_CARD, foreground=self.COL_TEXT,
                        font=("Segoe UI", 11, "bold"))

        # IMPORTANT: Use the default TScale style to avoid layout errors on some Tk builds
        style.configure("TScale", background=self.COL_CARD)

    def get_sprite_image(self, piece: chess.Piece, square_px: int):
        key = piece_asset_key(piece)
        cache_key = (key, square_px)
        if cache_key in self.sprite_cache:
            return self.sprite_cache[cache_key]

        path = os.path.join(self.sprite_dir, f"{key}.png")
        if not os.path.exists(path):
            self.sprite_cache[cache_key] = None
            return None

        try:
            img = tk.PhotoImage(file=path)
            w0 = img.width()
            target = int(square_px * 0.82)
            if w0 > 0 and w0 > target:
                factor = max(1, w0 // target)
                img = img.subsample(factor, factor)
            self.sprite_cache[cache_key] = img
            return img
        except Exception:
            self.sprite_cache[cache_key] = None
            return None

    # -------------------- Login BG --------------------
    def _load_login_bg(self):
        if not PIL_AVAILABLE:
            return
        if not os.path.exists(self.start_bg_path):
            return
        try:
            self._login_bg_src = Image.open(self.start_bg_path).convert("RGB")
        except Exception:
            self._login_bg_src = None

    def _draw_login_bg(self):
        """
        Fixes your crash:
        ValueError: height and width must be > 0

        Root cause:
        - During initial layout, canvas width/height can be 1 (or 0 in some cases),
          leading to computed resize sizes <= 0.
        """
        if not PIL_AVAILABLE or self._login_bg_src is None:
            return
        if not hasattr(self, "login_bg_canvas"):
            return

        cw = max(1, int(self.login_bg_canvas.winfo_width()))
        ch = max(1, int(self.login_bg_canvas.winfo_height()))
        if cw <= 1 or ch <= 1:
            return  # wait for a real size

        src = self._login_bg_src
        sw, sh = src.size

        # Cover fill (like CSS background-size: cover)
        scale = max(cw / sw, ch / sh)
        nw = max(1, int(sw * scale))
        nh = max(1, int(sh * scale))

        resized = src.resize((nw, nh), Image.LANCZOS)
        x0 = (nw - cw) // 2
        y0 = (nh - ch) // 2
        cropped = resized.crop((x0, y0, x0 + cw, y0 + ch))

        self._login_bg_imgtk = ImageTk.PhotoImage(cropped)
        self.login_bg_canvas.delete("all")
        self.login_bg_canvas.create_image(0, 0, anchor="nw", image=self._login_bg_imgtk)

    # -------------------- Login Screen --------------------
    def _build_login_screen(self):
        self.login_screen = ttk.Frame(self.container)
        self.login_screen.pack(fill="both", expand=True)

        # Background layer: a Canvas behind everything
        self.login_bg_canvas = tk.Canvas(self.login_screen, highlightthickness=0, bd=0)
        self.login_bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._load_login_bg()
        self.login_bg_canvas.bind("<Configure>", lambda _e: self._draw_login_bg())

        # Foreground layer
        wrap = ttk.Frame(self.login_screen)
        wrap.place(relx=0.5, rely=0.5, anchor="center")

        ttk.Label(wrap, text="Chess Login", style="Title.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 15))

        card = ttk.Frame(wrap, style="Card.TFrame", padding=18)
        card.grid(row=1, column=0, sticky="nsew")
        card.columnconfigure(0, weight=1)

        self.mode_var = tk.StringVar(value="Local 1v1")
        self.white_name_var = tk.StringVar(value="White")
        self.black_name_var = tk.StringVar(value="Black")
        self.lan_ip_var = tk.StringVar(value="")

        ttk.Label(card, text="Game Mode").grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.mode_combo = ttk.Combobox(
            card,
            textvariable=self.mode_var,
            values=[
                "Local 1v1",
                "Player vs Computer (You=White)",
                "Player vs Computer (You=Black)",
                "LAN Host (Server Only - 2 Remote PCs)",
                "LAN Host (Host Plays White - 1 Remote PC)",
                "LAN Join",
            ],
            state="readonly",
            width=52,
        )
        self.mode_combo.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        self.mode_combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_login_fields())

        ttk.Label(card, text="White Player").grid(row=2, column=0, sticky="w")
        self.white_entry = ttk.Entry(card, textvariable=self.white_name_var)
        self.white_entry.grid(row=3, column=0, sticky="ew", pady=(6, 10))

        ttk.Label(card, text="Black Player").grid(row=4, column=0, sticky="w")
        self.black_entry = ttk.Entry(card, textvariable=self.black_name_var)
        self.black_entry.grid(row=5, column=0, sticky="ew", pady=(6, 16))

        ttk.Label(card, text="LAN Host IP (Join only)").grid(row=6, column=0, sticky="w")
        self.lan_ip_entry = ttk.Entry(card, textvariable=self.lan_ip_var)
        self.lan_ip_entry.grid(row=7, column=0, sticky="ew", pady=(6, 16))

        ai_box = ttk.LabelFrame(card, text="AI Settings (Offline)", style="Card.TLabelframe", padding=12)
        ai_box.grid(row=8, column=0, sticky="ew", pady=(0, 16))
        ai_box.columnconfigure(1, weight=1)

        ttk.Label(ai_box, text="Minimax Depth").grid(row=0, column=0, sticky="w")
        ttk.Scale(ai_box, from_=1, to=4, variable=self.minimax_depth).grid(row=0, column=1, sticky="ew", padx=(10, 0))

        ttk.Label(ai_box, text="Stockfish Time (sec)").grid(row=1, column=0, sticky="w", pady=(10, 0))
        ttk.Scale(ai_box, from_=0.1, to=1.0, variable=self.stockfish_time).grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=(10, 0))

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.grid(row=9, column=0, sticky="ew")
        btn_row.columnconfigure((0, 1), weight=1)

        ttk.Button(btn_row, text="Enter Game", style="Accent.TButton", command=self._login_submit).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(btn_row, text="Exit", style="Ghost.TButton", command=self.destroy).grid(row=0, column=1, sticky="ew")

        ttk.Label(wrap, text="F11 toggles fullscreen. Escape exits fullscreen.", style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(12, 0))

        self._sync_login_fields()
        self.after(50, self._draw_login_bg)

    def _sync_login_fields(self):
        m = self.mode_var.get()
        self.white_entry.configure(state="normal")
        self.black_entry.configure(state="normal")
        self.lan_ip_entry.configure(state="disabled")

        if m == "Local 1v1":
            return
        if "You=White" in m:
            self.black_name_var.set("Computer")
            self.black_entry.configure(state="disabled")
            return
        if "You=Black" in m:
            self.white_name_var.set("Computer")
            self.white_entry.configure(state="disabled")
            return
        if m == "LAN Host (Server Only - 2 Remote PCs)":
            self.white_name_var.set("Remote-White")
            self.black_name_var.set("Remote-Black")
            self.white_entry.configure(state="disabled")
            self.black_entry.configure(state="disabled")
            return
        if m == "LAN Host (Host Plays White - 1 Remote PC)":
            self.black_name_var.set("Remote")
            self.black_entry.configure(state="disabled")
            return
        if m == "LAN Join":
            self.lan_ip_entry.configure(state="normal")

    def _login_submit(self):
        self.lan.stop()
        self.state_obj.lan_enabled = False
        self.state_obj.lan_role = None
        self.state_obj.lan_started = False
        self.state_obj.ai_side = None
        self.state_obj.premove = None

        self.board_ui.clear_premove_visual()

        m = self.mode_var.get().strip()
        self.state_obj.mode = m
        self.state_obj.white_name = (self.white_name_var.get().strip() or "White")
        self.state_obj.black_name = (self.black_name_var.get().strip() or "Black")

        if m == "Player vs Computer (You=White)":
            self.state_obj.black_name = "Computer"
            self.state_obj.ai_side = chess.BLACK

        if m == "Player vs Computer (You=Black)":
            self.state_obj.white_name = "Computer"
            self.state_obj.ai_side = chess.WHITE

        if m == "LAN Host (Server Only - 2 Remote PCs)":
            self.state_obj.lan_enabled = True
            self.state_obj.lan_role = None
            board = self.lan.start_host_server_only()
            self.state_obj.reset_board(board)
            ip = self.lan.get_host_ip()
            messagebox.showinfo("LAN Host", f"Server-only host.\nHost IP: {ip}\nPort: 5000\nTwo players join using Host IP.")
            self.sounds.play("notify")

        if m == "LAN Host (Host Plays White - 1 Remote PC)":
            self.state_obj.lan_enabled = True
            self.state_obj.lan_role = chess.WHITE
            board = self.lan.start_host_plays_white()
            self.state_obj.reset_board(board)
            ip = self.lan.get_host_ip()
            messagebox.showinfo("LAN Host", f"Host plays White.\nHost IP: {ip}\nPort: 5000\nOne player joins using Host IP.")
            self.sounds.play("notify")

        if m == "LAN Join":
            ip = self.lan_ip_var.get().strip()
            if not ip:
                self.sounds.play("illegal")
                messagebox.showerror("LAN Join", "Please enter Host IP.")
                return
            self.state_obj.lan_enabled = True
            self.lan.start_join(ip)
            self.state_obj.reset_board(self.state_obj.board)
            self.sounds.play("notify")

        if not self.state_obj.lan_enabled:
            self.state_obj.reset_board()

        self._show_game()

    # -------------------- Game Screen --------------------
    def _build_game_screen(self):
        self.game_screen = ttk.Frame(self.container)
        self.game_screen.columnconfigure(0, weight=3)
        self.game_screen.columnconfigure(1, weight=2)
        self.game_screen.rowconfigure(0, weight=1)

        left_card = ttk.Frame(self.game_screen, style="Card.TFrame", padding=14)
        left_card.grid(row=0, column=0, sticky="nsew", padx=(14, 7), pady=14)
        left_card.columnconfigure(0, weight=1)
        left_card.rowconfigure(0, weight=1)

        self.board_ui = ChessBoardUI(
            left_card,
            on_move_attempt=self._on_user_move_attempt,
            get_sprite_image_callback=self.get_sprite_image,
        )
        self.board_ui.grid(row=0, column=0, sticky="nsew")
        self.board_ui.set_board(self.state_obj.board)

        self.sidebar = UISidebar(
            self.game_screen,
            callbacks={
                "COL_CARD": self.COL_CARD,
                "COL_TEXT": self.COL_TEXT,
                "COL_MUTED": self.COL_MUTED,
                "on_start": self.start_game,
                "on_reset": self.reset_game,
                "on_draw": self.offer_draw,
                "on_resign": self.resign,
                "on_leaderboard": self.show_leaderboard,
                "on_back": self._back_to_login,
            },
        )
        self.sidebar.grid(row=0, column=1, sticky="nsew", padx=(7, 14), pady=14)

    def _show_login(self):
        self.game_screen.pack_forget()
        self.login_screen.pack(fill="both", expand=True)
        self.after(50, self._draw_login_bg)

    def _show_game(self):
        self.login_screen.pack_forget()
        self.game_screen.pack(fill="both", expand=True)
        self.board_ui.set_board(self.state_obj.board)
        self._apply_spectator_ui_rules()
        self._refresh_all_ui()

    def _back_to_login(self):
        if self.state_obj.running:
            self.sounds.play("notify")
            if not messagebox.askyesno("Confirm", "A game is running. Return to login anyway?"):
                return
        self.reset_game()
        self._show_login()

    def _apply_spectator_ui_rules(self):
        ip = self.lan.get_host_ip() if self.state_obj.lan_enabled else "-"
        role_text = "-"
        if self.state_obj.lan_role == chess.WHITE:
            role_text = "WHITE"
        elif self.state_obj.lan_role == chess.BLACK:
            role_text = "BLACK"
        elif self.state_obj.lan_enabled:
            role_text = "SPECTATOR"

        connected = f"{self.lan.connected_count}/2" if self.state_obj.lan_enabled else "0/2"
        self.sidebar.set_lan_info(ip, connected, role_text)

        if self.state_obj.lan_enabled and self.state_obj.lan_role is None:
            self.sidebar.set_buttons_enabled(start=False, reset=True, draw=False, resign=False)
            self.sidebar.set_mode_note("Server-only spectator. Two remote players can join and play.")
        else:
            self.sidebar.set_buttons_enabled(start=True, reset=True, draw=True, resign=True)
            if self.state_obj.lan_enabled:
                self.sidebar.set_mode_note("LAN mode. Server validates all moves.")
            elif self.state_obj.ai_side is not None:
                note = "Offline vs AI. "
                note += "Stockfish enabled." if self.engine.has_stockfish() else "Minimax enabled (Stockfish not detected)."
                self.sidebar.set_mode_note(note)
            else:
                self.sidebar.set_mode_note("Offline local play.")

    # -------------------- Game Actions --------------------
    def start_game(self):
        if self.state_obj.running:
            return
        if self.state_obj.lan_enabled and self.state_obj.lan_role is None:
            self.sounds.play("illegal")
            self.sidebar.set_status("Spectator cannot start. Waiting for 2 LAN players.")
            return
        self.state_obj.running = True
        self.state_obj.result_recorded = False
        self.sounds.play("game-start")
        self._start_timer_loop()
        self._refresh_all_ui()
        self._maybe_start_ai_turn()

    def reset_game(self):
        self._stop_timer_loop()
        self.state_obj.premove = None
        self.board_ui.clear_premove_visual()

        if getattr(self.lan, "server", None):
            self.lan.server.board.reset()
            self.state_obj.reset_board(self.lan.server.board)
            self.lan.server.broadcast("LASTMOVE none")
            self.lan.server.broadcast(f"FEN {self.lan.server.board.fen()}")
        else:
            self.state_obj.reset_board()

        self.board_ui.set_board(self.state_obj.board)
        self.board_ui.set_last_move(None)
        self.sidebar.history_list.delete(0, tk.END)

        self._apply_spectator_ui_rules()
        self._refresh_all_ui()

    def offer_draw(self):
        if not self.state_obj.running or (self.state_obj.lan_enabled and self.state_obj.lan_role is None):
            self.sounds.play("illegal")
            return
        self.sounds.play("notify")
        if messagebox.askyesno("Draw", "Accept a draw?"):
            self.state_obj.running = False
            self._stop_timer_loop()
            self._record_result("1/2-1/2")
            self.sounds.play("game-end")
            self._refresh_all_ui()

    def resign(self):
        if not self.state_obj.running or (self.state_obj.lan_enabled and self.state_obj.lan_role is None):
            self.sounds.play("illegal")
            return
        self.sounds.play("notify")
        if not messagebox.askyesno("Resign", "Confirm resignation?"):
            return
        self.state_obj.running = False
        self._stop_timer_loop()
        raw = "0-1" if self.state_obj.board.turn == chess.WHITE else "1-0"
        self._record_result(raw)
        self.sounds.play("game-end")
        self._refresh_all_ui()

    # -------------------- Moves --------------------
    def _on_user_move_attempt(self, from_sq: int, to_sq: int):
        if not self.state_obj.running:
            self.sounds.play("illegal")
            return

        if self.state_obj.lan_enabled and self.state_obj.lan_role is None:
            self.sounds.play("illegal")
            return

        # LAN player role constraint
        if self.state_obj.lan_enabled and self.state_obj.lan_role is not None:
            if self.state_obj.board.turn != self.state_obj.lan_role:
                self.sounds.play("illegal")
                self.sidebar.set_status("Not your turn.")
                return
            move = chess.Move(from_sq, to_sq)
            if self._is_promotion_move(from_sq, to_sq):
                promo = self._promotion_dialog()
                if promo is None:
                    self.sounds.play("illegal")
                    return
                self.sounds.play("promote")
                move = chess.Move(from_sq, to_sq, promotion=promo)
            self.sounds.play("move-self")
            self.lan.send_move(move.uci())
            return

        # Offline AI pre-move support
        if self.state_obj.ai_side is not None:
            user_color = chess.BLACK if self.state_obj.ai_side == chess.WHITE else chess.WHITE

            if self.ai.thinking:
                p = self.state_obj.board.piece_at(from_sq)
                if not p or p.color != user_color:
                    self.sounds.play("illegal")
                    return

                promo_val = None
                if self._is_promotion_move(from_sq, to_sq):
                    promo_val = self._promotion_dialog()
                    if promo_val is None:
                        self.sounds.play("illegal")
                        return
                    self.sounds.play("promote")

                self.state_obj.premove = (from_sq, to_sq, promo_val)
                self.board_ui.set_premove_visual(from_sq, to_sq)
                self.sounds.play("pre-move")
                self.sidebar.set_status("Premove queued.")
                return

            if self.state_obj.board.turn == self.state_obj.ai_side:
                self.sounds.play("illegal")
                return

        self._apply_offline_move(from_sq, to_sq, is_opponent=False)
        self._maybe_start_ai_turn()

    def _apply_offline_move(self, from_sq: int, to_sq: int, is_opponent: bool):
        board = self.state_obj.board
        candidate = chess.Move(from_sq, to_sq)

        if self._is_promotion_move(from_sq, to_sq):
            promo = self._promotion_dialog()
            if promo is None:
                self.sounds.play("illegal")
                return
            self.sounds.play("promote")
            candidate = chess.Move(from_sq, to_sq, promotion=promo)

        if candidate not in board.legal_moves:
            self.sounds.play("illegal")
            return

        moving_piece = board.piece_at(from_sq)
        mover_color = board.turn
        is_capture = board.is_capture(candidate)
        is_castle = board.is_castling(candidate)
        captured_piece = self._get_captured_piece_pre_push(board, candidate)

        san = board.san(candidate)
        board.push(candidate)

        if captured_piece:
            self._record_capture_counter(mover_color, captured_piece)

        self._append_san(san)
        self.board_ui.set_last_move(candidate)

        self.sounds.play("move-opponent" if is_opponent else "move-self")
        if is_castle:
            self.sounds.play("castle")
        if is_capture:
            self.sounds.play("capture")
        if board.is_check():
            self.sounds.play("move-check")

        def done():
            self._finish_game_if_over()
            self._refresh_all_ui()

        if moving_piece:
            self.board_ui.animate_move(candidate, moving_piece, on_done=done)
        else:
            done()

    def _append_san(self, san: str):
        self.state_obj.san_moves.append(san)
        self.sidebar.history_list.insert(tk.END, f"{len(self.state_obj.san_moves)}. {san}")
        self.sidebar.history_list.yview_moveto(1.0)

    def _maybe_start_ai_turn(self):
        if self.state_obj.lan_enabled or not self.state_obj.running or self.state_obj.ai_side is None:
            return
        if self.state_obj.board.is_game_over() or self.state_obj.board.turn != self.state_obj.ai_side:
            return
        if self.ai.thinking:
            return

        depth = int(round(self.minimax_depth.get()))
        sf_time = float(self.stockfish_time.get())
        self.state_obj.ai_thinking = True
        self.sidebar.set_status("Computer thinking...")
        self.ai.start_think(self.state_obj.board.fen(), minimax_depth=depth, stockfish_time=sf_time)

    def _try_execute_premove(self):
        if self.state_obj.premove is None or self.state_obj.ai_side is None:
            return
        board = self.state_obj.board
        user_color = chess.BLACK if self.state_obj.ai_side == chess.WHITE else chess.WHITE
        if board.turn != user_color:
            return

        from_sq, to_sq, promo = self.state_obj.premove
        mv = chess.Move(from_sq, to_sq) if promo is None else chess.Move(from_sq, to_sq, promotion=promo)

        self.state_obj.premove = None
        self.board_ui.clear_premove_visual()

        if mv not in board.legal_moves:
            self.sounds.play("notify")
            self.sidebar.set_status("Premove invalid after AI move.")
            return

        self.sounds.play("pre-move")
        self._apply_offline_move(mv.from_square, mv.to_square, is_opponent=False)
        self._maybe_start_ai_turn()

    def _poll_ai_events(self):
        try:
            while True:
                ev, payload = self.ai.events.get_nowait()
                if ev == "AI_MOVE":
                    mv = chess.Move.from_uci(payload)
                    if mv in self.state_obj.board.legal_moves:
                        self.state_obj.ai_thinking = False
                        self._apply_offline_move(mv.from_square, mv.to_square, is_opponent=True)
                        self._try_execute_premove()
                    else:
                        self.state_obj.ai_thinking = False
                        self.sounds.play("illegal")
                        self.sidebar.set_status("AI produced an illegal move (unexpected).")

                if ev == "AI_ERROR":
                    self.state_obj.ai_thinking = False
                    self.sounds.play("notify")
                    self.sidebar.set_status(f"AI error: {payload}")
        except queue.Empty:
            pass

        self.after(60, self._poll_ai_events)

    # -------------------- LAN Poll --------------------
    def _poll_lan_events(self):
        self.lan.poll()
        self.state_obj.lan_connected_count = self.lan.connected_count
        if self.state_obj.lan_enabled:
            self._apply_spectator_ui_rules()

        try:
            while True:
                ev, payload = self.lan.events.get_nowait()

                if ev == "LAN_ROLE":
                    if payload == "WHITE":
                        self.state_obj.lan_role = chess.WHITE
                    elif payload == "BLACK":
                        self.state_obj.lan_role = chess.BLACK
                    else:
                        self.state_obj.lan_role = None
                    self.sounds.play("notify")
                    self._apply_spectator_ui_rules()
                    self._refresh_all_ui()

                if ev == "LAN_START":
                    self.state_obj.lan_started = True
                    if not self.state_obj.running and self.state_obj.lan_role is not None:
                        self.start_game()

                if ev == "LAN_FEN":
                    try:
                        self.state_obj.board.set_fen(payload)
                        self.board_ui.set_board(self.state_obj.board)
                        self._finish_game_if_over()
                        self._refresh_all_ui()
                    except Exception:
                        pass

                if ev == "LAN_LASTMOVE":
                    if payload != "none":
                        try:
                            mv = chess.Move.from_uci(payload)
                            self.board_ui.set_last_move(mv)
                        except Exception:
                            pass

                if ev == "LAN_END":
                    self.sounds.play("game-end")
                    self.state_obj.running = False
                    self._stop_timer_loop()
                    self._record_result(payload)
                    self._refresh_all_ui()

                if ev == "LAN_ERROR":
                    self.sounds.play("illegal")
                    self.sidebar.set_status(str(payload))

                if ev == "LAN_INFO":
                    self.sidebar.set_status(str(payload))

        except queue.Empty:
            pass

        self.after(60, self._poll_lan_events)

    # -------------------- Captures + UI Refresh --------------------
    def _get_captured_piece_pre_push(self, board: chess.Board, move: chess.Move):
        if not board.is_capture(move):
            return None
        if board.is_en_passant(move):
            direction = -8 if board.turn == chess.WHITE else 8
            cap_sq = move.to_square + direction
            return board.piece_at(cap_sq)
        return board.piece_at(move.to_square)

    def _record_capture_counter(self, mover_color: bool, captured_piece: chess.Piece):
        letter = {
            chess.PAWN: "P",
            chess.KNIGHT: "N",
            chess.BISHOP: "B",
            chess.ROOK: "R",
            chess.QUEEN: "Q",
            chess.KING: "K",
        }[captured_piece.piece_type]
        if letter == "K":
            return
        if mover_color == chess.WHITE:
            self.state_obj.captured_by_white[letter] += 1
        else:
            self.state_obj.captured_by_black[letter] += 1

    def _refresh_all_ui(self):
        self.board_ui.redraw()
        self._refresh_material_ui()
        self._refresh_captured_ui()
        self._refresh_timers_ui()
        self._refresh_status_ui()

    def _refresh_status_ui(self):
        board = self.state_obj.board
        turn = "White" if board.turn == chess.WHITE else "Black"
        check = " (Check)" if board.is_check() else ""
        if self.state_obj.ai_side is not None and self.ai.thinking:
            self.sidebar.set_status("Computer thinking...")
        else:
            self.sidebar.set_status(f"{turn} to move{check}.")

    def _refresh_material_ui(self):
        board = self.state_obj.board
        score = 0
        for pt, val in PIECE_VALUES.items():
            score += len(board.pieces(pt, chess.WHITE)) * val
            score -= len(board.pieces(pt, chess.BLACK)) * val

        if score > 0:
            self.sidebar.set_material(f"White +{score}")
        elif score < 0:
            self.sidebar.set_material(f"Black +{abs(score)}")
        else:
            self.sidebar.set_material("Even")

    def _captured_counter_text(self, captured_dict, victim_is_white: bool):
        glyphs = {
            ("Q", True): "♕",
            ("R", True): "♖",
            ("B", True): "♗",
            ("N", True): "♘",
            ("P", True): "♙",
            ("Q", False): "♛",
            ("R", False): "♜",
            ("B", False): "♝",
            ("N", False): "♞",
            ("P", False): "♟",
        }
        parts = []
        for letter in ["Q", "R", "B", "N", "P"]:
            n = captured_dict.get(letter, 0)
            if n > 0:
                parts.append(f"{glyphs[(letter, victim_is_white)]}x{n}")
        return "  ".join(parts)

    def _refresh_captured_ui(self):
        white_txt = self._captured_counter_text(self.state_obj.captured_by_white, victim_is_white=False)
        black_txt = self._captured_counter_text(self.state_obj.captured_by_black, victim_is_white=True)
        self.sidebar.set_captured(white_txt if white_txt else "None", black_txt if black_txt else "None")

    def _refresh_timers_ui(self):
        self.sidebar.set_timers(
            self._fmt_time(self.state_obj.white_time_left),
            self._fmt_time(self.state_obj.black_time_left),
        )

    @staticmethod
    def _fmt_time(seconds: int) -> str:
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    # -------------------- Promotion --------------------
    def _is_promotion_move(self, from_sq: int, to_sq: int) -> bool:
        board = self.state_obj.board
        piece = board.piece_at(from_sq)
        if not piece or piece.piece_type != chess.PAWN:
            return False
        to_rank = chess.square_rank(to_sq)
        return (piece.color == chess.WHITE and to_rank == 7) or (piece.color == chess.BLACK and to_rank == 0)

    def _promotion_dialog(self):
        """
        Promotion dialog WITH IMAGES (uses your pieces in png folder).
        """
        dialog = tk.Toplevel(self)
        dialog.title("Pawn Promotion")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)

        # Determine promoting color from side-to-move pawn (board.turn before push)
        promo_color = self.state_obj.board.turn

        choice = tk.IntVar(value=chess.QUEEN)
        ttk.Label(dialog, text="Choose promotion piece:", font=("Segoe UI", 11, "bold")).grid(
            row=0, column=0, padx=14, pady=(14, 8), sticky="w"
        )

        # Build image buttons
        opts = [
            ("Queen", chess.QUEEN, "Q"),
            ("Rook", chess.ROOK, "R"),
            ("Bishop", chess.BISHOP, "B"),
            ("Knight", chess.KNIGHT, "N"),
        ]

        # cache promo images locally to keep references alive
        dialog._promo_imgs = []

        grid = ttk.Frame(dialog, padding=(14, 8, 14, 0))
        grid.grid(row=1, column=0, sticky="ew")
        grid.columnconfigure((0, 1, 2, 3), weight=1)

        def set_choice(v):
            choice.set(v)

        for i, (name, val, letter) in enumerate(opts):
            # sprite key: wQ/bQ, wR/bR...
            color_prefix = "w" if promo_color == chess.WHITE else "b"
            filename = f"{color_prefix}{letter}.png"
            path = os.path.join(self.sprite_dir, filename)

            img = None
            if os.path.exists(path):
                try:
                    img = tk.PhotoImage(file=path)
                    # scale down if too big
                    if img.width() > 72:
                        factor = max(1, img.width() // 72)
                        img = img.subsample(factor, factor)
                except Exception:
                    img = None

            dialog._promo_imgs.append(img)

            b = ttk.Radiobutton(
                grid,
                text=name if img is None else "",
                variable=choice,
                value=val,
                command=lambda v=val: set_choice(v),
            )
            b.grid(row=0, column=i, padx=6, pady=6)
            if img is not None:
                b.config(image=img, compound="top")

        selected = {"value": None}

        def ok():
            selected["value"] = choice.get()
            dialog.destroy()

        def cancel():
            selected["value"] = None
            dialog.destroy()

        btns = ttk.Frame(dialog, padding=14)
        btns.grid(row=2, column=0, sticky="ew")
        btns.columnconfigure((0, 1), weight=1)

        ttk.Button(btns, text="OK", style="Accent.TButton", command=ok).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(btns, text="Cancel", style="Ghost.TButton", command=cancel).grid(row=0, column=1, sticky="ew")

        self.wait_window(dialog)
        return selected["value"]

    # -------------------- Timer --------------------
    def _start_timer_loop(self):
        self._stop_timer_loop()
        self._tick_timer()

    def _stop_timer_loop(self):
        if self._timer_job is not None:
            try:
                self.after_cancel(self._timer_job)
            except Exception:
                pass
        self._timer_job = None

    def _tick_timer(self):
        if not self.state_obj.running or self.state_obj.board.is_game_over():
            self._timer_job = None
            return

        board = self.state_obj.board
        if board.turn == chess.WHITE:
            self.state_obj.white_time_left = max(0, self.state_obj.white_time_left - 1)
            if self.state_obj.white_time_left == 10 and not self.state_obj.ten_sec_white_played:
                self.state_obj.ten_sec_white_played = True
                self.sounds.play("ten-seconds")
        else:
            self.state_obj.black_time_left = max(0, self.state_obj.black_time_left - 1)
            if self.state_obj.black_time_left == 10 and not self.state_obj.ten_sec_black_played:
                self.state_obj.ten_sec_black_played = True
                self.sounds.play("ten-seconds")

        self._refresh_timers_ui()
        self._timer_job = self.after(1000, self._tick_timer)

    # -------------------- End-of-game and DB --------------------
    def _finish_game_if_over(self):
        board = self.state_obj.board
        if not board.is_game_over():
            return
        out = board.outcome()
        if not out:
            return
        self.state_obj.running = False
        self._stop_timer_loop()
        self._record_result(out.result())
        self.sounds.play("game-end")

    def _record_result(self, raw_result: str):
        if self.state_obj.result_recorded:
            return
        self.state_obj.result_recorded = True
        self.db.record_game(
            self.state_obj.white_name,
            self.state_obj.black_name,
            raw_result,
            len(self.state_obj.san_moves),
            self.state_obj.mode,
        )

    def show_leaderboard(self):
        self.sounds.play("notify")
        top = tk.Toplevel(self)
        top.title("Game History")
        top.geometry("920x480")
        top.transient(self)

        cols = ("date", "white", "black", "result", "moves", "mode")
        tree = ttk.Treeview(top, columns=cols, show="headings")
        tree.pack(fill="both", expand=True, padx=12, pady=12)

        headers = {"date": "Date", "white": "White", "black": "Black", "result": "Result", "moves": "Moves", "mode": "Mode"}
        for c in cols:
            tree.heading(c, text=headers[c])
            tree.column(c, width=140 if c != "mode" else 260, anchor="w")

        for row in self.db.fetch_recent_games(limit=250):
            game_date, wp, bp, result, total_moves, mode = row
            tree.insert("", tk.END, values=(game_date, wp, bp, result, total_moves, mode))

    # -------------------- Window --------------------
    def _toggle_fullscreen(self, _event=None):
        self._is_fullscreen = not self._is_fullscreen
        self.attributes("-fullscreen", self._is_fullscreen)

    def _exit_fullscreen(self, _event=None):
        if self._is_fullscreen:
            self._is_fullscreen = False
            self.attributes("-fullscreen", False)

    def _on_close(self):
        self._stop_timer_loop()
        self.lan.stop()
        self.ai.stop()
        self.engine.close()
        self.destroy()


if __name__ == "__main__":
    ChessApp().mainloop()
