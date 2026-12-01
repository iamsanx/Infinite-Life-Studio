from PySide6.QtWidgets import QPushButton

import qtawesome as qta

class Button:
    def __init__(self, text, icon, onclick):
          self.text = text
          self.icon = icon
          self.onclick = onclick

    def create(self):
        pass

class PrimaryButton(Button):
    def create(self):
        btn = QPushButton(self.text)
        btn.setIcon(qta.icon(self.icon, color="#1e1e1e"))
        btn.setStyleSheet("background-color: #FFC0CB; color: #1e1e1e;")
        btn.clicked.connect(self.onclick)

        return btn

class SecondaryButton(Button):
    def create(self):
        btn = QPushButton(self.text)
        btn.setIcon(qta.icon(self.icon, color="#FFC0CB"))
        btn.setStyleSheet("color: #FFC0CB;")
        btn.clicked.connect(self.onclick)

        return btn