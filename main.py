from PySide6.QtWidgets import QApplication
from gui.main import MainWindow

import sys

class App:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.window = MainWindow()

    def run(self):
        self.window.showMaximized()
        sys.exit(self.app.exec())

if __name__ == "__main__":
    app = App().run()