"""Welcome screen for Infinite Life Studio."""

import random

from core.enginev2 import InfiniteLifeEngine
from PySide6.QtCore import Qt, QTimer, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QRegularExpressionValidator
from PySide6.QtSvg import QSvgRenderer
from pathlib import Path
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QSizePolicy,
    QVBoxLayout, QWidget,
)
from PySide6.QtCore import QRegularExpression
import secrets
import re
from ..misc.button import PrimaryButton, SecondaryButton


PINK = "#ffc0cb"
DARK = "#1a1a1a"
LOGO_PATH = Path(__file__).resolve().parents[3] / "assets" / "images" / "logo.svg"


class PatternPreview(QFrame):

    def __init__(self, sparse: bool = False, parent=None):
        super().__init__(parent)
        self.sparse = sparse
        self.engine = InfiniteLifeEngine(parallel=False)
        self.setFixedSize(260, 260)
        self.setStyleSheet(f"background: {DARK}; border: 1px solid {PINK}; border-radius: 6px;")
        self._randomize()
        if not sparse:
            self.timer = QTimer(self)
            self.timer.timeout.connect(self._step)
            self.timer.start(220)

    def _randomize(self):
        self.engine.reset()
        if self.sparse:
            self.engine.place_pattern(
                [[0, 1, 0], [0, 0, 1], [1, 1, 1]], 14, 14
            )
        else:
            for _ in range(95):
                self.engine.set_cell(random.randrange(8, 30), random.randrange(2, 30))
        self.update()

    def _step(self):
        self.engine.step()
        if not self.engine.has_living_cells() or self.engine.count_living_cells() > 250:
            self._randomize()
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)

        cell = 7
        grid_size = cell * 32
        ox = (self.width() - grid_size) // 2
        oy = (self.height() - grid_size) // 2
        painter.setPen(QPen(QColor("#303030"), 1))
        for i in range(33):
            painter.drawLine(ox + i * cell, oy, ox + i * cell, oy + 32 * cell)
            painter.drawLine(ox, oy + i * cell, ox + 32 * cell, oy + i * cell)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(PINK))
        painter.save()
        painter.setClipRect(ox, oy, grid_size, grid_size)
        for x, y in self.engine.iter_cells_in_rect((0, 0, 31, 31)):
            painter.drawRect(ox + x * cell + 1, oy + y * cell + 1, max(1, cell - 2), max(1, cell - 2))
        painter.restore()


class WelcomeBackground(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.logo_renderer = QSvgRenderer(str(LOGO_PATH))
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.logo_renderer.isValid():
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(0.05)
        view_box = self.logo_renderer.viewBoxF()
        if view_box.isEmpty():
            return
        ratio = view_box.width() / view_box.height()
        logo_height = 400
        logo_width = logo_height * ratio
        x = (self.width() - logo_width) / 2
        y = (self.height() - logo_height) / 2
        self.logo_renderer.render(painter, QRectF(x, y, logo_width, logo_height))


class WelcomeView(QWidget):
    seed_entered = Signal(object)
    editor_mode_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("welcomeView")
        self.setStyleSheet("QWidget#welcomeView { background: #1a1a1a; }")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        canvas = QWidget()
        canvas.setStyleSheet("background: transparent;")
        self.background = WelcomeBackground(canvas)
        content = QVBoxLayout(canvas)
        content.setContentsMargins(24, 0, 24, 0)
        content.setSpacing(0)
        content.addStretch(1)

        title = QLabel('What are we <span style="color:#ffc0cb">exploring</span> today ?')
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: white; font-size: 30px; font-weight: 900; background: transparent;")
        content.addWidget(title)
        content.addSpacing(40)

        cards = QHBoxLayout()
        cards.setSpacing(110)
        cards.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.seed_preview = PatternPreview()
        self.studio_preview = PatternPreview(sparse=True)
        cards.addWidget(self._make_card(seed=True))
        cards.addWidget(self._make_card(seed=False))
        content.addLayout(cards)
        content.addStretch(1)
        root.addWidget(canvas, 1)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.background.setGeometry(self.rect())
        self.background.lower()

    def _make_card(self, seed: bool):
        card = QWidget()
        card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        card.setStyleSheet("background: transparent;")

        card.setFixedWidth(360)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        preview = self.seed_preview if seed else self.studio_preview
        layout.addWidget(preview, 0, Qt.AlignmentFlag.AlignHCenter)
        controls = QHBoxLayout()
        controls.setContentsMargins(0, 0, 0, 0)
        controls.setSpacing(20)
        if seed:
            random_button = SecondaryButton(
                "Use a random seed", "fa6s.dice", self._start_random_seed
            ).create()
            random_button.setIconSize(QSize(13, 13))
            random_button.setFixedSize(170, 36)
            seed_input = QLineEdit()
            seed_input.setPlaceholderText("Enter one manually (e.g. 123)")
            seed_input.setValidator(QRegularExpressionValidator(QRegularExpression(r"\d+"), seed_input))
            seed_input.returnPressed.connect(lambda: self._start_manual_seed(seed_input))
            seed_input.setFixedSize(160, 36)
            seed_input.setStyleSheet("QLineEdit { color:#eee; background:#252525; border:1px solid #555; border-radius:5px; font-size:10px; padding:5px 8px; }")
            controls.addWidget(random_button, 0, Qt.AlignmentFlag.AlignVCenter)
            controls.addWidget(seed_input, 0, Qt.AlignmentFlag.AlignVCenter)
            controls.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            self.seed_input = seed_input
        else:
            studio_button = PrimaryButton(
                "Open Studio Mode", "fa6s.pencil", self.editor_mode_requested.emit
            ).create()
            studio_button.setIconSize(QSize(14, 14))
            studio_button.setFixedSize(220, 36)
            studio_button.setStyleSheet(studio_button.styleSheet() + " QPushButton { color:#1a1a1a; font-size:11px; padding:5px 12px; }")
            controls.addWidget(studio_button)
            controls.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        layout.addLayout(controls)
        return card

    def _start_random_seed(self):
        self.seed_entered.emit(secrets.randbits(63))

    def _start_manual_seed(self, seed_input: QLineEdit):
        seed_text = seed_input.text().strip()
        if seed_text and re.fullmatch(r"\d+", seed_text):
            self.seed_entered.emit(int(seed_text))
