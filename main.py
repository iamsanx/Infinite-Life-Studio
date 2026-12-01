from PySide6.QtWidgets import QApplication
from gui.main import MainWindow
from gui.splash import SplashScreen
from gui.fonts import load_application_font

import sys

VERSION = "1.0.0 Beta"

class App:
    def __init__(self):
        self.app = QApplication(sys.argv)
        load_application_font(self.app)
        self.splash = SplashScreen()
        self.window = None
        self.splash.finished.connect(self._show_main_window)

    def _show_main_window(self):
        self.window = MainWindow()
        self.window.showMaximized()
        self.splash.close()

    def run(self):
        self.splash.start(VERSION)
        sys.exit(self.app.exec())

if __name__ == "__main__":
    app = App().run()
