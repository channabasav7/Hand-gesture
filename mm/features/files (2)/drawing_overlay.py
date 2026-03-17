# drawing_overlay.py — Feature #11: Screen Drawing Overlay
#
# Creates a transparent full-screen pygame window on top of everything.
# When drawing mode is active, the index finger position draws on screen.
#
# Activate: voice "start drawing" or hold gesture for 1.5s
# Deactivate: voice "stop drawing" or same hold gesture
# Clear: voice "clear drawing" or fist gesture while in draw mode
# Color: voice "red", "blue", "green", "yellow"

import threading
import time
import numpy as np

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False
    print("[Drawing] pygame not installed. Drawing overlay unavailable.")


class DrawingOverlay:
    COLORS = {
        "red":    (255,  60,  60),
        "green":  ( 60, 220,  80),
        "blue":   ( 60, 130, 255),
        "yellow": (255, 220,  50),
        "white":  (255, 255, 255),
        "orange": (255, 140,  40),
        "pink":   (255,  80, 180),
    }
    DEFAULT_COLOR = "red"
    BRUSH_SIZES   = [4, 8, 14, 20]   # Cycle with voice "bigger" / "smaller"

    def __init__(self, screen_w: int = 1920, screen_h: int = 1080):
        self.screen_w     = screen_w
        self.screen_h     = screen_h
        self.active       = False
        self._color_name  = self.DEFAULT_COLOR
        self.brush_idx    = 1   # Default to 8px
        self._prev_pt     = None
        self._thread      = None
        self._running     = False

        if not PYGAME_AVAILABLE:
            return

        # Surface to draw on (shared between threads)
        self._canvas_lock = threading.Lock()
        self._strokes     = []   # list of (points, color, width)
        self._current_stroke = []

        self._thread = threading.Thread(target=self._run_window, daemon=True)

    # ── Properties ───────────────────────────────────────────────────────────

    @property
    def color(self):
        return self.COLORS.get(self._color_name, (255, 60, 60))

    @property
    def brush_size(self):
        return self.BRUSH_SIZES[self.brush_idx]

    # ── Pygame window ─────────────────────────────────────────────────────────

    def _run_window(self):
        if not PYGAME_AVAILABLE:
            return

        pygame.init()
        flags  = pygame.NOFRAME | pygame.SRCALPHA
        screen = pygame.display.set_mode((self.screen_w, self.screen_h), flags)
        pygame.display.set_caption("Drawing Overlay")

        # Make window always on top and transparent background
        try:
            import ctypes
            hwnd = pygame.display.get_wm_info()["window"]
            ctypes.windll.user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002)
            # Set window transparency color key
            ctypes.windll.user32.SetLayeredWindowAttributes(
                hwnd, 0x000000, 0, 0x1)
        except Exception:
            pass  # Non-Windows platform

        canvas = pygame.Surface((self.screen_w, self.screen_h), pygame.SRCALPHA)
        canvas.fill((0, 0, 0, 0))

        clock = pygame.time.Clock()

        while self._running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self._running = False

            screen.fill((0, 0, 0, 0))

            if self.active:
                # Draw all completed strokes
                with self._canvas_lock:
                    for pts, col, width in self._strokes:
                        if len(pts) >= 2:
                            pygame.draw.lines(screen, col + (200,), False, pts, width)
                    # Draw active stroke
                    if len(self._current_stroke) >= 2:
                        pygame.draw.lines(screen, self.color + (220,),
                                          False, self._current_stroke, self.brush_size)

            pygame.display.flip()
            clock.tick(60)

        pygame.quit()

    # ── Drawing API ──────────────────────────────────────────────────────────

    def start(self):
        if not PYGAME_AVAILABLE:
            return
        self._running = True
        if self._thread and not self._thread.is_alive():
            self._thread = threading.Thread(target=self._run_window, daemon=True)
            self._thread.start()

    def activate(self):
        """Enter drawing mode."""
        self.active = True
        print("[Drawing] Drawing mode ON")

    def deactivate(self):
        """Exit drawing mode, keep strokes visible."""
        self.active = False
        self._prev_pt = None
        # Save current stroke
        with self._canvas_lock:
            if self._current_stroke:
                self._strokes.append((
                    list(self._current_stroke),
                    self.color,
                    self.brush_size
                ))
                self._current_stroke = []
        print("[Drawing] Drawing mode OFF (strokes preserved)")

    def clear(self):
        """Clear all strokes."""
        with self._canvas_lock:
            self._strokes.clear()
            self._current_stroke.clear()
        print("[Drawing] Canvas cleared")

    def add_point(self, x: int, y: int):
        """Add a point to the current stroke (call from main loop)."""
        if not self.active:
            return
        with self._canvas_lock:
            self._current_stroke.append((x, y))
            # Cap stroke length to avoid memory bloat
            if len(self._current_stroke) > 500:
                self._strokes.append((
                    list(self._current_stroke),
                    self.color,
                    self.brush_size
                ))
                self._current_stroke = []

    def set_color(self, name: str):
        if name in self.COLORS:
            self._color_name = name
            print(f"[Drawing] Color: {name}")

    def bigger(self):
        self.brush_idx = min(self.brush_idx + 1, len(self.BRUSH_SIZES) - 1)
        print(f"[Drawing] Brush size: {self.brush_size}px")

    def smaller(self):
        self.brush_idx = max(self.brush_idx - 1, 0)
        print(f"[Drawing] Brush size: {self.brush_size}px")

    def stop(self):
        self._running = False
