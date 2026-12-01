from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication


FONT_PATH = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Nunito-Black.ttf"


def load_application_font(app: QApplication) -> None:
    font_id = QFontDatabase.addApplicationFont(str(FONT_PATH))
    if font_id == -1:
        raise RuntimeError(f"Unable to load application font: {FONT_PATH}")

    families = QFontDatabase.applicationFontFamilies(font_id)
    if not families:
        raise RuntimeError(f"No font family found in: {FONT_PATH}")

    app.setFont(QFont(families[0]))


def application_font(point_size: int) -> QFont:
    font = QApplication.font()
    font.setPointSize(point_size)
    return font
