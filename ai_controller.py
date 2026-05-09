import queue
import threading
import chess

from chess_engine import PIECE_VALUES


class AIController:
    """
    runs AI-offline mode in a background thread so the UI never freezes.
    emits events into self.events:

      ("AI_MOVE", "<uci>")
      ("AI_ERROR", "<message>")
    """

    def __init__(self, engine):
        self.engine = engine
        self.events = queue.Queue()
        self.thinking = False
        self._stop = threading.Event()
        self._thread = None

    def stop(self):
        self._stop.set()

    def start_think(self, fen: str, minimax_depth: int = 2, stockfish_time: float = 0.25):
        if self.thinking:
            return
        self.thinking = True
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._think_worker,
            args=(fen, minimax_depth, stockfish_time),
            daemon=True,
        )
        self._thread.start()

    def _think_worker(self, fen: str, minimax_depth: int, stockfish_time: float):
        try:
            if self.engine.has_stockfish():
                uci = self.engine.stockfish_bestmove(fen, move_time=stockfish_time)
                self.events.put(("AI_MOVE", uci))
            else:
                board = chess.Board(fen)
                mv = self._minimax_root(board, depth=max(1, minimax_depth))
                if mv is None:
                    raise RuntimeError("No legal move found")
                self.events.put(("AI_MOVE", mv.uci()))
        except Exception as e:
            self.events.put(("AI_ERROR", str(e)))
        finally:
            self.thinking = False

    # ---------- Minimax Algorithm ----------
    def _minimax_root(self, board: chess.Board, depth: int):
        best_move = None
        best_score = -10**9 if board.turn == chess.WHITE else 10**9

        for mv in board.legal_moves:
            board.push(mv)
            score = self._minimax(board, depth - 1, alpha=-10**9, beta=10**9)
            board.pop()

            if board.turn == chess.WHITE:
                # after pop-up this algorithm, it's still original in color turn 
                # so compare using original player's perspective & position
                pass

            if board.turn == chess.WHITE:
                # white tries to maximize
                if score > best_score:
                    best_score = score
                    best_move = mv
            else:
                # black-color tries to minimize
                if score < best_score:
                    best_score = score
                    best_move = mv

        return best_move

    def _minimax(self, board: chess.Board, depth: int, alpha: int, beta: int) -> int:
        if depth <= 0 or board.is_game_over():
            return self._evaluate(board)

        if board.turn == chess.WHITE:
            value = -10**9
            for mv in board.legal_moves:
                board.push(mv)
                value = max(value, self._minimax(board, depth - 1, alpha, beta))
                board.pop()
                alpha = max(alpha, value)
                if alpha >= beta:
                    break
            return value
        else:
            value = 10**9
            for mv in board.legal_moves:
                board.push(mv)
                value = min(value, self._minimax(board, depth - 1, alpha, beta))
                board.pop()
                beta = min(beta, value)
                if alpha >= beta:
                    break
            return value

    def _evaluate(self, board: chess.Board) -> int:
        # material evaluation only simple & stable
        score = 0
        for pt, val in PIECE_VALUES.items():
            score += len(board.pieces(pt, chess.WHITE)) * val
            score -= len(board.pieces(pt, chess.BLACK)) * val
        return score
