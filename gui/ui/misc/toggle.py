from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QCheckBox


class Toggle(QCheckBox):
    """A keyboard-accessible checkbox with the Studio's compact switch styling."""

    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setFixedHeight(26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 44, 26)

    def hitButton(self, position):
        return self.rect().contains(position)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        top = (self.height() - 16) / 2
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#ffc0cb" if self.isChecked() else "#48484e"))
        painter.drawRoundedRect(QRectF(0, top, 30, 16), 8, 8)
        painter.setBrush(QColor("#252526" if self.isChecked() else "#b4b4ba"))
        painter.drawEllipse(QRectF(17 if self.isChecked() else 3, top + 3, 10, 10))
        painter.setFont(self.font())
        painter.setPen(QColor("#b4b4ba"))
        painter.drawText(QRectF(40, 0, self.width() - 40, self.height()), Qt.AlignmentFlag.AlignVCenter, self.text())
        if self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#ffc0cb"), 1, Qt.PenStyle.DotLine))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 5, 5)
