Chess Game Full-Scale Project in Python

Folder layout (must match):
- chess_app.py
- chess_games.db (auto-created if missing)
- resources/
  - sounds/
    - game-start.mp3, game-end.mp3, castle.mp3, capture.mp3, pre-move.mp3, ten-seconds.mp3,
      illegal.mp3, notify.mp3, promote.mp3, move-check.mp3, move-opponent.mp3, move-self.mp3
  - assets/
    - start_bg.png
    - pieces in png/
      - wP.png, wN.png, wB.png, wR.png, wQ.png, wK.png
      - bP.png, bN.png, bB.png, bR.png, bQ.png, bK.png

Notes:
- Your start_bg.png is very large (6048x4024). This build uses Pillow for proper scaling.
  Install: pip install pillow
  If Pillow is not installed, the app falls back to PhotoImage subsample (lower quality).

Run:
  python chess_app.py

Dependencies:
  pip install python-chess pygame pillow
- pygame is optional (sound falls back to Tk bell if missing).
- pillow is strongly recommended for background scaling.
