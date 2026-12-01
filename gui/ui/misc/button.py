
from PySide6.QtWidgets import QPushButton, QFrame, QLabel, QVBoxLayout
from PySide6.QtCore import Qt, QTimer, QPoint
from gui.fonts import awesome_icon


class Button(QPushButton):
    def __init__(self, text: str, icon: str, onclick, hint: str | None = None, hint_position: str = "above"):
        super().__init__(text)

        self.icon_name = icon
        self.hint = hint
        self.hint_position = hint_position

        if onclick is not None:
            self.clicked.connect(onclick)

        self.hint_popup = None
        self.hint_timer = QTimer(self)
        self.hint_timer.setSingleShot(True)
        self.hint_timer.setInterval(350)
        self.hint_timer.timeout.connect(self.show_hint)

        if self.hint and self.hint.strip():
            self._create_hint()

    def create(self):
        return self

    def _create_hint(self):
        self.hint_popup = QFrame(None, Qt.WindowType.ToolTip)
        self.hint_popup.setObjectName("hintPopup")
        self.hint_popup.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.hint_popup.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        layout = QVBoxLayout(self.hint_popup)
        layout.setContentsMargins(10, 6, 10, 6)

        label = QLabel(self.hint)
        label.setObjectName("hintLabel")
        label.setWordWrap(True)
        label.setMaximumWidth(250)

        layout.addWidget(label)

        self.hint_popup.setStyleSheet("""
            QFrame#hintPopup {
                background-color: #252525;
                border: 1px solid #454545;
                border-radius: 6px;
            }

            QLabel#hintLabel {
                color: #FFFFFF;
                background: transparent;
                border: none;
                font-size: 12px;
            }
        """)

        self.hint_popup.adjustSize()

    def show_hint(self):
        if not self.hint or not self.hint.strip() or not self.hint_popup:
            return

        self.hint_popup.adjustSize()

        button_pos = self.mapToGlobal(QPoint(0, 0))
        button_width = self.width()
        button_height = self.height()

        popup_width = self.hint_popup.width()
        popup_height = self.hint_popup.height()

        x = button_pos.x() + (button_width - popup_width) // 2

        if self.hint_position == "below":
            y = button_pos.y() + button_height + 8
        else:
            y = button_pos.y() - popup_height - 8

        self.hint_popup.move(x, y)
        self.hint_popup.show()

    def enterEvent(self, event):
        if self.hint and self.hint.strip():
            self.hint_timer.start()

        super().enterEvent(event)

    def leaveEvent(self, event):
        self.hint_timer.stop()

        if self.hint_popup:
            self.hint_popup.hide()

        super().leaveEvent(event)

    def hideEvent(self, event):
        self.hint_timer.stop()

        if self.hint_popup:
            self.hint_popup.hide()

        super().hideEvent(event)


class PrimaryButton(Button):
    def __init__(self, text: str, icon: str, onclick, hint: str | None = None, hint_position: str = "above"):
        super().__init__(text, icon, onclick, hint, hint_position)

        if self.icon_name:
            self.setIcon(awesome_icon(self.icon_name, "#1e1e1e"))
        self.setStyleSheet("""
            QPushButton {
                background-color: #FFC0CB;
                color: #1e1e1e;
                border: none;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 11px;
            }

            QPushButton:hover {
                background-color: #F5A9B8;
            }

            QPushButton:pressed {
                background-color: #E995A6;
            }
        """)


class SecondaryButton(Button):
    def __init__(self, text: str, icon: str, onclick, hint: str | None = None, hint_position: str = "above"):
        super().__init__(text, icon, onclick, hint, hint_position)

        if self.icon_name:
            self.setIcon(awesome_icon(self.icon_name, "#FFC0CB"))
        self.setStyleSheet("""
            QPushButton {
                background-color: #222222;
                color: #EEEEEE;
                border: none;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 11px;
            }

            QPushButton:hover {
                background-color: #303030;
            }

            QPushButton:pressed {
                background-color: #404040;
            }
        """)
