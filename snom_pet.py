import os
import sys
import math
import random
from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout, QMenu, QSystemTrayIcon
)
from PyQt6.QtCore import Qt, QTimer, QPoint, QPointF
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QPixmap, QIcon, QAction, QCursor
)
from PyQt6.QtNetwork import QLocalServer, QLocalSocket
from window_tracker import get_visible_windows
from snom_sound import (
    play_snom_cry, play_ice_attack, play_chomp, play_power_berry, play_freeze_capture, play_nap, play_angry
)

SNOM_SPRITE = [
    ".......OO....OO.......",
    "......OHIO..OHIO......",
    ".....OHIIIOOHIIIO.....",
    "....OHIIIIIIIIIIIO....",
    "...OHIHHIIIIIIHHIIO...",
    "..OHIIIIIIIIIIIIIIOO..",
    ".OHIIIIIIISSSIIIIWWO..",
    ".OIIIIISSSSSSSIIWWEO..",
    "OIIIISSSSSSSSSWWWWWO..",
    "OIISSSSSSSSSSSWWWWMO..",
    "OISSSSSSSSSSSSWWWWWOO.",
    ".OOOOOOOOOOOOOWWWWOO..",
    "...OWWOOOWWOOOWWWOO...",
    "....OO...OO....OO.....",
]

PALETTE = {
    "O": QColor(34, 58, 94),
    "I": QColor(148, 218, 252),
    "H": QColor(228, 248, 255),
    "S": QColor(96, 174, 224),
    "W": QColor(248, 252, 255),
    "E": QColor(24, 34, 54),
    "M": QColor(72, 112, 158),
}

def _resource_path(rel_path: str) -> str:
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel_path)

_SNOM_PIXMAP_CACHE = None

def _get_snom_pixmap():
    global _SNOM_PIXMAP_CACHE
    if _SNOM_PIXMAP_CACHE is None:
        p = _resource_path("snom_sprite.png")
        pm = QPixmap(p) if os.path.exists(p) else QPixmap()
        _SNOM_PIXMAP_CACHE = pm
    return _SNOM_PIXMAP_CACHE

def draw_pixel_snom(painter: QPainter, px_size: int = 3, sleeping: bool = False, petted: bool = False, powered: bool = False, emotion: str = "normal"):
    pm = _get_snom_pixmap()
    if not pm.isNull():
        scale = px_size / 3.0
        w = int(round(pm.width() * scale))
        h = int(round(pm.height() * scale))
        ox, oy = -w // 2, -h // 2 + int(round(4 * scale))
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawPixmap(ox, oy, w, h, pm)

        # Overlay subtle emotion & Starf power effects directly onto the official sprite
        painter.setPen(Qt.PenStyle.NoPen)
        if powered:
            painter.setBrush(QColor(255, 230, 90, 75))
            painter.drawEllipse(ox, oy, w, h)
        elif emotion == "angry":
            painter.setBrush(QColor(240, 60, 75, 70))
            painter.drawEllipse(ox, oy, w, h)
            # Red anime anger mark on forehead
            ax, ay = ox + int(w * 0.62), oy + int(h * 0.22)
            painter.fillRect(ax, ay, 8, 3, QColor(235, 45, 55))
            painter.fillRect(ax + 3, ay - 3, 3, 9, QColor(235, 45, 55))
        elif emotion == "sick":
            painter.setBrush(QColor(110, 215, 135, 75))
            painter.drawEllipse(ox, oy, w, h)

        # Eye expressions (official sprite eye is on right side around x=78%, y=72%)
        ex, ey = ox + int(w * 0.77), oy + int(h * 0.71)
        if sleeping or emotion == "sick":
            painter.fillRect(ex - 4, ey - 3, 9, 7, QColor(248, 250, 254))
            painter.setPen(QPen(QColor(34, 48, 72), 2))
            painter.drawLine(ex - 3, ey + 1, ex + 4, ey + 1)
        elif petted or emotion == "happy":
            painter.fillRect(ex - 4, ey - 4, 9, 8, QColor(248, 250, 254))
            painter.setPen(QPen(QColor(34, 48, 72), 2))
            painter.drawLine(ex - 3, ey + 1, ex, ey - 2)
            painter.drawLine(ex, ey - 2, ex + 3, ey + 1)
        painter.restore()
        return

    w = len(SNOM_SPRITE[0]) * px_size
    h = len(SNOM_SPRITE) * px_size
    ox, oy = -w // 2, -h // 2
    painter.setPen(Qt.PenStyle.NoPen)
    for r, row in enumerate(SNOM_SPRITE):
        for c, ch in enumerate(row):
            if ch == ".":
                continue
            col = PALETTE[ch]
            if powered and ch in ("I", "H", "S"):
                col = QColor(255, 232, 110) if ch == "H" else QColor(125, 245, 255)
            elif emotion == "angry" and ch in ("I", "H"):
                col = QColor(255, 145, 155) if ch == "H" else QColor(215, 110, 145)
            elif emotion == "sick" and ch in ("I", "H"):
                col = QColor(165, 235, 175) if ch == "H" else QColor(115, 195, 145)
            if ch == "E" and (sleeping or petted or emotion in ("angry", "sick")):
                col = PALETTE["W"]
            painter.fillRect(ox + c * px_size, oy + r * px_size, px_size, px_size, col)

    if sleeping or emotion == "sick":
        painter.fillRect(ox + 17 * px_size, oy + 7 * px_size, px_size * 2, px_size, PALETTE["O"])
        if emotion == "sick":
            painter.fillRect(ox + 19 * px_size, oy + 9 * px_size, px_size, px_size * 2, QColor(95, 185, 255))
    elif petted or emotion == "happy":
        painter.fillRect(ox + 17 * px_size, oy + 6 * px_size, px_size, px_size, PALETTE["O"])
        painter.fillRect(ox + 18 * px_size, oy + 7 * px_size, px_size, px_size, PALETTE["O"])
    elif emotion == "angry":
        painter.fillRect(ox + 16 * px_size, oy + 6 * px_size, px_size, px_size, PALETTE["O"])
        painter.fillRect(ox + 17 * px_size, oy + 7 * px_size, px_size * 2, px_size, QColor(235, 45, 55))
        painter.fillRect(ox + 13 * px_size, oy + 3 * px_size, px_size * 2, px_size, QColor(235, 45, 55))
        painter.fillRect(ox + 14 * px_size, oy + 2 * px_size, px_size, px_size * 3, QColor(235, 45, 55))
    elif emotion == "annoyed":
        painter.fillRect(ox + 16 * px_size, oy + 7 * px_size, px_size * 3, px_size, PALETTE["O"])

