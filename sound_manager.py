import os

try:
    import pygame  # pip install pygame
    PYGAME_AVAILABLE = True
except Exception:
    PYGAME_AVAILABLE = False


class SoundManager:
    """
    Plays MP3 sounds from ./resources/sounds using exact filenames:
    game-start, game-end, castle, capture, pre-move, ten-seconds,
    illegal, notify, promote, move-check, move-opponent, move-self

    Requires: pip install pygame
    """

    def __init__(self, tk_root, sounds_dir: str, enabled: bool = True):
        self.tk_root = tk_root
        self.sounds_dir = sounds_dir
        self.enabled = enabled

        self._ready = False
        self._loaded = {}

        if self.enabled and PYGAME_AVAILABLE:
            try:
                # A conservative init that works on most Windows setups.
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
                self._ready = True
            except Exception:
                self._ready = False

    def _path(self, name: str) -> str:
        return os.path.join(self.sounds_dir, f"{name}.mp3")

    def play(self, name: str):
        if not self.enabled:
            return

        if self._ready:
            path = self._path(name)
            if not os.path.exists(path):
                self._fallback_beep()
                return

            try:
                snd = self._loaded.get(name)
                if snd is None:
                    snd = pygame.mixer.Sound(path)
                    self._loaded[name] = snd
                snd.play()
                return
            except Exception:
                self._fallback_beep()
                return

        self._fallback_beep()

    def _fallback_beep(self):
        try:
            self.tk_root.bell()
        except Exception:
            pass
