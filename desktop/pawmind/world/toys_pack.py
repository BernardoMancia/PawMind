from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QWidget

from ..body.pet import overlay_flags, set_no_activate
from ..core.physics import Body
from .toys_extra import (
    BubbleWandWidget,
    DiscoBallWidget,
    LaserDotWidget,
    MagicDiceWidget,
    MusicBoxWidget,
    PaperPlaneWidget,
    RubberDuckWidget,
    SketchpadWidget,
    TrampolineWidget,
    TreatWidget,
    YarnBallWidget,
)

CRYSTAL_FORTUNES: tuple[str, ...] = (
    "Vejo café quentinho e zero bugs no seu futuro próximo!",
    "Um grande plot twist positivo chega antes do fim do dia!",
    "Os astros dizem: dê uma pausa de 3 minutos e estique as costas!",
    "Sua próxima ideia criativa vai ser nota 1000!",
    "Crítico 20 detectado na sua sorte hoje!",
    "Uma música incrível vai melhorar seu humor em 300%!",
    "Os cristais revelam: seu pet merece um cafuné em breve!",
    "Cuidado: excesso de genialidade pode causar sorrisos repentinos!",
    "A energia do desktop está 100% favorável para concluir sua meta!",
    "Previsão cósmica: hoje é dia de vitória e boas risadas!",
    "As estrelas cochicham: beba um copo d'água agora para ganhar +50 XP!",
    "Vejo memes lendários atravessando sua tela muito em breve!",
)

PIANO_FREQS: tuple[float, ...] = (523.25, 587.33, 659.25, 698.46, 783.99, 880.0, 987.77, 1046.5)