class BerryWidget(QWidget):
    """Individual suspended timed Sitrus Berry. Draggable by left mouse, removable by right mouse."""
    def __init__(self, x: int, y: int, on_remove_cb):
        super().__init__()
        self.on_remove_cb = on_remove_cb
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(34, 34)
        self.move(x - 17, y - 17)
        self.life = 1000  # ~30 seconds at 30ms tick
        self.max_life = 1000
        self.knocked = False
        self.vy = 0.0
        self.dragging = False
        self.drag_offset = QPoint()
        self.show()

    def center_pos(self):
        return self.pos().x() + 17, self.pos().y() + 17

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = True
            self.knocked = False
            self.vy = 0.0
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        elif event.button() == Qt.MouseButton.RightButton:
            self.on_remove_cb(self, expired=False)

    def mouseMoveEvent(self, event):
        if self.dragging:
            self.move(event.globalPosition().toPoint() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 16))
        p.drawEllipse(2, 2, 30, 30)

        ratio = max(0.0, self.life / float(self.max_life))
        p.setPen(QPen(QColor(255, 215, 65) if ratio > 0.35 else QColor(255, 75, 65), 2.5))
        p.drawArc(3, 3, 28, 28, 90 * 16, int(-ratio * 360 * 16))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 195, 40))
        p.drawEllipse(QPointF(17, 18), 8, 9)
        p.setBrush(QColor(65, 195, 75))
        p.drawEllipse(QPointF(17, 9), 5, 3)

class BerryPlacer(QWidget):
    """Invisible full-screen click catcher (alpha=1) so every Left-Click anywhere drops a berry."""
    def __init__(self, on_drop_cb):
        super().__init__()
        self.on_drop_cb = on_drop_cb
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(QApplication.primaryScreen().availableGeometry())
        self.setCursor(Qt.CursorShape.CrossCursor)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.globalPosition().toPoint()
            self.on_drop_cb(pos.x(), pos.y())
        elif event.button() == Qt.MouseButton.RightButton:
            self.hide()

    def paintEvent(self, event):
        # alpha=1 ensures X11 delivers clicks across the entire screen without any visible tint!
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 1))

