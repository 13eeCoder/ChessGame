import tkinter as tk
import chess


class ChessBoardUI(tk.Canvas):
    """
    Tkinter Canvas chessboard:
    - Click piece -> shows legal target squares (green)
    - If target square has opponent piece -> highlight red
    - Last move highlighted
    - Premove highlight supported
    """
    def __init__(self, master, on_move_attempt, get_sprite_image_callback=None):
        super().__init__(master, bg="#0F1115", highlightthickness=0)
        self.on_move_attempt = on_move_attempt
        self.get_sprite_image_callback = get_sprite_image_callback

        self.board = chess.Board()

        self.selected_sq = None
        self.legal_targets = set()

        self.last_move = None
        self.premove_visual = None  # (from,to)

        self._animating = False

        self.bind("<Button-1>", self._on_click)
        self.bind("<Configure>", lambda _e: self.redraw())

    def set_board(self, board: chess.Board):
        self.board = board
        self.selected_sq = None
        self.legal_targets.clear()
        self.redraw()

    def set_last_move(self, move: chess.Move | None):
        self.last_move = move
        self.redraw()

    def set_premove_visual(self, from_sq: int, to_sq: int):
        self.premove_visual = (from_sq, to_sq)
        self.redraw()

    def clear_premove_visual(self):
        self.premove_visual = None
        self.redraw()

    def _square_px(self) -> int:
        w = max(1, self.winfo_width())
        h = max(1, self.winfo_height())
        return max(1, min(w, h) // 8)

    def _xy_to_square(self, x: int, y: int):
        sp = self._square_px()
        file_ = x // sp
        rank_from_top = y // sp
        if not (0 <= file_ <= 7 and 0 <= rank_from_top <= 7):
            return None
        rank = 7 - rank_from_top
        return chess.square(file_, rank)

    def _square_to_xy(self, sq: int):
        sp = self._square_px()
        file_ = chess.square_file(sq)
        rank = chess.square_rank(sq)
        x = file_ * sp
        y = (7 - rank) * sp
        return x, y

    def _on_click(self, event):
        if self._animating:
            return

        sq = self._xy_to_square(event.x, event.y)
        if sq is None:
            return

        piece = self.board.piece_at(sq)

        # If a piece is selected and user clicked a legal target: attempt move.
        if self.selected_sq is not None and sq in self.legal_targets:
            self.on_move_attempt(self.selected_sq, sq)
            self.selected_sq = None
            self.legal_targets.clear()
            self.redraw()
            return

        # Otherwise, select if it's current side's piece.
        if piece and piece.color == self.board.turn:
            self.selected_sq = sq
            self._compute_legal_targets()
            self.redraw()
        else:
            self.selected_sq = None
            self.legal_targets.clear()
            self.redraw()

    def _compute_legal_targets(self):
        self.legal_targets.clear()
        if self.selected_sq is None:
            return
        for mv in self.board.legal_moves:
            if mv.from_square == self.selected_sq:
                self.legal_targets.add(mv.to_square)

    def redraw(self):
        self.delete("all")
        sp = self._square_px()

        board_w = sp * 8
        board_h = sp * 8

        # Center board in canvas if canvas larger
        w = max(1, self.winfo_width())
        h = max(1, self.winfo_height())
        ox = (w - board_w) // 2
        oy = (h - board_h) // 2

        light = "#E6E2D3"
        dark = "#7A6A55"
        sel = "#4C8DFF"
        legal = "#55AA55"
        kill = "#D95C5C"
        last = "#E6C84C"
        prem = "#9B59B6"

        # draw squares
        for r in range(8):
            for f in range(8):
                x1 = ox + f * sp
                y1 = oy + r * sp
                x2 = x1 + sp
                y2 = y1 + sp
                is_dark = (r + f) % 2 == 1
                base = dark if is_dark else light

                sq = chess.square(f, 7 - r)

                # last move highlight
                if self.last_move and (sq == self.last_move.from_square or sq == self.last_move.to_square):
                    base = last

                # premove highlight
                if self.premove_visual and (sq == self.premove_visual[0] or sq == self.premove_visual[1]):
                    base = prem

                # selection highlight
                if self.selected_sq == sq:
                    base = sel

                self.create_rectangle(x1, y1, x2, y2, fill=base, outline=base)

        # legal move dots / kill squares
        for to_sq in self.legal_targets:
            px = self.board.piece_at(to_sq)
            x, y = self._square_to_xy(to_sq)
            x += ox
            y += oy
            if px and px.color != self.board.turn:
                # kill square red border
                self.create_rectangle(x + 2, y + 2, x + sp - 2, y + sp - 2, outline=kill, width=4)
            else:
                # green dot
                cx = x + sp // 2
                cy = y + sp // 2
                rad = max(4, sp // 10)
                self.create_oval(cx - rad, cy - rad, cx + rad, cy + rad, fill=legal, outline=legal)

        # pieces
        for sq in chess.SQUARES:
            piece = self.board.piece_at(sq)
            if not piece:
                continue
            x, y = self._square_to_xy(sq)
            x += ox
            y += oy

            img = None
            if self.get_sprite_image_callback:
                img = self.get_sprite_image_callback(piece, sp)

            if img:
                self.create_image(x + sp // 2, y + sp // 2, image=img)
            else:
                # Unicode fallback
                glyph = piece.unicode_symbol()
                self.create_text(
                    x + sp // 2,
                    y + sp // 2,
                    text=glyph,
                    font=("Segoe UI Symbol", max(14, int(sp * 0.6))),
                )

    def animate_move(self, move: chess.Move, moving_piece: chess.Piece, on_done=None):
        # Minimal: do not animate deeply; just redraw and call done
        self._animating = True
        self.after(10, lambda: self._finish_anim(on_done))

    def _finish_anim(self, on_done):
        self._animating = False
        if on_done:
            on_done()
