from PySide6.QtWidgets import QFrame

class Separator:
    def __init__(self, size: int = 10):
        self.size = size
        pass

    def create(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet(f"background-color: #3e3e42; margin: {self.size}px 0px;")
        return line