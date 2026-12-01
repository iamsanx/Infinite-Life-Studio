from pathlib import Path

from PySide6.QtCore import QRectF, QSize, Qt, Signal, QSignalBlocker
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QVBoxLayout,
)

from gui.ui.misc.button import PrimaryButton, SecondaryButton
from gui.ui.misc.toggle import Toggle


base = Path(__file__).resolve().parents[3]
svg = base / "assets" / "images" / "logo.svg"
patterns_dir = base / "assets" / "patterns"


class EditorSidebarWidget(QFrame):
    center_camera_requested = Signal()
    editor_mode_exited = Signal()
    grid_lines_toggled = Signal(bool)
    pattern_load_requested = Signal(str)
    export_and_start_requested = Signal()
    export_requested = Signal()
    draw_requested = Signal()
    eraser_requested = Signal()
    reset_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = None
        self.setObjectName("studioSidebar")
        self.setFixedWidth(248)
        self.setStyleSheet("""
            QFrame#studioSidebar { background: #252526; border-right: 1px solid #3e3e42; }
            QLabel { color: #eeeeee; background: transparent; border: none; }
            QLabel#studioName { color: #ffc0cb; font-size: 12pt; }
            QLabel#sectionLabel { color: #929298; font-size: 8pt; }
            QLabel#templateCount { color: #77777f; font-size: 8pt; }
            QLineEdit { color: #eeeeee; background: #202022; border: 1px solid #39393d;
                border-radius: 7px; padding: 9px; font-size: 9pt;
                selection-background-color: #805561; }
            QLineEdit:focus { border-color: #ffc0cb; }
            QListWidget { color: #dddddf; background: #202022; border: 1px solid #343438;
                border-radius: 8px; padding: 4px; outline: none; font-size: 9pt; }
            QListWidget::item { border: 1px solid transparent; border-radius: 5px; padding: 3px 5px; }
            QListWidget::item:hover { color: #ffc0cb; background: #303034; }
            QListWidget::item:selected { color: #ffc0cb; background: #3b2e34; border-color: #6b4752; }
            QScrollBar:vertical { background: transparent; width: 5px; margin: 3px 0; }
            QScrollBar::handle:vertical { background: #505056; border-radius: 2px; min-height: 24px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
            QFrame#studioTips { background: #202022; border: 1px solid #343438; border-radius: 8px; }
            QLabel#shortcutLabel { color: #99999f; font-size: 8pt; }
            QLabel#shortcutKey { color: #ffc0cb; font-size: 8pt; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(12)
        image = QLabel()
        image.setPixmap(QIcon(str(svg)).pixmap(146, 100))
        layout.addWidget(image, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(8)
        self.studio_name = QLabel("Studio")
        self.studio_name.setObjectName("studioName")
        layout.addWidget(self.studio_name)
        self.btn_editor_mode = SecondaryButton(
            "Back to simulation", "fa6s.arrow-left", self.editor_mode_exited.emit,
            hint="Return to the simulation with your current pattern",
        )
        layout.addWidget(self.btn_editor_mode)

        layout.addSpacing(6)
        layout.addWidget(self.section("TOOLS"))
        tools = QHBoxLayout()
        tools.setSpacing(8)
        self.btn_draw = SecondaryButton("", "fa6s.pencil", self.draw_requested.emit,
                                        hint="Draw cells | left click or drag")
        self.btn_eraser = SecondaryButton("", "fa6s.eraser", self.eraser_requested.emit,
                                          hint="Eraser | E")
        self.btn_clear = SecondaryButton("", "fa6s.crosshairs", self.center_camera_requested.emit,
                                         hint="Center on your pattern | C")
        self.btn_reset = SecondaryButton("", "fa6s.trash-can", self.reset_requested.emit,
                                         hint="Clear canvas | remove all cells from this Studio")
        for button, name in ((self.btn_draw, "Draw"), (self.btn_eraser, "Eraser"),
                             (self.btn_clear, "Center camera"), (self.btn_reset, "Clear canvas")):
            button.setAccessibleName(name)
            tools.addWidget(button, 1)
        for button in (self.btn_draw, self.btn_eraser):
            button.setCheckable(True)
            button.setStyleSheet(button.styleSheet() + """
                QPushButton:checked { background: #49323c; border: 1px solid #ffc0cb; }
            """)
        self.sync_tools(False)
        layout.addLayout(tools)
        self.grid_checkbox = Toggle("Show grid lines")
        self.grid_checkbox.setChecked(True)
        self.grid_checkbox.toggled.connect(self._toggle_grid)
        layout.addWidget(self.grid_checkbox)

        layout.addSpacing(6)
        heading = QHBoxLayout()
        heading.addWidget(self.section("PATTERN LIBRARY"))
        heading.addStretch()
        self.template_count = QLabel()
        self.template_count.setObjectName("templateCount")
        heading.addWidget(self.template_count)
        layout.addLayout(heading)
        self.pattern_search = QLineEdit()
        self.pattern_search.setPlaceholderText("Find a pattern…")
        self.pattern_search.setClearButtonEnabled(True)
        self.pattern_search.setAccessibleName("Search pattern library")
        self.pattern_search.textChanged.connect(self.filter_templates)
        layout.addWidget(self.pattern_search)
        self.pattern_list = QListWidget()
        self.pattern_list.setIconSize(QSize(30, 30))
        self.pattern_list.setSpacing(2)
        self.pattern_list.setMinimumHeight(130)
        self.pattern_list.setMaximumHeight(220)
        self.pattern_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.pattern_list.setCursor(Qt.CursorShape.PointingHandCursor)
        self.templates = sorted(patterns_dir.glob("*.ifst"), key=lambda path: path.stem.casefold())
        for path in self.templates:
            lines = path.read_text(encoding="utf-8").splitlines()
            item = QListWidgetItem(self.pattern_icon(lines), path.stem.capitalize())
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setSizeHint(QSize(160, 38))
            item.setToolTip(f"{path.stem.capitalize()} | click to place, R to rotate")
            self.pattern_list.addItem(item)
        self.pattern_list.itemClicked.connect(self.pattern_selected)
        layout.addWidget(self.pattern_list, 1)
        self.empty_library = QLabel("No matching patterns")
        self.empty_library.setObjectName("sectionLabel")
        self.empty_library.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_library.hide()
        layout.addWidget(self.empty_library)
        self.filter_templates("")

        tips = QFrame()
        tips.setObjectName("studioTips")
        tips_layout = QVBoxLayout(tips)
        tips_layout.setContentsMargins(12, 10, 12, 10)
        tips_layout.setSpacing(6)
        for text, key in (("Draw / erase", "Left drag"), ("Move canvas", "Right drag"), ("Rotate pattern", "R")):
            row = QHBoxLayout()
            label = QLabel(text)
            label.setObjectName("shortcutLabel")
            shortcut = QLabel(key)
            shortcut.setObjectName("shortcutKey")
            row.addWidget(label)
            row.addStretch()
            row.addWidget(shortcut)
            tips_layout.addLayout(row)
        layout.addWidget(tips)
        layout.addStretch()
        self.btn_export = SecondaryButton("Export .ifst", "fa6s.file-export", self.export_requested.emit)
        self.btn_export_and_start = PrimaryButton("Start simulation", "fa6s.play", self.export_and_start_requested.emit)
        layout.addWidget(self.btn_export)
        layout.addWidget(self.btn_export_and_start)
        for button in (self.btn_editor_mode, self.btn_draw, self.btn_eraser, self.btn_clear,
                       self.btn_reset, self.btn_export, self.btn_export_and_start):
            button.setFixedHeight(40)
            button.setIconSize(QSize(20, 20))

    @staticmethod
    def section(text):
        label = QLabel(text)
        label.setObjectName("sectionLabel")
        return label

    @staticmethod
    def pattern_icon(lines):
        pixmap = QPixmap(60, 60)
        pixmap.setDevicePixelRatio(2)
        pixmap.fill(Qt.GlobalColor.transparent)
        height = len(lines)
        width = max(map(len, lines), default=0)
        if not height or not width:
            return QIcon(pixmap)
        scale = min(4, 26 / max(width, height))
        left, top = (30 - width * scale) / 2, (30 - height * scale) / 2
        painter = QPainter(pixmap)
        for y, line in enumerate(lines):
            for x, cell in enumerate(line):
                if cell == "O":
                    painter.fillRect(QRectF(left + x * scale, top + y * scale, scale, scale), QColor("#ffc0cb"))
        painter.end()
        return QIcon(pixmap)

    def bind_editor(self, view, number):
        self.view = view
        self.studio_name.setText(f"Studio #{number:02d}")
        visible_grid = getattr(view.engine, "show_grid_lines", True)
        with QSignalBlocker(self.grid_checkbox):
            self.grid_checkbox.setChecked(visible_grid)
        view.set_grid_lines(visible_grid)
        self.sync_tools(view.erasing)

    def _toggle_grid(self, checked):
        if self.view is not None:
            self.view.engine.show_grid_lines = checked
        self.grid_lines_toggled.emit(checked)

    def sync_tools(self, erasing):
        self.btn_draw.setChecked(not erasing)
        self.btn_eraser.setChecked(erasing)

    def filter_templates(self, query):
        count = 0
        for index in range(self.pattern_list.count()):
            item = self.pattern_list.item(index)
            matches = query.casefold().strip() in item.text().casefold()
            item.setHidden(not matches)
            count += matches
        self.template_count.setText(f"{count} patterns")
        self.empty_library.setVisible(count == 0)

    def pattern_selected(self, item):
        self.pattern_load_requested.emit(item.data(Qt.ItemDataRole.UserRole))
