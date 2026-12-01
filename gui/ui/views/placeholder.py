from . import InfiniteLifeView

from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt

class PlaceHolderView(InfiniteLifeView):
    def create(parent) -> QFrame:
        placeholder = QFrame()
        placeholder.setStyleSheet("background-color: #1a1a1a; border: none;")

        layout = QVBoxLayout(placeholder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        parent.config_label = QLabel("Configure the seed in the sidebar or create a custom map using editor mode to start !")
        parent.config_label.setAlignment(Qt.AlignCenter)
        parent.config_label.setStyleSheet("color: #888888; font-size: 16px; background-color: transparent;")
        layout.addWidget(parent.config_label)

        return placeholder