def draw_pokemon_foe(painter: QPainter, cx: float, cy: float, kind: str, frightened: bool, frozen_cube: bool, frame: int):
    painter.save()
    painter.translate(int(cx), int(cy))
    painter.setPen(Qt.PenStyle.NoPen)
    if frozen_cube:
        painter.fillRect(-13, -13, 26, 26, QColor(145, 225, 255, 210))
        painter.fillRect(-10, -10, 8, 8, QColor(235, 252, 255))
        painter.setPen(QPen(QColor(45, 95, 155), 2))
        painter.drawRect(-13, -13, 26, 26)
        painter.restore()
        return

    out_c = QColor(22, 24, 36)
    if frightened:
        blink = (frame // 6) % 2 == 0
        body_c = QColor(235, 245, 255) if blink else QColor(55, 115, 235)
        eye_c = QColor(235, 55, 65) if blink else QColor(255, 225, 95)
        painter.fillRect(-12, -10, 24, 20, out_c)
        painter.fillRect(-10, -8, 20, 16, body_c)
        painter.fillRect(-6, -3, 4, 4, eye_c)
        painter.fillRect(2, -3, 4, 4, eye_c)
        painter.fillRect(-6, 4, 12, 2, eye_c)
        painter.restore()
        return

    if kind == "charcadet":
        painter.fillRect(-4, -18, 8, 6, QColor(255, 195, 45))
        painter.fillRect(-11, -12, 22, 22, out_c)
        painter.fillRect(-9, -10, 18, 18, QColor(218, 42, 46))
        painter.fillRect(-7, -6, 5, 4, QColor(85, 225, 255))
        painter.fillRect(2, -6, 5, 4, QColor(85, 225, 255))
    elif kind == "cufant":
        painter.fillRect(-13, -10, 26, 20, out_c)
        painter.fillRect(-11, -8, 22, 16, QColor(238, 135, 165))
        painter.fillRect(8, -2, 7, 8, QColor(238, 135, 165))
        painter.fillRect(-6, -5, 4, 4, QColor(35, 35, 45))
        painter.fillRect(2, -5, 4, 4, QColor(35, 35, 45))
    elif kind == "toxel":
        painter.fillRect(-3, -17, 6, 6, QColor(255, 225, 55))
        painter.fillRect(-11, -11, 22, 21, out_c)
        painter.fillRect(-9, -9, 18, 17, QColor(75, 195, 225))
        painter.fillRect(-9, 1, 18, 7, QColor(145, 75, 195))
        painter.fillRect(-6, -5, 4, 4, QColor(255, 245, 120))
        painter.fillRect(2, -5, 4, 4, QColor(255, 245, 120))
    else:
        painter.fillRect(2, -18, 4, 8, QColor(235, 55, 55))
        painter.fillRect(-12, -10, 24, 20, out_c)
        painter.fillRect(-10, -8, 20, 16, QColor(235, 185, 85))
        painter.fillRect(-6, -4, 4, 4, QColor(25, 25, 35))
        painter.fillRect(2, -4, 4, 4, QColor(25, 25, 35))
        painter.fillRect(-5, 2, 10, 4, QColor(45, 25, 25))
    painter.restore()

class BerryMazeOverlay(QWidget):
    def __init__(self, on_exit_cb):
        super().__init__()
        self.on_exit_cb = on_exit_cb
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        geom = QApplication.primaryScreen().availableGeometry()
        self.setGeometry(geom)

        self.cell = 46
        self.cols = max(13, geom.width() // self.cell)
        self.rows = max(9, geom.height() // self.cell)
        self.ox = (geom.width() - self.cols * self.cell) // 2
        self.oy = (geom.height() - self.rows * self.cell) // 2

        self.score, self.capture_combo, self.power_timer, self.nap_timer, self.frame = 0, 0, 0, 0, 0
        self.dir_x, self.dir_y, self.next_dx, self.next_dy, self.facing_right = 1, 0, 1, 0, True
        self.foe_shots = []
        self._build_level()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step_game)
        self.timer.start(30)

    def _build_level(self):
        self.walls, self.berries, self.power_berries = set(), set(), set()
        mid_c, mid_r = self.cols // 2, self.rows // 2
        self.spawn_box = (float(mid_c), float(mid_r))
        for r in range(self.rows):
            for c in range(self.cols):
                if r == 0 or r == self.rows - 1 or c == 0 or c == self.cols - 1:
                    self.walls.add((c, r))
                elif (c % 4 == 2 and r % 3 == 2) and abs(c - mid_c) > 2 and not (c <= 3 and r <= 3):
                    self.walls.add((c, r))
                elif abs(c - mid_c) <= 1 and abs(r - mid_r) <= 1:
                    continue
                else:
                    self.berries.add((c, r))
        for corner in [(1, 1), (self.cols - 2, 1), (1, self.rows - 2), (self.cols - 2, self.rows - 2)]:
            self.berries.discard(corner)
            if corner != (1, 1):
                self.power_berries.add(corner)
        self.snom_gx, self.snom_gy = 1.0, 1.0
        self.foes = [
            {"x": float(mid_c - 1), "y": float(mid_r), "dx": 0, "dy": -1, "kind": "charcadet", "frozen": 0, "corner": (self.cols - 2, 1)},
            {"x": float(mid_c), "y": float(mid_r), "dx": 0, "dy": -1, "kind": "cufant", "frozen": 0, "corner": (1, 1)},
            {"x": float(mid_c + 1), "y": float(mid_r), "dx": 0, "dy": -1, "kind": "toxel", "frozen": 0, "corner": (self.cols - 2, self.rows - 2)},
            {"x": float(mid_c), "y": float(mid_r + 1), "dx": 0, "dy": -1, "kind": "sandygast", "frozen": 0, "corner": (1, self.rows - 2)},
        ]

    def _can_move(self, gx, gy):
        return (int(round(gx)), int(round(gy))) not in self.walls

    def keyPressEvent(self, event):
        k = event.key()
        if k == Qt.Key.Key_Escape:
            self.exit_game()
        elif k in (Qt.Key.Key_Left, Qt.Key.Key_A):
            self.next_dx, self.next_dy = -1, 0
        elif k in (Qt.Key.Key_Right, Qt.Key.Key_D):
            self.next_dx, self.next_dy = 1, 0
        elif k in (Qt.Key.Key_Up, Qt.Key.Key_W):
            self.next_dx, self.next_dy = 0, -1
        elif k in (Qt.Key.Key_Down, Qt.Key.Key_S):
            self.next_dx, self.next_dy = 0, 1

    def exit_game(self):
        self.timer.stop()
        self.close()
        if self.on_exit_cb:
            self.on_exit_cb(self.score)

    def _choose_foe_dir(self, f):
        fx, fy = round(f["x"]), round(f["y"])
        if f["frozen"] > 0:
            tx, ty = self.spawn_box
        elif self.power_timer > 0:
            tx, ty = f["corner"]
        elif f["kind"] == "charcadet":
            tx, ty = self.snom_gx, self.snom_gy
        elif f["kind"] == "cufant":
            tx, ty = self.snom_gx + self.dir_x * 3, self.snom_gy + self.dir_y * 3
        elif f["kind"] == "toxel":
            tx, ty = self.snom_gx - self.dir_y * 2, self.snom_gy + self.dir_x * 2
        else:
            tx, ty = (self.snom_gx, self.snom_gy) if math.hypot(fx - self.snom_gx, fy - self.snom_gy) > 4.5 else f["corner"]

        opts = [(math.hypot((fx + dx) - tx, (fy + dy) - ty), dx, dy) for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]
                if ((dx, dy) != (-f["dx"], -f["dy"]) or f["frozen"] > 0) and self._can_move(fx + dx, fy + dy)]
        if not opts:
            opts = [(0, dx, dy) for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)] if self._can_move(fx + dx, fy + dy)]
        if opts:
            opts.sort(key=lambda item: item[0])
            f["dx"], f["dy"] = opts[0][1], opts[0][2]

    def step_game(self):
        self.frame += 1
        if self.power_timer > 0:
            self.power_timer -= 1
            if self.power_timer == 0:
                self.capture_combo = 0
        if self.nap_timer > 0:
            self.nap_timer -= 1
            self.update()
            return

        spd = 0.11 if self.power_timer > 0 else 0.095
        cx, cy = round(self.snom_gx), round(self.snom_gy)
        if abs(self.snom_gx - cx) < 0.18 and abs(self.snom_gy - cy) < 0.18:
            if self._can_move(cx + self.next_dx, cy + self.next_dy):
                self.dir_x, self.dir_y = self.next_dx, self.next_dy
            if not self._can_move(cx + self.dir_x, cy + self.dir_y):
                self.dir_x, self.dir_y = 0, 0
        if self.dir_x != 0:
            self.facing_right = (self.dir_x > 0)
        self.snom_gx += self.dir_x * spd
        self.snom_gy += self.dir_y * spd

        cell_pos = (int(round(self.snom_gx)), int(round(self.snom_gy)))
        if cell_pos in self.berries:
            self.berries.remove(cell_pos)
            self.score += 10
            play_chomp()
        if cell_pos in self.power_berries:
            self.power_berries.remove(cell_pos)
            self.score += 50
            self.power_timer, self.capture_combo = 260, 0
            play_power_berry()
        if not self.berries and not self.power_berries:
            self._build_level()

        for s in list(self.foe_shots):
            s["x"] += s["dx"] * 0.13
            s["y"] += s["dy"] * 0.13
            s["life"] -= 1
            if not self._can_move(s["x"], s["y"]) or s["life"] <= 0:
                self.foe_shots.remove(s)
            elif self.power_timer == 0 and math.hypot(s["x"] - self.snom_gx, s["y"] - self.snom_gy) < 0.55:
                self.foe_shots.clear()
                self.nap_timer = 70
                play_nap()
                break

        for f in self.foes:
            fx, fy = round(f["x"]), round(f["y"])
            if f["frozen"] > 0:
                if math.hypot(f["x"] - self.spawn_box[0], f["y"] - self.spawn_box[1]) < 0.4:
                    f["frozen"] = 0
                else:
                    if abs(f["x"] - fx) < 0.18 and abs(f["y"] - fy) < 0.18:
                        self._choose_foe_dir(f)
                    f["x"] += f["dx"] * 0.14
                    f["y"] += f["dy"] * 0.14
                continue
            if abs(f["x"] - fx) < 0.16 and abs(f["y"] - fy) < 0.16:
                self._choose_foe_dir(f)
                if self.power_timer == 0 and random.random() < 0.08 and len(self.foe_shots) < 3:
                    self.foe_shots.append({"x": f["x"], "y": f["y"], "dx": f["dx"], "dy": f["dy"], "kind": f["kind"], "life": 24})
            f_spd = 0.045 if self.power_timer > 0 else 0.065
            f["x"] += f["dx"] * f_spd
            f["y"] += f["dy"] * f_spd
            if math.hypot(f["x"] - self.snom_gx, f["y"] - self.snom_gy) < 0.65:
                if self.power_timer > 0:
                    f["frozen"] = 1
                    self.capture_combo += 1
                    self.score += 100 * (2 ** self.capture_combo)
                    play_freeze_capture()
                else:
                    self.nap_timer = 75
                    self.snom_gx, self.snom_gy = 1.0, 1.0
                    play_nap()
                    break
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        p.fillRect(self.rect(), QColor(12, 22, 38, 92))
        for (c, r) in self.walls:
            wx, wy, sz = self.ox + c * self.cell + 4, self.oy + r * self.cell + 4, self.cell - 8
            p.fillRect(wx, wy, sz, sz, QColor(55, 125, 185, 145))
            p.setPen(QPen(QColor(145, 220, 255, 200), 2))
            p.drawRect(wx, wy, sz, sz)
            p.setPen(Qt.PenStyle.NoPen)
        for (c, r) in self.berries:
            bx, by = self.ox + c * self.cell + self.cell // 2, self.oy + r * self.cell + self.cell // 2
            p.fillRect(bx - 4, by - 4, 8, 8, QColor(75, 175, 255))
            p.fillRect(bx - 3, by - 7, 6, 3, QColor(95, 220, 110))
        for (c, r) in self.power_berries:
            bx, by = self.ox + c * self.cell + self.cell // 2, self.oy + r * self.cell + self.cell // 2
            p.fillRect(bx - 8, by - 8, 16, 16, QColor(255, 215, 65))
            p.fillRect(bx - 4, by - 4, 8, 8, QColor(255, 250, 195))
        for s in self.foe_shots:
            sx, sy = int(self.ox + s["x"] * self.cell + self.cell // 2), int(self.oy + s["y"] * self.cell + self.cell // 2)
            col = QColor(255, 115, 35) if s["kind"] == "charcadet" else (QColor(255, 235, 65) if s["kind"] == "toxel" else QColor(225, 175, 85))
            p.fillRect(sx - 5, sy - 5, 10, 10, col)
        for f in self.foes:
            fx, fy = self.ox + f["x"] * self.cell + self.cell // 2, self.oy + f["y"] * self.cell + self.cell // 2
            draw_pokemon_foe(p, fx, fy, f["kind"], (self.power_timer > 0), (f["frozen"] > 0), self.frame)
        sx, sy = self.ox + self.snom_gx * self.cell + self.cell // 2, self.oy + self.snom_gy * self.cell + self.cell // 2
        p.save()
        p.translate(sx, sy)
        if not self.facing_right:
            p.scale(-1, 1)
        draw_pixel_snom(p, px_size=2, sleeping=(self.nap_timer > 0), powered=(self.power_timer > 0))
        p.restore()
        if self.nap_timer > 0:
            p.setPen(QColor(235, 248, 255))
            p.drawText(int(sx - 10), int(sy - 22), "Zzz...")
        p.fillRect(self.ox + 16, self.oy + 10, 445, 32, QColor(15, 28, 48, 215))
        p.setPen(QColor(235, 248, 255))
        status = "STARF ICE POWER! (Freeze Foes!)" if self.power_timer > 0 else "Arrow Keys / WASD  |  ESC to Exit"
        p.drawText(self.ox + 26, self.oy + 31, f"SNOM BERRY MAZE  |  Score: {self.score}  |  {status}")

class SnomPet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.resize(260, 200)

        self.frame, self.state, self.move_step = 0, "walking", 0
        self.surface_edge, self.dir, self.facing_right = "bottom", 1, True
        self.active_win = None
        self.emotion, self.emotion_timer = "normal", 0
        self.berries_eaten_streak = 0
        self.vy, self.dragging, self.drag_offset = 0.0, False, QPoint()
        self.pet_timer, self.pet_rubs, self.last_mouse = 0, 0, None
        self.particles = []
        self.berries = []
        self.maze_game = None
        self.aim_target = None
        self.placer = BerryPlacer(on_drop_cb=self._spawn_berry_at)

        layout = QVBoxLayout()
        self.bubble = QLabel("")
        self.bubble.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bubble.setFixedHeight(34)
        self.bubble.setStyleSheet(
            "background-color: rgba(245, 252, 255, 235); color: #1b3b5c;"
            "border: 2px solid #6bb8e8; border-radius: 10px; padding: 4px 8px;"
            "font-family: Arial; font-size: 11px; font-weight: bold;"
        )
        self.bubble.hide()
        layout.addWidget(self.bubble)
        layout.addStretch()
        self.setLayout(layout)

        self._setup_tray()
        avail = QApplication.primaryScreen().availableGeometry()
        self.move(avail.width() // 2 - 130, self.floor_y())

        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self.tick)
        self.tick_timer.start(30)

        self.ai_timer = QTimer(self)
        self.ai_timer.timeout.connect(self.autonomous_step)
        self.ai_timer.start(7500)

    def floor_y(self):
        return QApplication.primaryScreen().availableGeometry().bottom() - 168

    def _move_and_orient(self, nx: int, ny: int):
        dx = nx - self.pos().x()
        dy = ny - self.pos().y()
        if abs(dx) > 0 or abs(dy) > 0:
            if self.surface_edge in ("bottom", "win_top"):
                if dx != 0:
                    self.facing_right = (dx > 0)
            elif self.surface_edge in ("top", "win_bottom"):
                if dx != 0:
                    self.facing_right = (dx < 0)
            elif self.surface_edge in ("right", "win_left"):
                if dy != 0:
                    self.facing_right = (dy < 0)
            elif self.surface_edge in ("left", "win_right"):
                if dy != 0:
                    self.facing_right = (dy > 0)
        self.move(nx, ny)

    def set_emotion(self, emo, duration_frames=110):
        self.emotion = emo
        self.emotion_timer = duration_frames

    def say(self, text, ms=2600):
        if not hasattr(self, "_hide_t"):
            self._hide_t = QTimer(self)
            self._hide_t.setSingleShot(True)
            self._hide_t.timeout.connect(self.bubble.hide)
        self._hide_t.stop()
        self.bubble.setText(text)
        self.bubble.show()
        self._hide_t.start(ms)

    def _setup_tray(self):
        pix = QPixmap(32, 32)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.translate(16, 18)
        draw_pixel_snom(p, px_size=1)
        p.end()

        self.tray = QSystemTrayIcon(QIcon(pix), self)
        self.menu = QMenu()

        game_act = QAction("Play Berry Maze (Pac-Man Mini-Game)", self.menu)
        game_act.triggered.connect(self.launch_berry_maze)
        self.menu.addAction(game_act)
        self.menu.addSeparator()

        place_act = QAction("Place Berries (Left-Click Anywhere / ESC Done)", self.menu)
        place_act.triggered.connect(self.start_placing_berries)
        self.menu.addAction(place_act)

        clear_act = QAction("Clear All Berries", self.menu)
        clear_act.triggered.connect(self.clear_all_berries)
        self.menu.addAction(clear_act)
        self.menu.addSeparator()

        moves_menu = QMenu("Pokémon Moves", self.menu)
        for label, move_name in [
            ("Powder Snow (Ice Shards)", "powder_snow"),
            ("Icy Wind (Frost Gust)", "icy_wind"),
            ("Icicle Crash (Jump Slam)", "icicle_crash"),
            ("Bug Buzz (Sound Waves)", "bug_buzz"),
            ("Rest (Take a Nap)", "sleeping"),
        ]:
            act = QAction(label, moves_menu)
            act.triggered.connect(lambda checked=False, m=move_name: self.trigger_move(m))
            moves_menu.addAction(act)
        self.menu.addMenu(moves_menu)

        wake_act = QAction("Wake Up / Hop Down to Taskbar", self.menu)
        wake_act.triggered.connect(self.drop_to_taskbar)
        self.menu.addAction(wake_act)

        self.menu.addSeparator()
        quit_act = QAction("Exit Snom", self.menu)
        quit_act.triggered.connect(self.quit_app)
        self.menu.addAction(quit_act)

        self.tray.setContextMenu(self.menu)
        self.tray.show()

    def start_placing_berries(self):
        self.placer.show()
        self.placer.activateWindow()
        self.say("Left-click anywhere to drop berries! Right-click/ESC when done.", 3200)

    def _spawn_berry_at(self, bx: int, by: int):
        b = BerryWidget(bx, by, on_remove_cb=self._remove_berry)
        self.berries.append(b)
        self.placer.raise_()
        if self.emotion != "sick":
            if self.state == "sleeping":
                self.state = "walking"
            play_snom_cry()

    def _remove_berry(self, b: BerryWidget, expired=False):
        if b in self.berries:
            self.berries.remove(b)
        b.close()
        self.aim_target = None
        if expired and self.emotion != "sick":
            self.set_emotion("angry", 120)
            self.state = "bug_buzz"
            self.move_step = 0
            play_angry()
            self.say("*Grrr!! Berry expired! Snom!!*", 2800)

    def clear_all_berries(self):
        for b in list(self.berries):
            b.close()
        self.berries.clear()
        self.aim_target = None

    def launch_berry_maze(self):
        self.placer.hide()
        self.hide()
        for b in self.berries:
            b.hide()
        play_power_berry()
        self.maze_game = BerryMazeOverlay(on_exit_cb=self._on_maze_closed)
        self.maze_game.show()
        self.maze_game.activateWindow()

    def _on_maze_closed(self, score):
        self.show()
        for b in self.berries:
            b.show()
        self.state = "walking"
        play_snom_cry()
        self.say(f"Snom! Scored {score} pts!", 3500)

    def drop_to_taskbar(self):
        self.active_win = None
        self.surface_edge = "bottom"
        self.state = "falling"
        self.vy = 0.0
        self.berries_eaten_streak = 0
        if self.emotion == "sick":
            self.emotion = "normal"
        play_snom_cry()
        self.say("Snom!", 1800)

    def _get_mouth_pose(self):
        rot_deg = {
            "bottom": 0.0, "win_top": 0.0, "win_bottom": 180.0,
            "right": -90.0, "win_left": -90.0, "top": 180.0,
            "left": 90.0, "win_right": 90.0
        }[self.surface_edge]
        rad = math.radians(rot_deg)
        lx = 26.0 if self.facing_right else -26.0
        ly = 4.0
        mx = 130.0 + lx * math.cos(rad) - ly * math.sin(rad)
        my = 128.0 + lx * math.sin(rad) + ly * math.cos(rad)
        dir_sign = 1.0 if self.facing_right else -1.0
        return mx, my, math.cos(rad) * dir_sign, math.sin(rad) * dir_sign

    def trigger_move(self, move_name):
        self.state = move_name
        self.move_step = 0
        if move_name == "powder_snow":
            play_ice_attack()
            self.say("Snom used Powder Snow!", 2200)
        elif move_name == "icy_wind":
            play_ice_attack()
            self.say("Snom used Icy Wind!", 2200)
        elif move_name == "icicle_crash":
            self.active_win = None
            self.surface_edge = "bottom"
            self.vy = -11.5
            play_ice_attack()
            self.say("Snom used Icicle Crash!", 2200)
        elif move_name == "bug_buzz":
            play_snom_cry()
            self.say("Snom used Bug Buzz!", 2200)
        elif move_name == "sleeping":
            play_nap()
            self.say("Snom used Rest... Zzz...", 4000)

    def autonomous_step(self):
        if self.dragging or self.berries:
            return
        if self.state == "sleeping":
            if self.emotion == "sick":
                self.emotion = "normal"
                self.berries_eaten_streak = 0
            if random.random() < 0.45:
                self.state = "walking"
                play_snom_cry()
                self.say("*Yawns* Snom!", 2000)
            return
        if self.state != "walking":
            return
        if self.active_win and random.random() < 0.20:
            self.drop_to_taskbar()
            return
        choice = random.choices(["crawl", "powder_snow", "icy_wind", "bug_buzz", "sleeping", "flip"], weights=[45, 13, 12, 10, 10, 10])[0]
        if choice == "flip":
            self.dir *= -1
        elif choice != "crawl":
            self.trigger_move(choice)

    def _spawn_particle(self, x, y, vx, vy, kind="snow", life=26):
        self.particles.append({"x": x, "y": y, "vx": vx, "vy": vy, "kind": kind, "life": life, "max": life})

    def tick(self):
        self.frame += 1
        if self.pet_timer > 0:
            self.pet_timer -= 1
        if self.emotion_timer > 0 and self.emotion != "sick":
            self.emotion_timer -= 1
            if self.emotion_timer == 0:
                self.emotion = "normal"

        avail = QApplication.primaryScreen().availableGeometry()
        floor = self.floor_y()
        x, y = self.pos().x(), self.pos().y()
        snom_cx, snom_cy = x + 130, y + 128
        mx, my, fx, fy = self._get_mouth_pose()

        if self.active_win and self.frame % 8 == 0 and not self.dragging:
            wins = get_visible_windows(avail.width(), avail.height())
            match = next((w for w in wins if w["id"] == self.active_win["id"]), None)
            if (
                not match
                or abs(match["x"] - self.active_win["x"]) > 12
                or abs(match["y"] - self.active_win["y"]) > 12
                or abs(match["w"] - self.active_win["w"]) > 12
                or abs(match["h"] - self.active_win["h"]) > 12
            ):
                self.active_win = None
                self.surface_edge = "bottom"
                self.state = "falling"
                self.vy = 0.0
                self.set_emotion("annoyed", 80)
                play_snom_cry()
                self.say("*Whoa! Window moved/resized!* Snom!", 2400)
            else:
                self.active_win = match

        if self.berries:
            for b in list(self.berries):
                b.life -= 1
                if b.knocked and not b.dragging:
                    b.vy = min(b.vy + 0.65, 11.0)
                    b.move(b.pos().x(), min(avail.bottom() - 34, int(b.pos().y() + b.vy)))
                b.update()

                bx, by = b.center_pos()
                if math.hypot(bx - snom_cx, by - snom_cy) < 54 and self.emotion != "sick":
                    self._remove_berry(b, expired=False)
                    self.berries_eaten_streak += 1
                    play_chomp()
                    if self.berries_eaten_streak >= 4:
                        self.emotion = "sick"
                        self.state = "sleeping"
                        play_nap()
                        self.say("*Oof... ate too many berries! Tummy nap... Zzz...*", 4500)
                    else:
                        self.set_emotion("happy", 100)
                        for _ in range(8):
                            self._spawn_particle(130, 110, random.uniform(-2, 2), random.uniform(-3, -1), "heart", 26)
                        self.say(f"*Nom nom!* ({self.berries_eaten_streak}/4 berries!)", 2200)
                elif b.life <= 0:
                    self._remove_berry(b, expired=True)
        else:
            if self.emotion == "sick":
                self.emotion = "normal"
                self.berries_eaten_streak = 0
                self.state = "walking"
                play_snom_cry()
                self.say("*Tummy feels better!* Snom!", 2500)

        for p in list(self.particles):
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            if p["kind"] == "shard" and self.state == "icicle_crash":
                p["vy"] += 0.25
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        target_berry = None
        if self.berries and self.emotion != "sick":
            def _berry_cost(b):
                bx, by = b.center_pos()
                dist = math.hypot(bx - snom_cx, by - snom_cy)
                time_left_sec = b.life / 33.3
                return dist + time_left_sec * 18.0
            target_berry = min(self.berries, key=_berry_cost)

        if not self.dragging:
            if self.state == "falling":
                self.vy = min(self.vy + 0.55, 11.0)
                ny = min(floor, int(round(y + self.vy)))
                self.move(x, ny)
                if ny >= floor:
                    self.vy, self.surface_edge, self.state = 0.0, "bottom", "walking"
            elif self.state == "icicle_crash":
                self.move_step += 1
                self.vy += 0.75
                ny = min(floor, int(round(y + self.vy)))
                self.move(x, ny)
                if ny >= floor and self.move_step > 6:
                    for _ in range(12):
                        self._spawn_particle(130, 132, random.uniform(-4.5, 4.5), random.uniform(-5.5, -1.5), "shard", 24)
                    self.vy, self.state = 0.0, "walking"
            elif self.state == "powder_snow":
                self.move_step += 1
                if self.move_step % 2 == 0:
                    if self.aim_target:
                        tx, ty = self.aim_target
                        ang = math.atan2(ty - (y + my), tx - (x + mx)) + random.uniform(-0.10, 0.10)
                        dist = math.hypot(tx - (x + mx), ty - (y + my))
                        spd = max(7.5, dist / 14.0)
                        self._spawn_particle(mx, my, math.cos(ang) * spd, math.sin(ang) * spd, "shard", 22)
                    else:
                        spd, perp = random.uniform(5.5, 8.5), random.uniform(-1.5, 1.5)
                        self._spawn_particle(mx, my, fx * spd - fy * perp, fy * spd + fx * perp, "shard", 24)
                if target_berry and not target_berry.knocked and self.move_step == 16:
                    target_berry.knocked = True
                    self.say("*Knocked the Berry down!*", 2000)
                if self.move_step >= 30:
                    self.aim_target = None
                    self.state = "walking"
            elif self.state == "icy_wind":
                self.move_step += 1
                if self.move_step % 2 == 0:
                    spd, swirl = random.uniform(3.5, 6.0), math.sin(self.frame * 0.45) * 2.2
                    self._spawn_particle(mx, my, fx * spd - fy * swirl, fy * spd + fx * swirl, "snow", 26)
                if self.move_step >= 38:
                    self.state = "walking"
            elif self.state == "bug_buzz":
                self.move_step += 1
                if self.move_step % 8 == 0:
                    self._spawn_particle(130, 126, 0, 0, "ring", 18)
                if self.move_step >= 34:
                    self.state = "walking"
            elif self.state == "sleeping":
                if self.frame % 24 == 0:
                    self._spawn_particle(mx, my - 10, 0.3, -0.9, "zzz", 38)

            elif self.state == "walking":
                spd = 2.65 if target_berry else 1.15
                wins = get_visible_windows(avail.width(), avail.height())

                if target_berry:
                    bx, by = target_berry.center_pos()
                    berry_win = next((w for w in wins if w["x"] - 40 <= bx <= w["x"] + w["w"] + 40 and w["y"] - 50 <= by <= w["y"] + w["h"] + 50), None)

                    if berry_win and not self.active_win and self.surface_edge == "bottom":
                        left_wx, right_wx = berry_win["x"] - 148, berry_win["x"] + berry_win["w"] - 112
                        climb_x = left_wx if abs(bx - berry_win["x"]) < abs(bx - (berry_win["x"] + berry_win["w"])) else right_wx
                        if abs(x - climb_x) > 8:
                            self._move_and_orient(int(round(x + (spd if climb_x > x else -spd))), floor)
                        else:
                            self.active_win = berry_win
                            self.surface_edge = "win_left" if climb_x == left_wx else "win_right"
                            self._move_and_orient(climb_x, floor - 3)
                        self.update()
                        return

                    if self.active_win:
                        w = self.active_win
                        if berry_win and berry_win["id"] != w["id"]:
                            self.drop_to_taskbar()
                            return
                        if self.surface_edge in ("win_left", "win_right"):
                            wall_x = (w["x"] - 148) if self.surface_edge == "win_left" else (w["x"] + w["w"] - 112)
                            target_y = (w["y"] - 148) if by <= w["y"] + 25 else int(by - 128)
                            dy = target_y - y
                            if abs(dy) > 6:
                                self._move_and_orient(wall_x, int(round(y + (spd if dy > 0 else -spd))))
                            elif by <= w["y"] + 25:
                                self.surface_edge = "win_top"
                                self._move_and_orient(wall_x + (4 if bx > x + 130 else -4), w["y"] - 148)
                        elif self.surface_edge == "win_top":
                            dx = (bx - 130) - x
                            if abs(dx) > 6:
                                self._move_and_orient(int(round(x + (spd if dx > 0 else -spd))), w["y"] - 148)
                            elif by < w["y"] - 45 and not target_berry.knocked:
                                self.aim_target = (bx, by)
                                self.trigger_move("powder_snow")
                                return

                    else:
                        near_left, near_right = (bx <= 95), (bx >= avail.width() - 95)
                        near_top, near_bottom = (by <= 85), (by >= floor + 70)
                        if self.surface_edge == "bottom":
                            if near_bottom:
                                dx = (bx - 130) - x
                                if abs(dx) > 4:
                                    self._move_and_orient(int(round(x + (spd if dx > 0 else -spd))), floor)
                            elif near_left:
                                nx = int(round(x - spd))
                                self._move_and_orient(max(-50, nx), floor)
                                if nx <= -50:
                                    self.surface_edge = "left"
                                    self._move_and_orient(-50, floor - 3)
                            elif near_right or near_top:
                                nx = int(round(x + spd))
                                self._move_and_orient(min(avail.width() - 190, nx), floor)
                                if nx >= avail.width() - 190:
                                    self.surface_edge = "right"
                                    self._move_and_orient(avail.width() - 190, floor - 3)
                            else:
                                dx = (bx - 130) - x
                                if abs(dx) > 10:
                                    self._move_and_orient(int(round(x + (spd if dx > 0 else -spd))), floor)
                                elif not target_berry.knocked:
                                    self.aim_target = (bx, by)
                                    self.trigger_move("powder_snow")
                                    return
                        elif self.surface_edge == "right":
                            if near_right:
                                dy = (by - 128) - y
                                if abs(dy) > 4:
                                    self._move_and_orient(avail.width() - 190, int(round(y + (spd if dy > 0 else -spd))))
                            elif near_top:
                                ny = int(round(y - spd))
                                self._move_and_orient(avail.width() - 190, max(5, ny))
                                if ny <= 5:
                                    self.surface_edge = "top"
                                    self._move_and_orient(avail.width() - 194, 5)
                            else:
                                ny = int(round(y + spd))
                                self._move_and_orient(avail.width() - 190, min(floor, ny))
                                if ny >= floor:
                                    self.surface_edge = "bottom"
                        elif self.surface_edge == "left":
                            if near_left:
                                dy = (by - 128) - y
                                if abs(dy) > 4:
                                    self._move_and_orient(-50, int(round(y + (spd if dy > 0 else -spd))))
                            elif near_top:
                                ny = int(round(y - spd))
                                self._move_and_orient(-50, max(5, ny))
                                if ny <= 5:
                                    self.surface_edge = "top"
                                    self._move_and_orient(-46, 5)
                            else:
                                ny = int(round(y + spd))
                                self._move_and_orient(-50, min(floor, ny))
                                if ny >= floor:
                                    self.surface_edge = "bottom"
                        elif self.surface_edge == "top":
                            if near_top:
                                dx = (bx - 130) - x
                                if abs(dx) > 4:
                                    self._move_and_orient(int(round(x + (spd if dx > 0 else -spd))), 5)
                            else:
                                self.drop_to_taskbar()
                                return

                elif self.active_win:
                    w = self.active_win
                    if self.surface_edge == "win_left":
                        wall_x = w["x"] - 148
                        ny = int(round(y + self.dir * spd))
                        if ny <= w["y"] - 148:
                            self.surface_edge, self.dir = "win_top", 1
                            self._move_and_orient(wall_x + 4, w["y"] - 148)
                        elif ny >= w["y"] + w["h"] - 112:
                            self.drop_to_taskbar()
                        else:
                            self._move_and_orient(wall_x, ny)
                    elif self.surface_edge == "win_right":
                        wall_x = w["x"] + w["w"] - 112
                        ny = int(round(y + self.dir * spd))
                        if ny <= w["y"] - 148:
                            self.surface_edge, self.dir = "win_top", -1
                            self._move_and_orient(wall_x - 4, w["y"] - 148)
                        elif ny >= w["y"] + w["h"] - 112:
                            self.drop_to_taskbar()
                        else:
                            self._move_and_orient(wall_x, ny)
                    elif self.surface_edge == "win_top":
                        nx = int(round(x + self.dir * spd))
                        if nx + 130 > w["x"] + w["w"]:
                            neighbor = next((nw for nw in wins if nw["id"] != w["id"] and abs(nw["x"] - (w["x"] + w["w"])) < 45 and abs(nw["y"] - w["y"]) < 45), None)
                            if neighbor:
                                self.active_win = neighbor
                                self._move_and_orient(neighbor["x"] - 120, neighbor["y"] - 148)
                            else:
                                self.surface_edge, self.dir = "win_right", 1
                                self._move_and_orient(w["x"] + w["w"] - 112, w["y"] - 144)
                        elif nx + 130 < w["x"]:
                            neighbor = next((nw for nw in wins if nw["id"] != w["id"] and abs((nw["x"] + nw["w"]) - w["x"]) < 45 and abs(nw["y"] - w["y"]) < 45), None)
                            if neighbor:
                                self.active_win = neighbor
                                self._move_and_orient(neighbor["x"] + neighbor["w"] - 140, neighbor["y"] - 148)
                            else:
                                self.surface_edge, self.dir = "win_left", 1
                                self._move_and_orient(w["x"] - 148, w["y"] - 144)
                        else:
                            self._move_and_orient(nx, w["y"] - 148)
                    elif self.surface_edge == "win_bottom":
                        nx = int(round(x + self.dir * spd))
                        if nx + 130 < w["x"] or nx + 130 > w["x"] + w["w"]:
                            self.drop_to_taskbar()
                        else:
                            self._move_and_orient(nx, w["y"] + w["h"] - 112)
                else:
                    if self.surface_edge == "bottom":
                        nx = int(round(x + self.dir * spd))
                        hit_win = next((w for w in wins if w["y"] + w["h"] >= floor + 60 and (abs((nx + 130) - w["x"]) < 14 or abs((nx + 130) - (w["x"] + w["w"])) < 14)), None)
                        if hit_win and random.random() < 0.12:
                            self.active_win = hit_win
                            is_left = abs((nx + 130) - hit_win["x"]) < abs((nx + 130) - (hit_win["x"] + hit_win["w"]))
                            self.surface_edge = "win_left" if is_left else "win_right"
                            self.dir = -1
                            self._move_and_orient((hit_win["x"] - 148) if is_left else (hit_win["x"] + hit_win["w"] - 112), floor - 3)
                        else:
                            self._move_and_orient(nx, floor)
                            if nx >= avail.width() - 190:
                                self.surface_edge = "right"
                                self._move_and_orient(avail.width() - 190, floor - 3)
                            elif nx <= -50:
                                self.surface_edge = "left"
                                self._move_and_orient(-50, floor - 3)
                    elif self.surface_edge == "right":
                        ny = int(round(y - self.dir * spd))
                        self._move_and_orient(avail.width() - 190, ny)
                        if ny <= 5:
                            self.surface_edge = "top"
                            self._move_and_orient(avail.width() - 194, 5)
                        elif ny >= floor:
                            self.surface_edge = "bottom"
                            self._move_and_orient(avail.width() - 194, floor)
                    elif self.surface_edge == "top":
                        nx = int(round(x - self.dir * spd))
                        self._move_and_orient(nx, 5)
                        if nx <= -50:
                            self.surface_edge = "left"
                            self._move_and_orient(-50, 8)
                        elif nx >= avail.width() - 190:
                            self.surface_edge = "right"
                            self._move_and_orient(avail.width() - 190, 8)
                    elif self.surface_edge == "left":
                        ny = int(round(y + self.dir * spd))
                        self._move_and_orient(-50, ny)
                        if ny >= floor:
                            self.surface_edge = "bottom"
                            self._move_and_orient(-46, floor)
                        elif ny <= 5:
                            self.surface_edge = "top"
                            self._move_and_orient(-46, 5)

        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for pt in self.particles:
            r = pt["life"] / pt["max"]
            px, py = int(pt["x"]), int(pt["y"])
            if pt["kind"] == "shard":
                p.fillRect(px - 4, py - 4, 8, 8, QColor(148, 218, 252))
                p.fillRect(px - 2, py - 2, 4, 4, QColor(235, 250, 255))
            elif pt["kind"] == "snow":
                p.fillRect(px - 3, py - 3, 6, 6, QColor(225, 248, 255))
            elif pt["kind"] == "ring":
                rad = int((1.0 - r) * 50.0 + 10.0)
                p.setPen(QPen(QColor(255, 95, 95, int(r * 220)) if self.emotion == "angry" else QColor(135, 245, 130, int(r * 220)), 3))
                p.drawEllipse(QPointF(px, py), rad, rad)
                p.setPen(Qt.PenStyle.NoPen)
            elif pt["kind"] == "zzz":
                p.setPen(QColor(75, 135, 195))
                p.drawText(px, py, "Zzz")
            elif pt["kind"] == "heart":
                p.fillRect(px - 3, py - 3, 6, 6, QColor(255, 115, 155))

        p.save()
        p.translate(130, 128)
        rot_deg = {"bottom": 0.0, "win_top": 0.0, "win_bottom": 180.0, "right": -90.0, "win_left": -90.0, "top": 180.0, "left": 90.0, "win_right": 90.0}[self.surface_edge]
        p.rotate(rot_deg)
        if not self.facing_right:
            p.scale(-1, 1)
        buzz_x = math.sin(self.frame * 1.8) * 3.5 if self.state == "bug_buzz" else 0.0
        p.translate(int(buzz_x), 0)
        crawl = math.sin(self.frame * 0.22) if self.state == "walking" else 0.0
        p.scale(1.0 + crawl * 0.12, 1.0 - crawl * 0.08)
        draw_pixel_snom(p, px_size=3, sleeping=(self.state == "sleeping"), petted=(self.pet_timer > 0), emotion=self.emotion)
        p.restore()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging, self.active_win, self.surface_edge = True, None, "bottom"
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging = False
            self.trigger_move(random.choice(["powder_snow", "icy_wind", "icicle_crash", "bug_buzz"]))

    def mouseMoveEvent(self, event):
        pos = event.globalPosition().toPoint()
        if self.dragging:
            self.move(pos - self.drag_offset)
        else:
            if self.last_mouse is not None and 3 < (pos - self.last_mouse).manhattanLength() < 45:
                self.pet_rubs += 1
                self.pet_timer = 15
                if self.pet_rubs >= 16:
                    self.pet_rubs = 0
                    self.set_emotion("happy", 90)
                    play_snom_cry()
                    for _ in range(5):
                        self._spawn_particle(130 + random.randint(-15, 15), 100, random.uniform(-1, 1), -1.8, "heart", 24)
                    self.say("*Happy Snom squeak!*", 2200)
            self.last_mouse = pos

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.dragging:
            self.dragging = False
            avail = QApplication.primaryScreen().availableGeometry()
            wins = get_visible_windows(avail.width(), avail.height())
            sx, sy = self.pos().x() + 130, self.pos().y() + 148
            landed = next((w for w in wins if w["x"] <= sx <= w["x"] + w["w"] and abs(sy - w["y"]) < 36), None)
            if landed:
                self.active_win = landed
                self.surface_edge = "win_top"
                self.state = "walking"
                self.move(self.pos().x(), landed["y"] - 148)
            elif self.pos().y() < self.floor_y() - 10:
                self.state, self.vy = "falling", 0.0
            else:
                self.state = "walking"

    def contextMenuEvent(self, event):
        self.menu.exec(event.globalPos())

    def quit_app(self):
        self.placer.close()
        self.clear_all_berries()
        self.tray.hide()
        QApplication.instance().quit()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    server_name = "snom_desktop_pet_single_instance"
    probe = QLocalSocket()
    probe.connectToServer(server_name)
    if probe.waitForConnected(150):
        sys.exit(0)
    QLocalServer.removeServer(server_name)
    lock_server = QLocalServer()
    lock_server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    lock_server.listen(server_name)
    snom = SnomPet()
    snom.show()
    play_snom_cry()
    snom.say("Snom! (Right-click for Place Berries, Berry Maze & Moves!)")
    sys.exit(app.exec())
