from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication
import qtawesome as qta


FONT_PATH = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "Nunito-Black.ttf"


def load_application_font(app: QApplication) -> None:
    font_id = QFontDatabase.addApplicationFont(str(FONT_PATH))
    if font_id == -1:
        raise RuntimeError(f"Unable to load application font: {FONT_PATH}")

    families = QFontDatabase.applicationFontFamilies(font_id)
    if not families:
        raise RuntimeError(f"No font family found in: {FONT_PATH}")

    font = QFont(families[0], 10)
    app.setFont(font)
    qta.set_global_defaults(draw="path")


def application_font(point_size: int) -> QFont:
    base_font = QApplication.font()
    safe_point_size = max(1, point_size)
    return QFont(
        base_font.family(),
        safe_point_size,
        base_font.weight(),
        base_font.italic(),
    )


def awesome_icon(name: str, color: str, size: int = 24) -> QIcon:
    pixmap = qta.icon(name, color=color).pixmap(QSize(size, size))
    return QIcon(pixmap)
