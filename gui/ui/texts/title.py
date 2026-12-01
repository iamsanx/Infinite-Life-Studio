from PySide6.QtCore import Qt
from PySide6.QtWidgets import  QLabel

class Title:
    def __init__(self, text: str, alignment=Qt.AlignLeft):
        self.text = text
        self.alignment = alignment

    def create(self):
        label = QLabel(self.text)
        label.setAlignment(self.alignment)
        label.setStyleSheet("font-size: 14px; font-weight: bold; color: #cccccc;")
        label.setWordWrap(True)
        return label