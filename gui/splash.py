from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QWidget

from .fonts import application_font


BASE = Path(__file__).resolve().parents[1]
LOGO = BASE / "assets" / "images" / "logo.svg"


class SplashScreen(QWidget):
    finished = Signal()

    def __init__(self) -> None:
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setFixedSize(680, 500)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.version = None
        self.logo = QSvgRenderer(str(LOGO))
        self.progress = 0
        self.elapsed = 0
        self.tick = 0
        self._done = False

        self.timer = QTimer(self)
        self.timer.setInterval(35)
        self.timer.timeout.connect(self._advance)

    def start(self, version: str) -> None:
        self.version = version
        
        screen = self.screen().availableGeometry()
        self.move(screen.center() - self.rect().center())
        self.show()
        self.raise_()
        self.timer.start()

    def _advance(self) -> None:
        self.elapsed += self.timer.interval()
        self.tick += 1

        self.progress = min(100, round(100 * (1 - (1 - min(self.elapsed / 1850, 1)) ** 2)))
        self.update()
        if self.elapsed >= 2250 and not self._done:
            self._done = True
            self.timer.stop()
            self.finished.emit()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        
        panel = self.rect().adjusted(1, 1, -1, -1)
        painter.setPen(QPen(QColor("#35343a"), 1))
        painter.setBrush(QColor("#1e1e22"))
        painter.drawRoundedRect(panel, 18, 18)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#ffc0cb"))
        painter.drawRoundedRect(32, 32, 34, 4, 2, 2)
        painter.drawRoundedRect(72, 32, 14, 4, 2, 2)

        cell = 14
        pattern = [
            (0, 0), (1, 0), (2, 0), (2, 1), (1, 2), (2, 2),
            (3, 2), (4, 2), (4, 3), (3, 4), (4, 4), (5, 4),
        ]
        origin_x, origin_y = 318, 64
        for index, (cx, cy) in enumerate(pattern):
            phase = (self.tick + index * 3) % 22
            alpha = 105 + round(150 * abs(phase - 11) / 11)
            painter.setBrush(QColor(255, 192, 203, alpha))
            painter.drawRoundedRect(origin_x + cx * (cell + 5), origin_y + cy * (cell + 5), cell, cell, 3, 3)

        if self.logo.isValid():
            view_box = self.logo.viewBoxF()
            available = QRectF(100, 150, 480, 175)
            scale = min(available.width() / view_box.width(), available.height() / view_box.height())
            logo_width = view_box.width() * scale
            logo_height = view_box.height() * scale
            logo_rect = QRectF(
                (self.width() - logo_width) / 2,
                available.top() + (available.height() - logo_height) / 2,
                logo_width,
                logo_height,
            )
            self.logo.render(painter, logo_rect)

        painter.setPen(QColor("#eee8eb"))
        title_font = application_font(10)
        title_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(title_font)
        painter.drawText(48, 354, "INFINITE LIFE STUDIO")

        painter.setPen(QColor("#8c878d"))
        detail_font = application_font(9)
        painter.setFont(detail_font)
        stages = ("Preparing the grid", "Loading engine", "Ready to explore !")
        stage = min(self.elapsed // 700, len(stages) - 1)
        painter.drawText(48, 380, stages[stage])

        percent_font = application_font(9)
        percent_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(percent_font)
        painter.setPen(QColor("#ffc0cb"))
        painter.drawText(592, 380, f"{self.progress:02d}%")

        bar = self.rect().adjusted(48, 397, -48, -82)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#39363c"))
        painter.drawRoundedRect(bar, 3, 3)
        fill = bar.adjusted(0, 0, -bar.width() + round(bar.width() * self.progress / 100), 0)
        painter.setBrush(QColor("#ffc0cb"))
        painter.drawRoundedRect(fill, 3, 3)

        painter.setPen(QColor("#666169"))
        footer_font = application_font(8)
        painter.setFont(footer_font)

        painter.drawText(48, 458, "A cellular world, ready to grow.")

        if self.version:
            version = f"v{self.version}"
            version_width = painter.fontMetrics().horizontalAdvance(version)
            painter.drawText(self.width() - 48 - version_width, 458, version)

        painter.end()