SKETCHPAD_ARTS: tuple[tuple[str, list[list[str]]], ...] = (
    (
        "Coração Pixel",
        [
            [".", "#ff5252", "#ff5252", ".", ".", "#ff5252", "#ff5252", "."],
            ["#ff5252", "#ff8a80", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252"],
            ["#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252"],
            [".", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "#ff5252", "."],
            [".", ".", "#ff5252", "#ff5252", "#ff5252", "#ff5252", ".", "."],
            [".", ".", ".", "#ff5252", "#ff5252", ".", ".", "."],
        ],
    ),
    (
        "Fatia de Pizza",
        [
            [".", ".", ".", "#ffd54f", "#ffd54f", ".", ".", "."],
            [".", ".", "#ffd54f", "#ff5252", "#ffd54f", "#ffd54f", ".", "."],
            [".", "#ffd54f", "#ffd54f", "#ffd54f", "#ff5252", "#ffd54f", "#ffd54f", "."],
            ["#ffd54f", "#ff5252", "#ffd54f", "#ffd54f", "#ffd54f", "#ff5252", "#ffd54f", "#ffd54f"],
            ["#d48c3b", "#d48c3b", "#d48c3b", "#d48c3b", "#d48c3b", "#d48c3b", "#d48c3b", "#d48c3b"],
        ],
    ),
    (
        "Estrela Brilhante",
        [
            [".", ".", ".", "#ffd740", ".", ".", "."],
            [".", ".", "#ffd740", "#fff59d", "#ffd740", ".", "."],
            ["#ffd740", "#ffd740", "#fff59d", "#ffffff", "#fff59d", "#ffd740", "#ffd740"],
            [".", "#ffd740", "#ffd740", "#ffd740", "#ffd740", "#ffd740", "."],
            [".", "#ffd740", ".", ".", ".", "#ffd740", "."],
        ],
    ),
    (
        "Patinha Neon",
        [
            [".", "#00e5ff", ".", "#00e5ff", ".", "#00e5ff", "."],
            ["#00e5ff", ".", ".", ".", ".", ".", "#00e5ff"],
            [".", ".", "#00e5ff", "#00e5ff", "#00e5ff", ".", "."],
            [".", "#00e5ff", "#69f0ae", "#69f0ae", "#69f0ae", "#00e5ff", "."],
            [".", "#00e5ff", "#00e5ff", "#00e5ff", "#00e5ff", "#00e5ff", "."],
        ],
    ),
    (
        "Foguete Espacial",
        [
            [".", ".", ".", "#ff5252", ".", ".", "."],
            [".", ".", "#eceff1", "#00e5ff", "#eceff1", ".", "."],
            [".", ".", "#eceff1", "#eceff1", "#eceff1", ".", "."],
            [".", "#ff5252", "#eceff1", "#eceff1", "#eceff1", "#ff5252", "."],
            [".", ".", "#ff9800", "#ffd740", "#ff9800", ".", "."],
        ],
    ),
    (
        "Coroa Real",
        [
            ["#ffd740", ".", ".", "#ffd740", ".", ".", "#ffd740"],
            ["#ffd740", "#ffd740", ".", "#ffd740", ".", "#ffd740", "#ffd740"],
            ["#ffd740", "#ff4081", "#ffd740", "#00e5ff", "#ffd740", "#69f0ae", "#ffd740"],
            ["#ffb300", "#ffb300", "#ffb300", "#ffb300", "#ffb300", "#ffb300", "#ffb300"],
        ],
    ),
    (
        "Nota Musical",
        [
            [".", ".", ".", "#ea80fc", "#ea80fc", "#ea80fc", "."],
            [".", ".", ".", "#ea80fc", ".", "#ea80fc", "."],
            [".", ".", ".", "#ea80fc", ".", "#ea80fc", "."],
            [".", "#00e5ff", "#ea80fc", "#ea80fc", ".", "#ea80fc", "."],
            [".", "#ea80fc", "#ea80fc", ".", "#ea80fc", "#ea80fc", "."],
        ],
    ),
    (
        "Diamante Mágico",
        [
            [".", ".", "#80d8ff", "#80d8ff", "#80d8ff", ".", "."],
            [".", "#40c4ff", "#e1f5fe", "#ffffff", "#40c4ff", "#40c4ff", "."],
            ["#00b0ff", "#40c4ff", "#80d8ff", "#40c4ff", "#00b0ff", "#0091ea", "#00b0ff"],
            [".", "#00b0ff", "#40c4ff", "#00b0ff", "#0091ea", "#00b0ff", "."],
            [".", ".", ".", "#0091ea", ".", ".", "."],
        ],
    ),
)


class _BaseToyWidget(QWidget):
    interacted = Signal(str)

    def __init__(self, toy_id: str, w: int, h: int, x: float = 300.0, y: float = 360.0):
        super().__init__(None, overlay_flags())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(w, h)
        self.toy_id = toy_id
        self.x_pos = float(x)
        self.y_pos = float(y)
        self.last_interaction = time.monotonic()
        self._dragging = False
        self._grab = None
        self._press_pos = None
        self.place()
        self.hide()

    def showEvent(self, event):
        super().showEvent(event)
        set_no_activate(self)

    def place(self):
        self.move(int(self.x_pos - self.width() / 2), int(self.y_pos - self.height() / 2))

    def move_to(self, x: float, y: float):
        self.x_pos = float(x)
        self.y_pos = float(y)
        self.place()

    def spawn_at(self, x: float, y: float):
        self.x_pos = float(x)
        self.y_pos = float(y)
        self.last_interaction = time.monotonic()
        self.place()
        self.show()
        self.update()

    def anchor_xy(self) -> tuple[float, float]:
        return (self.x_pos, self.y_pos)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if self.isVisible():
            self.update()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.last_interaction = time.monotonic()
        self.update()
        return {"sfx": "pickup", "particles": "stars", "anim": "wiggle_excite"}

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            pos = event.globalPosition().toPoint()
            self._press_pos = pos
            self._dragging = True
            self._grab = pos - self.frameGeometry().topLeft()
            self.last_interaction = time.monotonic()

    def mouseMoveEvent(self, event):
        if self._dragging and self._grab is not None:
            pt = event.globalPosition().toPoint() - self._grab
            self.move(pt)
            self.x_pos = pt.x() + self.width() / 2.0
            self.y_pos = pt.y() + self.height() / 2.0
            self.last_interaction = time.monotonic()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            moved = (event.globalPosition().toPoint() - self._press_pos).manhattanLength() if self._press_pos else 99
            self._grab = None
            self._press_pos = None
            if moved <= 7:
                self.on_user_click()

    def on_user_click(self):
        self.last_interaction = time.monotonic()
        self.interacted.emit(self.toy_id)
        self.update()


class SkateboardWidget(_BaseToyWidget):
    def __init__(self, x: float = 300.0, y: float = 400.0):
        self.vx = 0.0
        self.wheel_spin = 0.0
        self.ollie_until = 0.0
        super().__init__("skateboard", 88, 36, x, y)

    def spawn_at(self, x: float, y: float):
        self.vx = random.choice([-180.0, 180.0])
        self.ollie_until = 0.0
        super().spawn_at(x, y)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, _t, r, b = bounds
        if not self._dragging:
            self.x_pos += self.vx * dt
            self.vx *= max(0.0, 1.0 - dt * 1.15)
            self.wheel_spin += self.vx * dt * 0.08
            if self.x_pos < l + 50.0:
                self.x_pos = l + 50.0
                self.vx = abs(self.vx) * 0.85 + 60.0
            elif self.x_pos > r - 50.0:
                self.x_pos = r - 50.0
                self.vx = -(abs(self.vx) * 0.85 + 60.0)
            base_y = b - 18.0
            if now < self.ollie_until:
                phase = (self.ollie_until - now) / 0.45
                self.y_pos = base_y - math.sin(phase * math.pi) * 34.0
            else:
                self.y_pos = base_y
            self.place()
        if abs(self.vx) > 4.0 or now < self.ollie_until:
            self.update()

    def on_user_click(self):
        self.vx = random.choice([-320.0, 320.0])
        self.ollie_until = time.monotonic() + 0.45
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        now = time.monotonic()
        direction = 1.0 if self.x_pos >= pet_x else -1.0
        self.vx = direction * random.uniform(280.0, 420.0)
        self.ollie_until = now + 0.45
        self.last_interaction = now
        self.update()
        return {
            "sfx": "spin",
            "particles": "sparks",
            "anim": "joy_bounce",
            "jump_vx": direction * 300.0,
            "jump_vy": -360.0,
            "jump_omega": direction * 320.0,
            "say": "Ollie perfeito no Skate Turbo!",
            "icon": "🛹",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.translate(self.width() / 2.0, self.height() / 2.0)
        if now < self.ollie_until:
            p.rotate(-14.0 if self.vx >= 0 else 14.0)
        grad = QLinearGradient(QPointF(-36, -6), QPointF(36, 4))
        grad.setColorAt(0.0, QColor("#00e5ff"))
        grad.setColorAt(0.5, QColor("#7c4dff"))
        grad.setColorAt(1.0, QColor("#ff4081"))
        p.setBrush(grad)
        p.setPen(QPen(QColor("#eceff1"), 1.6))
        deck = QPainterPath()
        deck.moveTo(-36, -3)
        deck.quadTo(-40, -10, -28, -8)
        deck.lineTo(28, -8)
        deck.quadTo(40, -10, 36, -3)
        deck.quadTo(32, 3, 24, 3)
        deck.lineTo(-24, 3)
        deck.quadTo(-32, 3, -36, -3)
        p.drawPath(deck)
        for wx in (-20.0, 20.0):
            p.setBrush(QColor("#ffd54f"))
            p.setPen(QPen(QColor("#263238"), 1.5))
            p.drawEllipse(QPointF(wx, 9.0), 6.0, 6.0)
            ax = math.cos(self.wheel_spin) * 3.5
            ay = math.sin(self.wheel_spin) * 3.5
            p.drawLine(QPointF(wx - ax, 9.0 - ay), QPointF(wx + ax, 9.0 + ay))
        p.end()


class FrisbeeWidget(_BaseToyWidget):
    def __init__(self, x: float = 320.0, y: float = 240.0):
        self.vx = 260.0
        self.vy = -30.0
        self.spin = 0.0
        super().__init__("frisbee", 68, 30, x, y)

    def spawn_at(self, x: float, y: float):
        self.vx = random.choice([-320.0, 320.0])
        self.vy = -80.0
        super().spawn_at(x, y)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, t, r, b = bounds
        if not self._dragging:
            self.vy += (75.0 - math.sin(now * 3.4) * 65.0) * dt
            self.vy = max(-200.0, min(180.0, self.vy))
            self.x_pos += self.vx * dt
            self.y_pos += self.vy * dt
            self.spin += dt * 14.0
            if self.x_pos < l + 38.0:
                self.x_pos = l + 38.0
                self.vx = abs(self.vx) * 0.94 + 45.0
            elif self.x_pos > r - 38.0:
                self.x_pos = r - 38.0
                self.vx = -(abs(self.vx) * 0.94 + 45.0)
            if self.y_pos < t + 45.0:
                self.y_pos = t + 45.0
                self.vy = abs(self.vy) * 0.6
            elif self.y_pos > b - 44.0:
                self.y_pos = b - 44.0
                self.vy = -140.0
            self.place()
        self.update()

    def on_user_click(self):
        self.vx = random.choice([-420.0, 420.0])
        self.vy = -170.0
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.vx = (1.0 if self.x_pos >= pet_x else -1.0) * random.uniform(340.0, 460.0)
        self.vy = random.uniform(-210.0, -130.0)
        self.last_interaction = time.monotonic()
        self.update()
        return {
            "sfx": "swish",
            "particles": "stars",
            "anim": "celebrate",
            "jump_vx": 0.0,
            "jump_vy": -330.0,
            "say": "Peguei o Frisbee no ar! Toma de volta!",
            "icon": "🥏",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        p.translate(cx, cy)
        p.rotate(max(-18.0, min(18.0, self.vy * 0.08)))
        grad = QLinearGradient(QPointF(-28, -8), QPointF(28, 8))
        grad.setColorAt(0.0, QColor("#00e5ff"))
        grad.setColorAt(0.5, QColor("#69f0ae"))
        grad.setColorAt(1.0, QColor("#00b0ff"))
        p.setBrush(grad)
        p.setPen(QPen(QColor("#ffffff"), 1.8))
        p.drawEllipse(QPointF(0, 0), 28.0, 9.5)
        p.setBrush(QColor(255, 255, 255, 110))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(math.cos(self.spin) * 6.0, -2.0), 12.0, 3.5)
        p.end()


class BeachBallWidget(_BaseToyWidget):
    def __init__(self, x: float = 290.0, y: float = 340.0):
        self.body = Body(x, y, 27, 27)
        self.spin = 0.0
        self._samples = []
        super().__init__("beach_ball", 64, 64, x, y)

    def move_to(self, x: float, y: float):
        self.body.x = float(x)
        self.body.y = float(y)
        self.body.vx = self.body.vy = 0.0
        super().move_to(x, y)

    def anchor_xy(self) -> tuple[float, float]:
        return (self.body.x, self.body.y)

    def spawn_at(self, x: float, y: float):
        self.body.x = float(x)
        self.body.y = float(y)
        self.body.vx = random.uniform(-160.0, 160.0)
        self.body.vy = -260.0
        self.body.grounded = False
        super().spawn_at(x, y)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, t, r, b = bounds
        if not self._dragging:
            self.body.vy += 420.0 * dt
            self.body.vx *= max(0.0, 1.0 - dt * 0.25)
            self.body.x += self.body.vx * dt
            self.body.y += self.body.vy * dt
            self.spin += self.body.vx * dt * 0.035
            if self.body.x < l + 30.0:
                self.body.x = l + 30.0
                self.body.vx = abs(self.body.vx) * 0.88
            elif self.body.x > r - 30.0:
                self.body.x = r - 30.0
                self.body.vx = -abs(self.body.vx) * 0.88
            if self.body.y < t + 30.0:
                self.body.y = t + 30.0
                self.body.vy = abs(self.body.vy) * 0.8
            elif self.body.y > b - 30.0:
                self.body.y = b - 30.0
                self.body.vy = -max(150.0, abs(self.body.vy) * 0.82)
            self.x_pos, self.y_pos = self.body.x, self.body.y
            self.place()
        self.update()

    def on_user_click(self):
        self.body.vx = random.uniform(-240.0, 240.0)
        self.body.vy = -340.0
        super().on_user_click()

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if self._dragging:
            self.body.x, self.body.y = self.x_pos, self.y_pos

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        side = 1.0 if self.body.x >= pet_x else -1.0
        self.body.vx = side * random.uniform(190.0, 320.0)
        self.body.vy = -380.0
        self.last_interaction = time.monotonic()
        self.update()
        return {
            "sfx": "bounce",
            "particles": "stars",
            "anim": "joy_bounce",
            "jump_vx": 0.0,
            "jump_vy": -280.0,
            "say": "Embaixadinha com a Bola de Praia! Não deixa cair!",
            "icon": "🏖️",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx, cy = self.width() / 2.0, self.height() / 2.0
        p.translate(cx, cy)
        p.rotate(math.degrees(self.spin))
        colors = ("#ff5252", "#ffffff", "#40c4ff", "#ffffff", "#ffd740", "#69f0ae")
        rect = QRectF(-26, -26, 52, 52)
        p.setPen(QPen(QColor("#263238"), 1.4))
        for idx, col in enumerate(colors):
            p.setBrush(QColor(col))
            p.drawPie(rect, idx * 60 * 16, 60 * 16)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(0, 0), 6.5, 6.5)
        p.end()


class BoomerangWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 260.0):
        self.origin_x = float(x)
        self.origin_y = float(y)
        self.phase = 0.0
        self.spin = 0.0
        self.radius_x = 180.0
        self.radius_y = 64.0
        super().__init__("boomerang", 58, 58, x, y)

    def spawn_at(self, x: float, y: float):
        self.origin_x = float(x)
        self.origin_y = float(y)
        self.phase = 0.0
        super().spawn_at(x, y)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, t, r, b = bounds
        if not self._dragging:
            self.phase += dt * 2.35
            self.spin += dt * 16.0
            nx = self.origin_x + math.cos(self.phase) * self.radius_x
            ny = self.origin_y + math.sin(self.phase * 2.0) * self.radius_y
            self.x_pos = max(l + 32.0, min(r - 32.0, nx))
            self.y_pos = max(t + 40.0, min(b - 48.0, ny))
            self.place()
        self.update()

    def on_user_click(self):
        self.origin_x = self.x_pos
        self.origin_y = self.y_pos
        self.radius_x = random.uniform(160.0, 260.0)
        self.phase = 0.0
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.origin_x = pet_x + random.choice([-120.0, 120.0])
        self.origin_y = max(120.0, pet_y - 60.0)
        self.phase = 0.0
        self.last_interaction = time.monotonic()
        return {
            "sfx": "swish",
            "particles": "sparks",
            "anim": "wiggle_excite",
            "jump_vx": 0.0,
            "jump_vy": -280.0,
            "say": "Joguei o Bumerangue e ele sempre volta!",
            "icon": "🪃",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2.0, self.height() / 2.0)
        p.rotate(math.degrees(self.spin))
        path = QPainterPath()
        path.moveTo(-18, -12)
        path.quadTo(4, -22, 18, 12)
        path.quadTo(12, 18, 4, 10)
        path.quadTo(-2, -6, -18, -2)
        path.closeSubpath()
        p.setBrush(QColor("#ff9800"))
        p.setPen(QPen(QColor("#ffe082"), 2.0))
        p.drawPath(path)
        p.end()


class PogoStickWidget(_BaseToyWidget):
    def __init__(self, x: float = 300.0, y: float = 390.0):
        self.vx = 0.0
        self.vy = 0.0
        self.bounce_phase = 0.0
        super().__init__("pogo_stick", 46, 76, x, y)

    def spawn_at(self, x: float, y: float):
        self.vx = random.choice([-90.0, 90.0])
        self.vy = -260.0
        super().spawn_at(x, y)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, _t, r, b = bounds
        if not self._dragging:
            self.vy += 1200.0 * dt
            self.x_pos += self.vx * dt
            self.y_pos += self.vy * dt
            if self.x_pos < l + 34.0:
                self.x_pos = l + 34.0
                self.vx = abs(self.vx)
            elif self.x_pos > r - 34.0:
                self.x_pos = r - 34.0
                self.vx = -abs(self.vx)
            floor_y = b - 38.0
            if self.y_pos >= floor_y:
                self.y_pos = floor_y
                if abs(self.vy) > 90.0:
                    self.vy = -abs(self.vy) * 0.72
                    self.bounce_phase = now + 0.25
                else:
                    self.vy = 0.0
                    self.vx *= 0.85
            self.place()
        self.update()

    def on_user_click(self):
        self.vx = random.uniform(-140.0, 140.0)
        self.vy = -460.0
        self.bounce_phase = time.monotonic() + 0.25
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        side = 1.0 if self.x_pos >= pet_x else -1.0
        self.vx = side * random.uniform(110.0, 200.0)
        self.vy = -480.0
        self.bounce_phase = time.monotonic() + 0.30
        self.last_interaction = time.monotonic()
        return {
            "sfx": "bounce",
            "particles": "stars",
            "anim": "joy_bounce",
            "jump_vx": self.vx,
            "jump_vy": -540.0,
            "say": "Boing! Boing! Pula-Pula turbo na barra de tarefas!",
            "icon": "🦘",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        sq = 0.82 if now < self.bounce_phase else 1.0
        cx = self.width() / 2.0
        p.setPen(QPen(QColor("#00e5ff"), 4.5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx, 12), QPointF(cx, 54 * sq))
        p.setPen(QPen(QColor("#ff4081"), 5.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx - 14, 12), QPointF(cx + 14, 12))
        p.setPen(QPen(QColor("#ffd54f"), 3.5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx - 12, 46 * sq), QPointF(cx + 12, 46 * sq))
        p.setPen(QPen(QColor("#b0bec5"), 2.5))
        y_top = 48 * sq
        for i in range(4):
            y0 = y_top + i * 5.0 * sq
            p.drawLine(QPointF(cx - 5, y0), QPointF(cx + 5, y0 + 2.5 * sq))
            p.drawLine(QPointF(cx + 5, y0 + 2.5 * sq), QPointF(cx - 5, y0 + 5.0 * sq))
        p.setBrush(QColor("#263238"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(cx - 5, 68 * sq, 10, 6), 3, 3)
        p.end()


class BasketballHoopWidget(_BaseToyWidget):
    scored = Signal(int)

    def __init__(self, x: float = 360.0, y: float = 280.0):
        self.score = 0
        self.shot_t = 0.0
        self.shooting = False
        self.swish_until = 0.0
        super().__init__("basketball", 116, 118, x, y)

    def shoot(self):
        self.shooting = True
        self.shot_t = 0.0
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        if self.shooting:
            self.shot_t += dt * 1.45
            if self.shot_t >= 1.0:
                self.shooting = False
                self.score += 2
                self.swish_until = now + 0.7
                self.scored.emit(self.score)
            self.update()
        elif now < self.swish_until:
            self.update()

    def on_user_click(self):
        self.shoot()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.shoot()
        return {
            "sfx": "swish",
            "particles": "confetti",
            "anim": "celebrate",
            "jump_vx": 0.0,
            "jump_vy": -360.0,
            "say": f"Arremesso de 3 pontos! Placar da cesta: {self.score + 2} pts!",
            "icon": "🏀",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.setBrush(QColor(22, 30, 44, 235))
        p.setPen(QPen(QColor("#ff7043"), 2.4))
        p.drawRoundedRect(QRectF(18, 12, 80, 52), 8, 8)
        p.setPen(QPen(QColor("#ffffff"), 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(42, 28, 32, 22))
        p.setPen(QColor("#ffd54f"))
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        p.drawText(QRectF(20, 14, 76, 15), Qt.AlignCenter, f"PTS {self.score}")
        sway = math.sin(now * 24.0) * 4.0 if now < self.swish_until else 0.0
        p.setPen(QPen(QColor("#ff5722"), 4.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(38, 56), QPointF(78, 56))
        p.setPen(QPen(QColor("#eceff1"), 1.5))
        for i in range(5):
            nx = 40 + i * 9
            p.drawLine(QPointF(nx, 56), QPointF(nx + sway + (58 - nx) * 0.22, 86))
        p.drawLine(QPointF(44 + sway * 0.5, 72), QPointF(72 + sway * 0.5, 72))
        if self.shooting:
            u = self.shot_t
            bx = 16 + 42 * u
            by = 98 - math.sin(u * math.pi) * 86 + (58 - 98) * u
            p.setBrush(QColor("#ff7043"))
            p.setPen(QPen(QColor("#3e2723"), 1.4))
            p.drawEllipse(QPointF(bx, by), 11.0, 11.0)
        p.end()


class RCCarWidget(_BaseToyWidget):
    def __init__(self, x: float = 300.0, y: float = 400.0):
        self.vx = 210.0
        self.turbo_until = 0.0
        self.wheel_spin = 0.0
        super().__init__("rc_car", 84, 42, x, y)

    def spawn_at(self, x: float, y: float):
        self.vx = random.choice([-220.0, 220.0])
        self.turbo_until = time.monotonic() + 1.2
        super().spawn_at(x, y)

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, _t, r, b = bounds
        if not self._dragging:
            mult = 1.75 if now < self.turbo_until else 1.0
            self.x_pos += self.vx * mult * dt
            self.wheel_spin += self.vx * mult * dt * 0.09
            if self.x_pos < l + 48.0:
                self.x_pos = l + 48.0
                self.vx = abs(self.vx)
            elif self.x_pos > r - 48.0:
                self.x_pos = r - 48.0
                self.vx = -abs(self.vx)
            self.y_pos = b - 22.0
            self.place()
        self.update()

    def on_user_click(self):
        self.vx = -self.vx if abs(self.vx) > 20 else 240.0
        self.turbo_until = time.monotonic() + 2.2
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.turbo_until = time.monotonic() + 2.8
        self.vx = (1.0 if self.x_pos >= pet_x else -1.0) * 260.0
        self.last_interaction = time.monotonic()
        return {
            "sfx": "launch",
            "particles": "sparks",
            "anim": "wiggle_excite",
            "say": "Vruuuum! Corrida turbo com o Carrinho RC!",
            "icon": "🏎️",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.translate(self.width() / 2.0, self.height() / 2.0)
        if self.vx < 0:
            p.scale(-1.0, 1.0)
        if now < self.turbo_until:
            p.setBrush(QColor("#ff9800"))
            p.setPen(Qt.NoPen)
            p.drawPolygon(QPolygonF([QPointF(-30, 4), QPointF(-42, 0), QPointF(-30, -4)]))
        p.setBrush(QColor("#ff1744"))
        p.setPen(QPen(QColor("#ffffff"), 1.6))
        p.drawRoundedRect(QRectF(-28, -4, 56, 15), 6, 6)
        p.setBrush(QColor("#00e5ff"))
        p.drawRoundedRect(QRectF(-14, -14, 28, 12), 5, 5)
        p.setPen(QPen(QColor("#cfd8dc"), 1.6))
        p.drawLine(QPointF(-20, -4), QPointF(-25, -18))
        p.setBrush(QColor("#ffd740"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(26, 2), 3.5, 3.5)
        for wx in (-17.0, 17.0):
            p.setBrush(QColor("#263238"))
            p.setPen(QPen(QColor("#00e5ff"), 1.6))
            p.drawEllipse(QPointF(wx, 11.0), 7.5, 7.5)
        p.end()


class PunchingBagWidget(_BaseToyWidget):
    def __init__(self, x: float = 310.0, y: float = 390.0):
        self.tilt = 0.0
        self.omega = 0.0
        self.hits = 0
        super().__init__("punching_bag", 76, 94, x, y)

    def bonk(self, dir_x: float = 1.0):
        self.omega += dir_x * random.uniform(340.0, 520.0)
        self.hits += 1
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        if not self._dragging:
            accel = -42.0 * self.tilt - 3.6 * self.omega
            self.omega += accel * dt
            self.tilt = max(-52.0, min(52.0, self.tilt + self.omega * dt))
            self.y_pos = bounds[3] - 46.0
            self.place()
        if abs(self.tilt) > 0.3 or abs(self.omega) > 0.5:
            self.update()

    def on_user_click(self):
        self.bonk(random.choice([-1.0, 1.0]))
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        side = 1.0 if self.x_pos >= pet_x else -1.0
        self.bonk(side)
        return {
            "sfx": "bounce",
            "particles": "sparks",
            "anim": "wiggle_excite",
            "say": "Paf! Patadinha ninja no João-Bobo!",
            "icon": "🥊",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2.0
        p.translate(cx, self.height() - 12.0)
        p.rotate(self.tilt)
        p.setBrush(QColor("#e53935"))
        p.setPen(QPen(QColor("#ffcdd2"), 1.8))
        p.drawEllipse(QPointF(0, -10), 18.0, 12.0)
        grad = QLinearGradient(QPointF(-16, -68), QPointF(16, -12))
        grad.setColorAt(0.0, QColor("#ffca28"))
        grad.setColorAt(1.0, QColor("#ff7043"))
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(-15, -66, 30, 56), 14, 14)
        p.setBrush(QColor("#1e272e"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(-5, -50), 2.5, 2.5)
        p.drawEllipse(QPointF(5, -50), 2.5, 2.5)
        p.setPen(QPen(QColor("#1e272e"), 1.8))
        p.drawArc(QRectF(-6, -45, 12, 8), 200 * 16, 140 * 16)
        p.end()


class MiniPianoWidget(_BaseToyWidget):
    note_triggered = Signal(list)

    def __init__(self, x: float = 320.0, y: float = 400.0):
        self.active_key = -1
        self.active_until = 0.0
        super().__init__("mini_piano", 136, 56, x, y)

    def play_riff(self, idx: int | None = None):
        now = time.monotonic()
        k = random.randint(0, 7) if idx is None else max(0, min(7, int(idx)))
        self.active_key = k
        self.active_until = now + 0.45
        self.last_interaction = now
        notes = [
            (PIANO_FREQS[k], 0.08, "sine"),
            (PIANO_FREQS[(k + 2) % 8], 0.08, "sine"),
            (PIANO_FREQS[(k + 4) % 8], 0.12, "triangle"),
        ]
        self.note_triggered.emit(notes)
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if self.isVisible() and now < self.active_until:
            self.update()

    def on_user_click(self):
        self.play_riff()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.play_riff()
        return {
            "sfx": "",
            "particles": "notes",
            "anim": "joy_bounce",
            "dance_s": 2.4,
            "say": "Improvisando um solo no Mini Teclado Synth!",
            "icon": "🎹",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.setBrush(QColor("#1a1f2e"))
        p.setPen(QPen(QColor("#7c4dff"), 2.0))
        p.drawRoundedRect(QRectF(4, 4, self.width() - 8, self.height() - 8), 8, 8)
        key_cols = ("#ff5252", "#ffab40", "#ffd740", "#69f0ae", "#40c4ff", "#7c4dff", "#ea80fc", "#ff4081")
        kw = (self.width() - 18.0) / 8.0
        for i in range(8):
            lit = i == self.active_key and now < self.active_until
            col = QColor(key_cols[i]) if lit else QColor("#f5f7fa")
            p.setBrush(col)
            p.setPen(QPen(QColor("#263238"), 1.0))
            p.drawRoundedRect(QRectF(9 + i * kw, 12, kw - 2, 34), 3, 3)
            if i in (0, 1, 3, 4, 5):
                p.setBrush(QColor("#111622"))
                p.drawRect(QRectF(9 + (i + 0.68) * kw, 12, kw * 0.56, 20))
        p.end()


class DrumKitWidget(_BaseToyWidget):
    beat_hit = Signal()

    def __init__(self, x: float = 340.0, y: float = 390.0):
        self.pulse_until = 0.0
        super().__init__("drum_kit", 96, 74, x, y)

    def hit(self):
        now = time.monotonic()
        self.pulse_until = now + 0.35
        self.last_interaction = now
        self.beat_hit.emit()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if self.isVisible() and now < self.pulse_until:
            self.update()

    def on_user_click(self):
        self.hit()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.hit()
        return {
            "sfx": "",
            "particles": "notes",
            "anim": "wiggle_excite",
            "dance_s": 2.4,
            "say": "Tumdum-tsss! Solo na Bateria Pocket!",
            "icon": "🥁",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        sc = 1.08 if now < self.pulse_until else 1.0
        p.translate(self.width() / 2.0, self.height() / 2.0)
        p.scale(sc, sc)
        p.setPen(QPen(QColor("#b0bec5"), 2.0))
        p.drawLine(QPointF(-30, -18), QPointF(-30, 26))
        p.drawLine(QPointF(30, -18), QPointF(30, 26))
        p.setBrush(QColor("#ffd54f"))
        p.setPen(QPen(QColor("#f57f17"), 1.6))
        p.drawEllipse(QPointF(-30, -18), 14.0, 4.5)
        p.drawEllipse(QPointF(30, -18), 14.0, 4.5)
        p.setBrush(QColor("#e53935"))
        p.setPen(QPen(QColor("#ffffff"), 2.2))
        p.drawEllipse(QPointF(0, 10), 21.0, 21.0)
        p.setBrush(QColor("#fff8e1"))
        p.drawEllipse(QPointF(0, 10), 15.0, 15.0)
        p.setBrush(QColor("#42a5f5"))
        p.drawRoundedRect(QRectF(-26, -6, 18, 12), 4, 4)
        p.drawRoundedRect(QRectF(8, -6, 18, 12), 4, 4)
        p.end()


class DJTurntableWidget(_BaseToyWidget):
    scratched = Signal()

    def __init__(self, x: float = 340.0, y: float = 390.0):
        self.spin = 0.0
        self.scratch_until = 0.0
        super().__init__("dj_turntable", 104, 68, x, y)

    def scratch(self):
        now = time.monotonic()
        self.scratch_until = now + 0.9
        self.last_interaction = now
        self.scratched.emit()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        spd = -14.0 if now < self.scratch_until else 4.5
        self.spin += dt * spd
        self.update()

    def on_user_click(self):
        self.scratch()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.scratch()
        return {
            "sfx": "",
            "particles": "notes",
            "anim": "celebrate",
            "dance_s": 3.4,
            "say": "Wicka-wicka! Drop exclusivo na Pick-up DJ!",
            "icon": "🎧",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.setBrush(QColor("#161b2a"))
        p.setPen(QPen(QColor("#00e5ff"), 2.0))
        p.drawRoundedRect(QRectF(4, 6, 96, 56), 10, 10)
        p.save()
        p.translate(38, 34)
        p.rotate(math.degrees(self.spin))
        p.setBrush(QColor("#11131a"))
        p.setPen(QPen(QColor("#455a64"), 1.2))
        p.drawEllipse(QPointF(0, 0), 22.0, 22.0)
        p.setBrush(QColor("#ff4081" if now < self.scratch_until else "#00e5ff"))
        p.drawEllipse(QPointF(0, 0), 7.5, 7.5)
        p.setPen(QPen(QColor("#ffffff"), 1.6))
        p.drawLine(QPointF(0, 0), QPointF(16, 0))
        p.restore()
        p.setPen(QPen(QColor("#cfd8dc"), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(80, 18), QPointF(58, 36))
        for i in range(4):
            h = 8 + abs(math.sin(now * 9.0 + i * 1.1)) * 18
            p.setBrush(QColor("#69f0ae" if i < 2 else "#ffd740"))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(72 + i * 6, 54 - h, 4, h))
        p.end()


class ConfettiCannonWidget(_BaseToyWidget):
    fired = Signal()

    def __init__(self, x: float = 340.0, y: float = 380.0):
        self.pieces: list[dict] = []
        self.recoil_until = 0.0
        super().__init__("confetti_cannon", 160, 150, x, y)

    def fire(self):
        now = time.monotonic()
        self.recoil_until = now + 0.35
        self.last_interaction = now
        cols = ("#ff5252", "#ffd740", "#69f0ae", "#40c4ff", "#ea80fc", "#ffab40")
        for _ in range(24):
            ang = random.uniform(-2.2, -0.9)
            spd = random.uniform(90.0, 220.0)
            self.pieces.append({
                "x": 80.0,
                "y": 110.0,
                "vx": math.cos(ang) * spd,
                "vy": math.sin(ang) * spd,
                "col": random.choice(cols),
                "life": random.uniform(0.9, 1.8),
            })
        self.pieces = self.pieces[-48:]
        self.fired.emit()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        if self.pieces:
            alive = []
            for c in self.pieces:
                c["vy"] += 260.0 * dt
                c["x"] += c["vx"] * dt
                c["y"] += c["vy"] * dt
                c["life"] -= dt
                if c["life"] > 0.0:
                    alive.append(c)
            self.pieces = alive
            self.update()
        elif now < self.recoil_until:
            self.update()

    def on_user_click(self):
        self.fire()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.fire()
        return {
            "sfx": "",
            "particles": "",
            "anim": "celebrate",
            "say": "KABUM DE CONFETE! Festa instantânea na tela!",
            "icon": "🎉",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        dy = 5.0 if now < self.recoil_until else 0.0
        for c in self.pieces:
            p.setBrush(QColor(c["col"]))
            p.setPen(Qt.NoPen)
            p.drawRect(QRectF(c["x"], c["y"], 6, 4))
        p.save()
        p.translate(80, 122 + dy)
        p.rotate(-32)
        p.setBrush(QColor("#ff4081"))
        p.setPen(QPen(QColor("#ffd740"), 2.0))
        p.drawPolygon(QPolygonF([QPointF(-10, 14), QPointF(10, 14), QPointF(16, -22), QPointF(-16, -22)]))
        p.restore()
        p.end()


class KaraokeMicWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 380.0):
        self.sing_until = 0.0
        super().__init__("karaoke_mic", 68, 96, x, y)

    def sing(self):
        self.sing_until = time.monotonic() + 3.0
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if self.isVisible() and now < self.sing_until:
            self.update()

    def on_user_click(self):
        self.sing()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.sing()
        return {
            "sfx": "chime",
            "particles": "notes",
            "anim": "celebrate",
            "dance_s": 3.0,
            "say": "Lá-lá-lá! Show de Karaokê ao vivo no seu desktop!",
            "icon": "🎤",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        cx = self.width() / 2.0
        if now < self.sing_until:
            for r_i in range(3):
                rad = 14 + ((now * 36 + r_i * 12) % 28)
                c = QColor("#ea80fc")
                c.setAlpha(max(20, int(180 - rad * 5)))
                p.setPen(QPen(c, 2.0))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QPointF(cx, 24), rad, rad)
        p.setPen(QPen(QColor("#90a4ae"), 3.2))
        p.drawLine(QPointF(cx, 38), QPointF(cx, 84))
        p.drawLine(QPointF(cx - 16, 84), QPointF(cx + 16, 84))
        p.setBrush(QColor("#b0bec5"))
        p.setPen(QPen(QColor("#00e5ff"), 1.8))
        p.drawEllipse(QPointF(cx, 24), 12.0, 14.0)
        p.setPen(QPen(QColor("#37474f"), 1.2))
        p.drawLine(QPointF(cx - 11, 24), QPointF(cx + 11, 24))
        p.end()


class MagicWandWidget(_BaseToyWidget):
    def __init__(self, x: float = 330.0, y: float = 290.0):
        self.sparkle_until = 0.0
        self.phase = 0.0
        super().__init__("magic_wand", 82, 82, x, y)

    def cast(self):
        self.sparkle_until = time.monotonic() + 2.2
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        self.phase += dt * 3.0
        self.update()

    def on_user_click(self):
        self.cast()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.cast()
        return {
            "sfx": "wand",
            "particles": "stars",
            "anim": "celebrate",
            "jump_vx": 0.0,
            "jump_vy": -420.0,
            "jump_omega": 360.0,
            "say": "Abracadabra! Chuva mágica de estrelas!",
            "icon": "🪄",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        bob = math.sin(self.phase) * 4.0
        p.translate(self.width() / 2.0, self.height() / 2.0 + bob)
        p.rotate(-35 + math.sin(self.phase * 1.5) * 10.0)
        p.setPen(QPen(QColor("#7c4dff"), 5.5, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(-22, 22), QPointF(10, -10))
        star = QPolygonF()
        for i in range(10):
            r = 14.0 if i % 2 == 0 else 6.0
            a = i * math.pi / 5.0 - math.pi / 2.0
            star.append(QPointF(14 + math.cos(a) * r, -14 + math.sin(a) * r))
        p.setBrush(QColor("#ffd740"))
        p.setPen(QPen(QColor("#ffffff"), 1.5))
        p.drawPolygon(star)
        if now < self.sparkle_until:
            for i in range(6):
                a = now * 5.0 + i * 1.05
                p.setBrush(QColor("#00e5ff" if i % 2 == 0 else "#ff80ab"))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(14 + math.cos(a) * 22, -14 + math.sin(a) * 22), 3.0, 3.0)
        p.end()


class SnowGlobeWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 390.0):
        self.flakes: list[dict] = []
        self.swirl_until = 0.0
        super().__init__("snow_globe", 76, 82, x, y)
        self._init_flakes()

    def _init_flakes(self):
        self.flakes = [
            {"x": random.uniform(16, 60), "y": random.uniform(16, 52), "vy": random.uniform(12, 28), "ph": random.uniform(0, 6.28)}
            for _ in range(18)
        ]

    def shake(self):
        self.swirl_until = time.monotonic() + 3.2
        self.last_interaction = time.monotonic()
        self._init_flakes()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        fast = 2.6 if now < self.swirl_until else 0.65
        for f in self.flakes:
            f["y"] += f["vy"] * dt * fast
            f["x"] += math.sin(now * 3.5 + f["ph"]) * 18.0 * dt * fast
            if f["y"] > 54.0:
                f["y"] = 14.0
                f["x"] = random.uniform(18, 58)
        self.update()

    def on_user_click(self):
        self.shake()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.shake()
        return {
            "sfx": "chime",
            "particles": "stars",
            "anim": "curious_tilt",
            "say": "Nevasca encantada dentro do Globo de Neve!",
            "icon": "❄️",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        grad = QRadialGradient(QPointF(30, 26), 34)
        grad.setColorAt(0.0, QColor(180, 240, 255, 220))
        grad.setColorAt(1.0, QColor(30, 75, 130, 235))
        p.setBrush(grad)
        p.setPen(QPen(QColor("#e1f5fe"), 2.0))
        p.drawEllipse(QPointF(38, 36), 28.0, 28.0)
        p.setBrush(QColor("#2e7d32"))
        p.setPen(Qt.NoPen)
        p.drawPolygon(QPolygonF([QPointF(38, 28), QPointF(28, 52), QPointF(48, 52)]))
        p.setBrush(QColor("#ffffff"))
        for f in self.flakes:
            if math.hypot(f["x"] - 38.0, f["y"] - 36.0) <= 24.0:
                p.drawEllipse(QPointF(f["x"], f["y"]), 2.0, 2.0)
        p.setBrush(QColor("#6d4c41"))
        p.setPen(QPen(QColor("#d7ccc8"), 1.4))
        p.drawRoundedRect(QRectF(16, 60, 44, 16), 5, 5)
        p.end()


class PrismLampWidget(_BaseToyWidget):
    PALETTES = (
        ("#ff4081", "#7c4dff"),
        ("#00e5ff", "#69f0ae"),
        ("#ffd740", "#ff6e40"),
        ("#ea80fc", "#40c4ff"),
    )

    def __init__(self, x: float = 340.0, y: float = 380.0):
        self.pal_idx = 0
        super().__init__("prism_lamp", 56, 94, x, y)

    def cycle_palette(self):
        self.pal_idx = (self.pal_idx + 1) % len(self.PALETTES)
        self.last_interaction = time.monotonic()
        self.update()

    def on_user_click(self):
        self.cycle_palette()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.cycle_palette()
        return {
            "sfx": "chime",
            "particles": "hearts",
            "anim": "purr_glow",
            "relieve_sad": 0.12,
            "say": "Que vibe relaxante nessa Lâmpada de Lava Neon...",
            "icon": "🫧",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        c1, c2 = self.PALETTES[self.pal_idx]
        p.setBrush(QColor("#263238"))
        p.setPen(QPen(QColor("#90a4ae"), 1.5))
        p.drawPolygon(QPolygonF([QPointF(14, 88), QPointF(42, 88), QPointF(36, 72), QPointF(20, 72)]))
        p.drawRoundedRect(QRectF(20, 6, 16, 8), 3, 3)
        glass = QPainterPath()
        glass.moveTo(20, 14)
        glass.lineTo(36, 14)
        glass.lineTo(42, 62)
        glass.lineTo(36, 72)
        glass.lineTo(20, 72)
        glass.lineTo(14, 62)
        glass.closeSubpath()
        bg = QLinearGradient(QPointF(0, 14), QPointF(0, 72))
        bg.setColorAt(0.0, QColor(c2).darker(210))
        bg.setColorAt(1.0, QColor(c1).darker(200))
        p.setBrush(bg)
        p.setPen(QPen(QColor(c1), 1.6))
        p.drawPath(glass)
        p.setPen(Qt.NoPen)
        for i in range(4):
            by = 43.0 + math.sin(now * (1.2 + i * 0.35) + i * 1.6) * 20.0
            bx = 28.0 + math.cos(now * 1.1 + i * 2.1) * 6.0
            p.setBrush(QColor(c1 if i % 2 == 0 else c2))
            p.drawEllipse(QPointF(bx, by), 5.5 + (i % 2) * 2.0, 5.5 + (i % 2) * 2.0)
        p.end()


class ButterflyJarWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 330.0):
        self.flies = [
            {"ph": i * 1.05, "r": 28.0 + (i % 3) * 18.0, "col": c}
            for i, c in enumerate(("#ff80ab", "#80d8ff", "#ffd740", "#b9f6ca", "#ea80fc", "#ffab40"))
        ]
        self.burst_until = 0.0
        super().__init__("butterfly_jar", 164, 154, x, y)

    def release_burst(self):
        self.burst_until = time.monotonic() + 3.0
        self.last_interaction = time.monotonic()
        self.update()

    def on_user_click(self):
        self.release_burst()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.release_burst()
        return {
            "sfx": "wand",
            "particles": "stars",
            "anim": "joy_bounce",
            "jump_vx": 0.0,
            "jump_vy": -300.0,
            "say": "Borboletas luminosas voando pela tela!",
            "icon": "🦋",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.setBrush(QColor(180, 235, 255, 55))
        p.setPen(QPen(QColor("#80deea"), 2.0))
        p.drawRoundedRect(QRectF(62, 92, 40, 52), 10, 10)
        p.setBrush(QColor("#8d6e63"))
        p.drawRoundedRect(QRectF(66, 84, 32, 9), 3, 3)
        spd = 2.6 if now < self.burst_until else 1.4
        for f in self.flies:
            a = now * spd + f["ph"]
            fx = 82.0 + math.cos(a) * f["r"]
            fy = 56.0 + math.sin(a * 1.4) * (f["r"] * 0.58)
            wing = 4.0 + abs(math.sin(now * 16.0 + f["ph"])) * 5.0
            p.setBrush(QColor(f["col"]))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(fx - wing * 0.55, fy), wing, 5.0)
            p.drawEllipse(QPointF(fx + wing * 0.55, fy), wing, 5.0)
        p.end()


class MiniRocketWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 390.0):
        self.vy = 0.0
        self.flying = False
        self.descending = False
        super().__init__("mini_rocket", 56, 86, x, y)

    def launch(self):
        self.flying = True
        self.descending = False
        self.vy = -520.0
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        _l, t, _r, b = bounds
        floor_y = b - 44.0
        if not self._dragging:
            if self.flying:
                self.y_pos += self.vy * dt
                if self.y_pos <= t + 54.0:
                    self.flying = False
                    self.descending = True
                    self.vy = 110.0
                self.place()
            elif self.descending:
                self.y_pos += self.vy * dt
                self.x_pos += math.sin(now * 4.0) * 28.0 * dt
                if self.y_pos >= floor_y:
                    self.y_pos = floor_y
                    self.descending = False
                    self.vy = 0.0
                self.place()
        if self.flying or self.descending:
            self.update()

    def on_user_click(self):
        self.launch()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.launch()
        return {
            "sfx": "rocket",
            "particles": "flame",
            "anim": "celebrate",
            "say": "3, 2, 1... DECOLAR! Foguetinho em órbita!",
            "icon": "🚀",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2.0
        if self.descending:
            p.setBrush(QColor("#ff80ab"))
            p.setPen(QPen(QColor("#ffffff"), 1.4))
            p.drawPie(QRectF(cx - 18, 2, 36, 26), 0, 180 * 16)
            p.drawLine(QPointF(cx - 14, 15), QPointF(cx, 28))
            p.drawLine(QPointF(cx + 14, 15), QPointF(cx, 28))
        p.setBrush(QColor("#eceff1"))
        p.setPen(QPen(QColor("#37474f"), 1.6))
        body = QPainterPath()
        body.moveTo(cx, 18)
        body.quadTo(cx + 14, 34, cx + 11, 62)
        body.lineTo(cx - 11, 62)
        body.quadTo(cx - 14, 34, cx, 18)
        p.drawPath(body)
        p.setBrush(QColor("#ff5252"))
        p.drawPolygon(QPolygonF([QPointF(cx - 11, 50), QPointF(cx - 20, 64), QPointF(cx - 10, 62)]))
        p.drawPolygon(QPolygonF([QPointF(cx + 11, 50), QPointF(cx + 20, 64), QPointF(cx + 10, 62)]))
        p.setBrush(QColor("#00e5ff"))
        p.drawEllipse(QPointF(cx, 40), 5.5, 5.5)
        if self.flying:
            p.setBrush(QColor("#ff9800"))
            p.setPen(Qt.NoPen)
            p.drawPolygon(QPolygonF([QPointF(cx - 8, 63), QPointF(cx + 8, 63), QPointF(cx, 82)]))
        p.end()


class CrystalBallWidget(_BaseToyWidget):
    prophesied = Signal(str)

    def __init__(self, x: float = 340.0, y: float = 390.0):
        self.glow_until = 0.0
        self.last_fortune = CRYSTAL_FORTUNES[0]
        super().__init__("crystal_ball", 74, 80, x, y)

    def consult(self) -> str:
        self.glow_until = time.monotonic() + 2.8
        self.last_interaction = time.monotonic()
        self.last_fortune = random.choice(CRYSTAL_FORTUNES)
        self.prophesied.emit(self.last_fortune)
        self.update()
        return self.last_fortune

    def on_user_click(self):
        self.consult()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.consult()
        return {
            "sfx": "wand",
            "particles": "portal",
            "anim": "curious_tilt",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        hot = now < self.glow_until
        grad = QRadialGradient(QPointF(30, 26), 34)
        grad.setColorAt(0.0, QColor("#e1bee7" if hot else "#b388ff"))
        grad.setColorAt(0.55, QColor("#7c4dff"))
        grad.setColorAt(1.0, QColor("#311b92"))
        p.setBrush(grad)
        p.setPen(QPen(QColor("#00e5ff" if hot else "#ce93d8"), 2.2))
        p.drawEllipse(QPointF(37, 34), 26.0, 26.0)
        p.setBrush(QColor(255, 255, 255, 130))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(37 + math.cos(now * 2.5) * 7, 34 + math.sin(now * 2.5) * 6), 8.0, 5.0)
        p.setBrush(QColor("#ffb300"))
        p.setPen(QPen(QColor("#ffe082"), 1.5))
        p.drawRoundedRect(QRectF(17, 58, 40, 14), 5, 5)
        p.end()


class FidgetSpinnerWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 360.0):
        self.angle = 0.0
        self.omega = 180.0
        super().__init__("fidget_spinner", 66, 66, x, y)

    def flick(self):
        self.omega = min(2200.0, self.omega + random.uniform(750.0, 1150.0))
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        if abs(self.omega) > 5.0:
            self.angle = (self.angle + self.omega * dt) % 360.0
            self.omega *= max(0.0, 1.0 - dt * 0.45)
            self.update()

    def on_user_click(self):
        self.flick()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.flick()
        return {
            "sfx": "spin",
            "particles": "sparks",
            "anim": "wiggle_excite",
            "say": f"Fidget Spinner em {int(self.omega)} RPM!!",
            "icon": "🌀",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2.0, self.height() / 2.0)
        p.rotate(self.angle)
        cols = ("#00e5ff", "#ff4081", "#69f0ae")
        for i in range(3):
            p.save()
            p.rotate(i * 120.0)
            p.setBrush(QColor(cols[i]))
            p.setPen(QPen(QColor("#ffffff"), 1.4))
            p.drawRoundedRect(QRectF(-5, -22, 10, 22), 5, 5)
            p.drawEllipse(QPointF(0, -19), 9.0, 9.0)
            p.setBrush(QColor("#1a1f2e"))
            p.drawEllipse(QPointF(0, -19), 4.0, 4.0)
            p.restore()
        p.setBrush(QColor("#ffd740"))
        p.setPen(QPen(QColor("#ffffff"), 1.5))
        p.drawEllipse(QPointF(0, 0), 8.0, 8.0)
        p.end()


class YoYoWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 280.0):
        self.phase = 0.0
        self.active_until = 0.0
        super().__init__("yo_yo", 56, 128, x, y)

    def drop(self):
        self.active_until = time.monotonic() + 3.2
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        spd = 5.2 if now < self.active_until else 1.8
        self.phase += dt * spd
        self.update()

    def on_user_click(self):
        self.drop()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.drop()
        return {
            "sfx": "spin",
            "particles": "stars",
            "anim": "joy_bounce",
            "say": "Manobra dorminhoco perfeita no Ioiô Luminoso!",
            "icon": "🪀",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2.0
        y_ball = 34.0 + (0.5 - 0.5 * math.cos(self.phase)) * 68.0
        p.setPen(QPen(QColor("#eceff1"), 2.0))
        p.drawLine(QPointF(cx, 6.0), QPointF(cx, y_ball))
        p.translate(cx, y_ball)
        p.rotate(self.phase * 140.0)
        p.setBrush(QColor("#ff4081"))
        p.setPen(QPen(QColor("#00e5ff"), 2.2))
        p.drawEllipse(QPointF(0, 0), 16.0, 16.0)
        p.setBrush(QColor("#ffd740"))
        p.drawEllipse(QPointF(0, 0), 6.0, 6.0)
        p.drawLine(QPointF(-10, 0), QPointF(10, 0))
        p.end()


class MiniDroneWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 210.0):
        self.tx = float(x)
        self.ty = float(y)
        self.next_retarget = 0.0
        self.flash_until = 0.0
        super().__init__("mini_drone", 86, 52, x, y)

    def spawn_at(self, x: float, y: float):
        self.tx, self.ty = float(x), float(y)
        self.next_retarget = 0.0
        super().spawn_at(x, y)

    def snap_photo(self):
        self.flash_until = time.monotonic() + 0.35
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        l, t, r, b = bounds
        if not self._dragging:
            if now >= self.next_retarget:
                self.tx = random.uniform(l + 70.0, max(l + 80.0, r - 70.0))
                self.ty = random.uniform(t + 70.0, max(t + 90.0, b - 180.0))
                self.next_retarget = now + random.uniform(2.0, 3.8)
            dx = self.tx - self.x_pos
            dy = self.ty - self.y_pos
            d = math.hypot(dx, dy)
            if d > 4.0:
                spd = min(220.0, max(70.0, d * 1.5))
                self.x_pos += (dx / d) * spd * dt
                self.y_pos += (dy / d) * spd * dt + math.sin(now * 6.0) * 18.0 * dt
            self.place()
        self.update()

    def on_user_click(self):
        self.snap_photo()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.snap_photo()
        return {
            "sfx": "pickup",
            "particles": "stars",
            "anim": "wave_hello",
            "jump_vx": 0.0,
            "jump_vy": -320.0,
            "say": "Xis! O Mini Drone tirou uma foto aérea nossa!",
            "icon": "🛸",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        cx, cy = self.width() / 2.0, self.height() / 2.0
        if now < self.flash_until:
            p.setBrush(QColor(255, 255, 255, 210))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx, cy + 8), 22.0, 22.0)
        p.setPen(QPen(QColor("#90a4ae"), 3.0))
        p.drawLine(QPointF(14, cy), QPointF(72, cy))
        for rx in (14.0, 72.0):
            w = 8.0 + abs(math.sin(now * 32.0)) * 8.0
            p.setPen(QPen(QColor("#00e5ff"), 2.4))
            p.drawLine(QPointF(rx - w, cy - 8), QPointF(rx + w, cy - 8))
            p.drawLine(QPointF(rx, cy), QPointF(rx, cy - 8))
        p.setBrush(QColor("#263238"))
        p.setPen(QPen(QColor("#69f0ae"), 1.8))
        p.drawRoundedRect(QRectF(cx - 16, cy - 7, 32, 14), 6, 6)
        p.setBrush(QColor("#00e5ff" if int(now * 6) % 2 == 0 else "#69f0ae"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), 3.8, 3.8)
        p.end()


class PlushieWidget(_BaseToyWidget):
    hugged = Signal()

    def __init__(self, x: float = 310.0, y: float = 390.0):
        self.body = Body(x, y, 22, 22)
        self.squish_until = 0.0
        super().__init__("plushie", 62, 62, x, y)

    def move_to(self, x: float, y: float):
        self.body.x, self.body.y = float(x), float(y)
        self.body.vx = self.body.vy = 0.0
        super().move_to(x, y)

    def anchor_xy(self) -> tuple[float, float]:
        return (self.body.x, self.body.y)

    def spawn_at(self, x: float, y: float):
        self.body.x, self.body.y = float(x), float(y)
        self.body.vx = random.uniform(-60.0, 60.0)
        self.body.vy = -170.0
        self.body.grounded = False
        super().spawn_at(x, y)

    def hug(self):
        now = time.monotonic()
        self.squish_until = now + 0.45
        self.body.vy = min(self.body.vy, -180.0)
        self.body.grounded = False
        self.last_interaction = now
        self.hugged.emit()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        if not self._dragging:
            self.body.step(dt, bounds, [], screens=screens, allow_step_jump=False)
            self.x_pos, self.y_pos = self.body.x, self.body.y
            self.place()
        if now < self.squish_until:
            self.update()

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if self._dragging:
            self.body.x, self.body.y = self.x_pos, self.y_pos

    def on_user_click(self):
        self.hug()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.hug()
        return {
            "sfx": "",
            "particles": "",
            "anim": "purr_glow",
            "say": "Aww! Que pelúcia macia e quentinha!",
            "icon": "🧸",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        sq = now < self.squish_until
        p.translate(self.width() / 2.0, self.height() / 2.0 + (3.0 if sq else 0.0))
        if sq:
            p.scale(1.16, 0.85)
        p.setBrush(QColor("#f48fb1"))
        p.setPen(QPen(QColor("#ad1457"), 1.6))
        p.drawEllipse(QPointF(-14, -18), 7.5, 7.5)
        p.drawEllipse(QPointF(14, -18), 7.5, 7.5)
        p.drawEllipse(QPointF(0, -6), 17.0, 15.0)
        p.drawEllipse(QPointF(0, 12), 16.0, 13.0)
        p.setBrush(QColor("#fce4ec"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(0, -2), 8.5, 6.0)
        p.drawEllipse(QPointF(0, 13), 9.0, 7.0)
        p.setBrush(QColor("#263238"))
        p.drawEllipse(QPointF(-6, -9), 2.3, 2.3)
        p.drawEllipse(QPointF(6, -9), 2.3, 2.3)
        p.drawEllipse(QPointF(0, -4), 2.6, 2.0)
        p.end()


class PizzaBoxWidget(_BaseToyWidget):
    slice_eaten = Signal()

    def __init__(self, x: float = 320.0, y: float = 395.0):
        self.opened_until = 0.0
        super().__init__("pizza_box", 82, 66, x, y)

    def open_box(self):
        now = time.monotonic()
        self.opened_until = now + 4.5
        self.last_interaction = now
        self.slice_eaten.emit()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if self.isVisible() and now < self.opened_until:
            self.update()

    def on_user_click(self):
        self.open_box()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.open_box()
        return {
            "sfx": "",
            "particles": "",
            "anim": "joy_bounce",
            "say": "Nhac! Fatia de pizza quentinha saindo fumaça!",
            "icon": "🍕",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        opened = now < self.opened_until
        p.setBrush(QColor("#efebe9"))
        p.setPen(QPen(QColor("#d84315"), 2.0))
        p.drawRoundedRect(QRectF(8, 22, 66, 36), 6, 6)
        if opened:
            p.setBrush(QColor("#ffd54f"))
            p.setPen(QPen(QColor("#c66900"), 1.6))
            p.drawEllipse(QPointF(41, 40), 17.0, 13.0)
            p.setBrush(QColor("#e53935"))
            p.setPen(Qt.NoPen)
            for px, py in ((35, 36), (46, 38), (40, 46), (48, 44)):
                p.drawEllipse(QPointF(px, py), 3.0, 3.0)
            p.setPen(QPen(QColor(255, 255, 255, 160), 1.8))
            for sx in (32, 42, 52):
                w = math.sin(now * 5.0 + sx) * 3.0
                p.drawLine(QPointF(sx, 20), QPointF(sx + w, 8))
        else:
            p.setBrush(QColor("#ff7043"))
            p.drawRoundedRect(QRectF(8, 18, 66, 12), 4, 4)
            p.setPen(QColor("#d84315"))
            p.setFont(QFont("Segoe UI", 8, QFont.Bold))
            p.drawText(QRectF(10, 34, 62, 18), Qt.AlignCenter, "PIZZA")
        p.end()


class MiniArcadeWidget(_BaseToyWidget):
    def __init__(self, x: float = 350.0, y: float = 380.0):
        self.high_score = 100
        self.playing_until = 0.0
        super().__init__("mini_arcade", 72, 92, x, y)

    def play_round(self):
        now = time.monotonic()
        self.playing_until = now + 3.2
        self.high_score += random.choice([50, 100, 150, 250])
        self.last_interaction = now
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if self.isVisible():
            self.update()

    def on_user_click(self):
        self.play_round()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.play_round()
        return {
            "sfx": "arcade_beep",
            "particles": "stars",
            "anim": "celebrate",
            "say": f"NOVO RECORDE no Fliperama Mini: {self.high_score} pts!",
            "icon": "🕹️",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        now = time.monotonic()
        p.setBrush(QColor("#283593"))
        p.setPen(QPen(QColor("#00e5ff"), 2.0))
        p.drawRoundedRect(QRectF(10, 8, 52, 78), 7, 7)
        p.setBrush(QColor("#0a0f18"))
        p.drawRoundedRect(QRectF(16, 20, 40, 28), 4, 4)
        bx = 22 + ((now * 34) % 28)
        by = 28 + abs(math.sin(now * 5.0)) * 12
        p.setBrush(QColor("#69f0ae" if now < self.playing_until else "#ffd740"))
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(bx, by, 5, 5))
        p.setBrush(QColor("#ff4081"))
        p.drawRect(QRectF(26, 42, 16, 3))
        p.setBrush(QColor("#ff5252"))
        p.drawEllipse(QPointF(26, 60), 4.0, 4.0)
        p.setBrush(QColor("#ffd740"))
        p.drawEllipse(QPointF(44, 60), 3.2, 3.2)
        p.setBrush(QColor("#69f0ae"))
        p.drawEllipse(QPointF(51, 57), 3.2, 3.2)
        p.setPen(QColor("#ffd740"))
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        p.drawText(QRectF(12, 68, 48, 14), Qt.AlignCenter, f"{self.high_score}")
        p.end()


class PinwheelWidget(_BaseToyWidget):
    def __init__(self, x: float = 340.0, y: float = 380.0):
        self.angle = 0.0
        self.omega = 120.0
        super().__init__("pinwheel", 68, 92, x, y)

    def blow(self):
        self.omega = min(1400.0, self.omega + random.uniform(480.0, 820.0))
        self.last_interaction = time.monotonic()
        self.update()

    def step(self, dt: float, now: float, bounds: tuple[float, float, float, float], screens=None, pet_xy=None):
        if not self.isVisible():
            return
        self.angle = (self.angle + self.omega * dt) % 360.0
        self.omega = max(55.0, self.omega * (1.0 - dt * 0.55))
        self.update()

    def on_user_click(self):
        self.blow()
        super().on_user_click()

    def interact_pet(self, pet_x: float, pet_y: float) -> dict:
        self.blow()
        return {
            "sfx": "swish",
            "particles": "stars",
            "anim": "joy_bounce",
            "say": "Fuuuu! O Cata-Vento Arco-Íris entrou em modo turbo!",
            "icon": "🎡",
        }

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cx = self.width() / 2.0
        p.setPen(QPen(QColor("#8d6e63"), 4.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx, 36), QPointF(cx, 86))
        p.translate(cx, 34)
        p.rotate(self.angle)
        cols = ("#ff5252", "#ffab40", "#ffd740", "#69f0ae", "#40c4ff", "#ea80fc")
        for i, col in enumerate(cols):
            p.save()
            p.rotate(i * 60.0)
            p.setBrush(QColor(col))
            p.setPen(QPen(QColor("#ffffff"), 1.0))
            p.drawPolygon(QPolygonF([QPointF(0, 0), QPointF(10, -24), QPointF(22, -10)]))
            p.restore()
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(0, 0), 4.5, 4.5)
        p.end()


_TOY_SPECS: dict[str, tuple[type, float, float, bool]] = {
    "laser": (LaserDotWidget, 200.0, -90.0, False),
    "music_box": (MusicBoxWidget, 280.0, -42.0, False),
    "treat": (TreatWidget, 220.0, -60.0, False),
    "yarn_ball": (YarnBallWidget, 250.0, -70.0, False),
    "bubble_wand": (BubbleWandWidget, 320.0, -150.0, False),
    "paper_plane": (PaperPlaneWidget, 300.0, 160.0, True),
    "rubber_duck": (RubberDuckWidget, 260.0, -58.0, False),
    "disco_ball": (DiscoBallWidget, 360.0, 95.0, True),
    "sketchpad": (SketchpadWidget, 340.0, -130.0, False),
    "trampoline": (TrampolineWidget, 310.0, -24.0, False),
    "magic_dice": (MagicDiceWidget, 290.0, -70.0, False),
    "skateboard": (SkateboardWidget, 270.0, -18.0, False),
    "frisbee": (FrisbeeWidget, 310.0, 180.0, True),
    "beach_ball": (BeachBallWidget, 290.0, -95.0, False),
    "boomerang": (BoomerangWidget, 350.0, 190.0, True),
    "pogo_stick": (PogoStickWidget, 300.0, -40.0, False),
    "basketball": (BasketballHoopWidget, 370.0, -140.0, False),
    "rc_car": (RCCarWidget, 260.0, -22.0, False),
    "punching_bag": (PunchingBagWidget, 330.0, -48.0, False),
    "mini_piano": (MiniPianoWidget, 320.0, -34.0, False),
    "drum_kit": (DrumKitWidget, 340.0, -42.0, False),
    "dj_turntable": (DJTurntableWidget, 360.0, -40.0, False),
    "confetti_cannon": (ConfettiCannonWidget, 350.0, -74.0, False),
    "karaoke_mic": (KaraokeMicWidget, 320.0, -50.0, False),
    "magic_wand": (MagicWandWidget, 330.0, -135.0, False),
    "snow_globe": (SnowGlobeWidget, 310.0, -44.0, False),
    "prism_lamp": (PrismLampWidget, 350.0, -50.0, False),
    "butterfly_jar": (ButterflyJarWidget, 330.0, -110.0, False),
    "mini_rocket": (MiniRocketWidget, 300.0, -44.0, False),
    "crystal_ball": (CrystalBallWidget, 320.0, -44.0, False),
    "fidget_spinner": (FidgetSpinnerWidget, 300.0, -90.0, False),
    "yo_yo": (YoYoWidget, 340.0, -120.0, False),
    "mini_drone": (MiniDroneWidget, 330.0, 150.0, True),
    "plushie": (PlushieWidget, 280.0, -40.0, False),
    "pizza_box": (PizzaBoxWidget, 310.0, -38.0, False),
    "mini_arcade": (MiniArcadeWidget, 360.0, -48.0, False),
    "pinwheel": (PinwheelWidget, 340.0, -48.0, False),
}


def create_single_toy_widget(toy_id: str, left: float, top: float, bottom: float) -> QWidget | None:
    spec = _TOY_SPECS.get(toy_id)
    if spec is None:
        return None
    cls, dx, dy, from_top = spec
    return cls(left + dx, (top + dy) if from_top else (bottom + dy))


def create_all_toy_widgets(left: float, top: float, bottom: float) -> dict[str, QWidget]:
    out: dict[str, QWidget] = {}
    for tid in _TOY_SPECS:
        w = create_single_toy_widget(tid, left, top, bottom)
        if w is not None:
            out[tid] = w
    return out
