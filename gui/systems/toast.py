from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsItem, QFrame, QGraphicsOpacityEffect
from PySide6.QtGui import QColor, QPainter, QBrush, QPainterPath, QFont, QFontMetrics

from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRectF

from ..fonts import application_font

import qtawesome as qta
import time

class ToastItem(QGraphicsItem):
    def __init__(self, title: str, text: str, type: str = "info", duration: int = 3000, manager: QGraphicsView = None):
        super().__init__() 
        
        self.manager = manager
        
        self.title = title
        self.text = text
        
        types = {
            "info":    {"color": "#3B82F6", "icon": "fa5s.info-circle"},
            "success": {"color": "#10B981", "icon": "fa5s.check-circle"},
            "warning": {"color": "#F59E0B", "icon": "fa5s.exclamation-triangle"},
            "error":   {"color": "#EF4444", "icon": "fa5s.times-circle"}
        }

        type_data = types.get(type, types["info"])
        self.accent_color = QColor(type_data["color"])
        self.background_color = QColor("#1E1E1E")
        self.icon = qta.icon(type_data["icon"], color=type_data["color"])

        self.padding_h = 15
        self.padding_v = 10
        self.spacing = 12
        self.accent_width = 6
        self.icon_size = 22
        
        self.title_font = application_font(11)
        self.title_font.setBold(True)
        self.text_font = application_font(9)
        
        max_text_width = 400 - self.accent_width - (self.padding_h * 2) - self.icon_size - self.spacing
        
        fm_title = QFontMetrics(self.title_font)
        fm_text = QFontMetrics(self.text_font)
        
        title_rect = fm_title.boundingRect(self.title)
        text_rect = fm_text.boundingRect(0, 0, max_text_width, 0, Qt.TextWordWrap, self.text)
        
        text_total_height = title_rect.height() + text_rect.height() + 5
        
        self.width = max_text_width + self.accent_width + (self.padding_h * 2) + self.icon_size + self.spacing
        self.height = max(self.icon_size, text_total_height) + (self.padding_v * 2)

        self.opacity_effect = QGraphicsOpacityEffect(None)
        self.setGraphicsEffect(self.opacity_effect)
        
        self.timer = QTimer(None)
        self.timer.timeout.connect(self.start_fade_out)
        self.timer.start(duration)
        
        self.fade_animation = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_animation.setDuration(400)
        self.fade_animation.setEasingCurve(QEasingCurve.OutQuad)
        self.fade_animation.setStartValue(1.0)
        self.fade_animation.setEndValue(0.0)
        self.fade_animation.finished.connect(self.on_fade_finished)

    def boundingRect(self):
        return QRectF(0, 0, self.width, self.height)

    def paint(self, painter, option, widget):
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        
        path = QPainterPath()
        path.addRoundedRect(self.boundingRect(), 8, 8)
        painter.fillPath(path, QBrush(self.background_color))
        
        accent_path = QPainterPath()
        accent_path.addRoundedRect(0, 0, self.accent_width, self.height, 8, 8)
        painter.fillPath(accent_path, self.accent_color)
        
        icon_x = self.accent_width + self.padding_h
        icon_y = (self.height - self.icon_size) / 2
        icon_rect = QRectF(icon_x, icon_y, self.icon_size, self.icon_size)
        self.icon.paint(painter, icon_rect.toRect())
        
        text_x = icon_x + self.icon_size + self.spacing
        
        painter.setPen(Qt.white)
        painter.setFont(self.title_font)
        title_y = self.padding_v + self.title_font.pointSize()
        painter.drawText(int(text_x), int(title_y), self.title)
        
        painter.setPen(QColor("#A0A0A0"))
        painter.setFont(self.text_font)
        text_y = title_y + 4
        
        text_area = QRectF(text_x, text_y, self.width - text_x - self.padding_h, self.height - text_y - self.padding_v)
        painter.drawText(text_area, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.text)

    def start_fade_out(self):
        self.timer.stop()
        self.fade_animation.start()

    def on_fade_finished(self):
        self.scene().removeItem(self)
        self.manager.remove_toast(self)

class ToastManager(QGraphicsView):
    def __init__(self, parent):
        super().__init__(parent)
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        
        self.setStyleSheet("background: transparent; border: none;")
        
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setFrameStyle(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        self.active_toasts = []
        self.last_toast = time.time()

    def resizeEvent(self, event):
        new_size = event.size()

        self.scene.setSceneRect(0, 0, new_size.width(), new_size.height())
        self.recalculate_positions()
        super().resizeEvent(event)

    def add_toast(self, title: str, text: str, type: str = "info", duration: int = 3000):
        if time.time() - self.last_toast < 0.05: # avoid the double notification bug (only way i found to fix it)
            return

        toast = ToastItem(title, text, type, duration, self)
        self.scene.addItem(toast)
        self.active_toasts.append(toast)
        self.recalculate_positions()
        self.last_toast = time.time()

    def recalculate_positions(self):
        parent_rect = self.scene.sceneRect()
        margin = 20
        y_pos = parent_rect.height() - margin
        
        for toast in reversed(self.active_toasts):
            y_pos -= (toast.height + 10)
            toast.setPos(parent_rect.width() - toast.width - margin, y_pos)

    def remove_toast(self, toast):
        if toast in self.active_toasts:
            self.active_toasts.remove(toast)
        self.recalculate_positions()