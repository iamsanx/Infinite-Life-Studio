from PySide6.QtWidgets import QComboBox, QCheckBox, QVBoxLayout, QPushButton, QLabel, QFrame, QLineEdit, QHBoxLayout
from PySide6.QtGui import QRegularExpressionValidator, QIcon
from PySide6.QtCore import QRegularExpression, Qt, Signal
from pathlib import Path

from ...ui.texts.title import Title

from ...ui.misc.separator import Separator

import qtawesome as qta
import os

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
    eraser_requested = Signal()
    reset_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setFixedWidth(230)
        self.setStyleSheet("""
            QFrame {
                background-color: #252526;
                border-right: 1px solid #3e3e42;
                padding: 10px;
            }
            QLabel {
                color: #ffffff;
                background-color: transparent;
                border: none;
                font-family: 'Segoe UI', sans-serif;
            }
            QPushButton {
                background-color: #333333;
                color: white;
                border: 1px solid #3e3e42;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
                font-family: 'Segoe UI', sans-serif;
                min-height: 20px;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.3);
            }
            QPushButton:pressed {
                background-color: #FFC0CB;
            }
            QLineEdit {
                background-color: #333333;
                color: white;
                border: 1px solid #3e3e42;
                border-radius: 4px;
                padding: 6px;
                selection-background-color: #007acc;
            }
        """)

        self.templates = os.listdir(patterns_dir)
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(3)
        
        image = QLabel()
        image.setPixmap(QIcon(str(svg)).pixmap(150, 150))
        layout.addWidget(image, alignment=Qt.AlignCenter)
        
        self.btn_editor_mode = QPushButton("Exit Editor Mode")
        self.btn_editor_mode.setIcon(qta.icon("fa6s.arrow-right-from-bracket", color="#1e1e1e"))
        self.btn_editor_mode.setStyleSheet("background-color: #FFC0CB; color: #1e1e1e;")
        self.btn_editor_mode.clicked.connect(self.editor_mode_exited.emit)
        layout.addWidget(self.btn_editor_mode)
        
        layout.addSpacing(10)
        layout.addWidget(Separator().create())
        layout.addSpacing(10)
        
        self.btn_reset = QPushButton("Reset")
        self.btn_reset.setIcon(qta.icon("fa6s.trash-arrow-up", color="#FFC0CB"))
        self.btn_reset.clicked.connect(self.reset_requested.emit)
        layout.addWidget(self.btn_reset)

        self.btn_eraser = QPushButton("Eraser")
        self.btn_eraser.setIcon(qta.icon("fa6s.eraser", color="#FFC0CB"))
        self.btn_eraser.clicked.connect(self.eraser_requested.emit)
        layout.addWidget(self.btn_eraser)

        self.btn_clear = QPushButton("Center camera")
        self.btn_clear.setIcon(qta.icon("fa6s.crosshairs", color="#FFC0CB"))
        self.btn_clear.clicked.connect(self.center_camera_requested.emit)
        layout.addWidget(self.btn_clear)
        
        # todo: shapes presets such as circle...

        layout.addSpacing(10)
        layout.addWidget(Separator().create())
        layout.addSpacing(10)
        
        layout.addWidget(Title("Editor Settings").create())
        self.grid_checkbox = QCheckBox("Disable grid lines")
        self.grid_checkbox.setStyleSheet("background-color: transparent; color: #FFC0CB;")
        self.grid_checkbox.stateChanged.connect(lambda s: self.grid_lines_toggled.emit(s != Qt.Checked.value))
        layout.addWidget(self.grid_checkbox)
        layout.addSpacing(10)

        layout.addWidget(Title("Import a template").create())

        self.patterns_combo = QComboBox()
        self.patterns_combo.addItems(["- Select a pattern -"] + [t.replace(".ifst", "").capitalize() for t in self.templates])
        self.patterns_combo.currentIndexChanged.connect(self.pattern_selected)
        layout.addWidget(self.patterns_combo)
        layout.addSpacing(10)

        self.btn_export_and_start = QPushButton("Start simulation")
        self.btn_export_and_start.setIcon(qta.icon("fa6s.circle-play", color="#1e1e1e"))
        self.btn_export_and_start.setStyleSheet("background-color: #FFC0CB; color: #1e1e1e;")
        self.btn_export_and_start.clicked.connect(self.export_and_start_requested.emit)
        layout.addWidget(self.btn_export_and_start, alignment=Qt.AlignBottom)

        self.btn_export = QPushButton("Export as .ifst")
        self.btn_export.setIcon(qta.icon("fa6s.file-export", color="#FFC0CB"))
        self.btn_export.clicked.connect(self.export_requested.emit)
        layout.addWidget(self.btn_export)

        layout.addStretch()

    def bind_to_editor(self, view):
        self.center_camera_requested.connect(view.center_on_activity)
        self.grid_lines_toggled.connect(view.set_grid_lines)
        self.editor_mode_exited.connect(self.parent.exit_editor_mode)
        self.pattern_load_requested.connect(view.load_pattern)
        self.export_and_start_requested.connect(view.export_and_start_pattern)
        self.export_requested.connect(view.export_pattern)
        self.eraser_requested.connect(view.toggle_eraser)
        self.reset_requested.connect(view.reset_grid)
        view.pattern_exported_and_started.connect(self.parent.start_simulation_with_pattern)

    def pattern_selected(self, index):
        if index == 0:
            return
        self.patterns_combo.setCurrentIndex(0)

        pattern_name = self.templates[index - 1]
        pattern_path = str(patterns_dir / pattern_name)
        self.pattern_load_requested.emit(pattern_path)
