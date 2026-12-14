"""Small custom widgets: a drawn car icon and a car-driving-across-the-road progress bar."""
import math
import os
import sys
import tkinter as tk
from tkinter import ttk

CAR_WIDTH = 60       # drawn width at scale 1.0 (fallback car)
CAR_HEIGHT = 25

# Put your own images in the assets/ folder next to main.py:
#   assets/car_icon.png      static icon in the Search section
#   assets/car_progress.png  car that drives across the progress bar (should face right)
ICON_NAME = "car_icon"
PROGRESS_NAME = "car_progress"


def _asset_dir():
    # PyInstaller unpacks bundled files to sys._MEIPASS; otherwise use <project root>/assets
    base = getattr(sys, "_MEIPASS", None)
    if not base:
        here = os.path.abspath(__file__)                       # .../carscraper/ui/widgets.py
        base = os.path.dirname(os.path.dirname(os.path.dirname(here)))
    return os.path.join(base, "assets")


def load_image(name, max_w, max_h):
    """Load assets/<name>.png (or .gif) as a PhotoImage, shrunk by a whole-number factor
    to fit within max_w x max_h. Returns None if there's no usable file."""
    for ext in (".png", ".gif"):
        path = os.path.join(_asset_dir(), name + ext)
        if not os.path.exists(path):
            continue
        try:
            img = tk.PhotoImage(file=path)
        except tk.TclError:
            continue
        factor = max(1, math.ceil(img.width() / max_w), math.ceil(img.height() / max_h))
        return img.subsample(factor) if factor > 1 else img
    return None


def _bg(widget):
    """Background colour that matches the surrounding ttk theme."""
    return ttk.Style().lookup("TFrame", "background") or widget.winfo_toplevel().cget("bg")


def draw_car(canvas, x, y, scale=1.0, body="#2f6fdb", tag="car"):
    """Draw a simple side-view car (facing right) with its top-left at (x, y).
    Every piece gets `tag` so the whole car can be moved together."""
    def pts(*coords):
        out = []
        for i in range(0, len(coords), 2):
            out += [x + coords[i] * scale, y + coords[i + 1] * scale]
        return out

    def oval(cx, cy, r, **kw):
        canvas.create_oval(x + (cx - r) * scale, y + (cy - r) * scale,
                           x + (cx + r) * scale, y + (cy + r) * scale, tags=tag, **kw)

    # cabin and body
    canvas.create_polygon(pts(14, 8, 20, 0, 42, 0, 50, 8), fill=body, outline="#1d3f80", tags=tag)
    canvas.create_polygon(pts(0, 20, 0, 11, 4, 8, 56, 8, 60, 12, 60, 20),
                          fill=body, outline="#1d3f80", tags=tag)
    # windows
    canvas.create_polygon(pts(18, 8, 22, 2, 30, 2, 30, 8), fill="#cfe6ff", outline="", tags=tag)
    canvas.create_polygon(pts(33, 8, 33, 2, 41, 2, 46, 8), fill="#cfe6ff", outline="", tags=tag)
    # headlight, tail light
    oval(57, 12, 1.8, fill="#ffe27a", outline="")
    oval(2.5, 12, 1.5, fill="#e03b3b", outline="")
    # wheels
    for cx in (14, 46):
        oval(cx, 20, 5, fill="#222222", outline="")
        oval(cx, 20, 2, fill="#bbbbbb", outline="")


class CarIcon(tk.Canvas):
    """Car picture for the Search section: assets/car_icon.png, or a drawn car if missing."""

    MAX_W, MAX_H = 120, 70

    def __init__(self, parent, scale=1.6):
        bg = _bg(parent)
        img = load_image(ICON_NAME, self.MAX_W, self.MAX_H)
        if img:
            super().__init__(parent, width=img.width() + 8, height=img.height() + 8,
                             highlightthickness=0, bd=0, bg=bg)
            self._img = img                                  # keep a reference or Tk drops it
            self.create_image(4, 4, image=img, anchor="nw")
        else:
            w, h = int(CAR_WIDTH * scale) + 8, int(CAR_HEIGHT * scale) + 8
            super().__init__(parent, width=w, height=h, highlightthickness=0, bd=0, bg=bg)
            draw_car(self, 4, 4, scale)


class CarProgress(tk.Canvas):
    """Indeterminate progress bar: a car drives across a road again and again.
    Same start()/stop() calls as ttk.Progressbar."""

    STEP_PX = 3

    def __init__(self, parent, width=240, height=36):
        super().__init__(parent, width=width, height=height, highlightthickness=0, bd=0,
                         bg=_bg(parent))
        self._bar_w, self._bar_h = width, height     # NB: self._w is tkinter's own widget name
        self._job = None
        self._x = 4
        road_y = height - 5
        self.create_line(0, road_y, width, road_y, fill="#888888", width=2)
        for dx in range(0, width, 24):                      # dashed centre line
            self.create_line(dx, road_y + 2, dx + 10, road_y + 2, fill="#bbbbbb")
        img = load_image(PROGRESS_NAME, 90, height - 6)
        if img:                                              # assets/car_progress.png, facing right
            self._img = img                                  # keep a reference or Tk drops it
            self._car_w = img.width()
            self.create_image(4, road_y, image=img, anchor="sw", tags="car")
        else:
            scale = 0.8
            self._car_w = CAR_WIDTH * scale
            draw_car(self, 4, road_y - 21 * scale - 2, scale)

    def start(self, interval=15):
        self.stop()
        self._interval = interval
        self._tick()

    def _tick(self):
        self.move("car", self.STEP_PX, 0)
        self._x += self.STEP_PX
        if self._x > self._bar_w:                           # off the right edge: wrap to the left
            self.move("car", -(self._bar_w + self._car_w + 4), 0)
            self._x = -self._car_w
        self._job = self.after(self._interval, self._tick)

    def stop(self):
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        self.move("car", 4 - self._x, 0)                    # park at the left
        self._x = 4
