from PySide6.QtWidgets import QVBoxLayout, QLabel, QFrame
from PySide6.QtCore import Qt


class PlaceholderView(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setStyleSheet("background-color: #1a1a1a; border: none;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        self.config_label = QLabel(
            "Configure the seed in the sidebar or create a custom map "
            "using editor mode to start!",
            self,
        )
        self.config_label.setAlignment(Qt.AlignCenter)
        self.config_label.setStyleSheet(
            "color: #888888; font-size: 16px; background-color: transparent;"
        )
        layout.addWidget(self.config_label)
