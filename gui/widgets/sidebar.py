from PySide6.QtWidgets import QDialog, QCheckBox, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QFrame, QLineEdit, QSlider
from PySide6.QtGui import QRegularExpressionValidator, QIcon

from PySide6.QtCore import QRegularExpression, Qt, Signal
from pathlib import Path

import qtawesome as qta
import pyqtgraph as pg
import numpy as np

base = Path(__file__).resolve().parents[2]
svg = base / "assets" / "images" / "logo.svg"

class GraphDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cells Evolution")
        self.resize(800, 500)
        layout = QVBoxLayout(self)
        
        self.graph = pg.PlotWidget()
        self.graph.setBackground('#1e1e1e')
        self.graph.setLabel('left', 'Alive Cells')
        self.graph.setLabel('bottom', 'Generations')
        self.graph.showAxis('bottom', True)
        self.graph.setLimits(xMin=0)
        self.graph.showGrid(x=True, y=True, alpha=0.15)
        layout.addWidget(self.graph)
        
        pen = pg.mkPen(color='#FFB6C1', width=2)
        self.large_data_line = self.graph.plot([], [], pen=pen)

class SidebarWidget(QFrame):
    seed_entered = Signal(object) # accepts bigger int
    editor_mode_requested = Signal()
    toggle_pause_requested = Signal()
    center_camera_requested = Signal()
    fast_forward_requested = Signal(int)
    rewind_requested = Signal()
    grid_lines_toggled = Signal(bool)
    keep_all_cells_toggled = Signal(bool)
    reset_requested = Signal()
    speed_change_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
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
                           
            QSlider::groove:horizontal {
                border: 1px solid #3e3e42;
                background: #252526;
                height: 6px;
                border-radius: 3px;
            }
                           
            QSlider::sub-page:horizontal {
                background: #FFC0CB;
                border: 1px solid #3e3e42;
                height: 6px;
                border-radius: 3px;
            }

            QSlider::add-page:horizontal {
                background: #3e3e42;
                border: 1px solid #3e3e42;
                height: 6px;
                border-radius: 3px;
            }

            QSlider::handle:horizontal {
                background: #FFC0CB;
                border: 1px solid #FFC0CB;
                width: 14px;
                height: 14px;
                margin-top: -5px;
                margin-bottom: -5px;
                border-radius: 7px;
            }
        """)
        
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(15, 12, 15, 12)
        main_layout.setSpacing(3)
        
        image = QLabel()
        image.setPixmap(QIcon(str(svg)).pixmap(150, 150))
        main_layout.addWidget(image, alignment=Qt.AlignCenter)
        
        main_layout.addWidget(self._create_title("Simulation Seed"))
        self.seed_input = QLineEdit()
        self.seed_input.setPlaceholderText("Enter seed (e.g. 1234)")
        self.seed_input.returnPressed.connect(self._on_seed_entered)
        regex = QRegularExpression(r"^-?\d+$")
        self.seed_input.setValidator(QRegularExpressionValidator(regex))
        main_layout.addWidget(self.seed_input)
        
        main_layout.addWidget(self._create_title("or", alignment=Qt.AlignCenter))
        self.btn_editor_mode = QPushButton("Open Editor Mode")
        self.btn_editor_mode.setIcon(qta.icon("fa6s.pencil", color="#1e1e1e"))
        self.btn_editor_mode.setStyleSheet("background-color: #FFC0CB; color: #1e1e1e;")
        self.btn_editor_mode.clicked.connect(self.editor_mode_requested.emit)
        main_layout.addWidget(self.btn_editor_mode)
        
        main_layout.addSpacing(10)
        main_layout.addWidget(self._create_separator())
        main_layout.addSpacing(10)
        
        self.reset_btn = QPushButton("Reset Simulation")
        self.reset_btn.setIcon(qta.icon("fa6s.rotate", color="#FFC0CB"))
        self.reset_btn.clicked.connect(self.reset_requested.emit)
        main_layout.addWidget(self.reset_btn)

        self.btn_pause = QPushButton("Pause")
        self.btn_pause.setIcon(qta.icon("fa6s.pause", color="#FFC0CB"))
        self.btn_pause.clicked.connect(self.toggle_pause_requested.emit)
        main_layout.addWidget(self.btn_pause)
        
        self.btn_clear = QPushButton("Center camera")
        self.btn_clear.setIcon(qta.icon("fa6s.crosshairs", color="#FFC0CB"))
        self.btn_clear.clicked.connect(self.center_camera_requested.emit)
        main_layout.addWidget(self.btn_clear)
        
        self.btn_fast_forward = QPushButton("Fast Forward")
        self.btn_fast_forward.setStyleSheet("background-color: #FFC0CB; color: #1e1e1e;")
        self.btn_fast_forward.setIcon(qta.icon("fa6s.forward-fast", color="#1e1e1e"))
        self.btn_fast_forward.clicked.connect(lambda: self.fast_forward_requested.emit(1000))
        main_layout.addWidget(self.btn_fast_forward)

        self.btn_rewind = QPushButton("Previous Hundred")
        self.btn_rewind.setStyleSheet("background-color: #FFC0CB; color: #1e1e1e;")
        self.btn_rewind.setIcon(qta.icon("fa6s.backward", color="#1e1e1e"))
        self.btn_rewind.clicked.connect(lambda: self.rewind_requested.emit())
        main_layout.addWidget(self.btn_rewind)
        
        main_layout.addSpacing(10)
        main_layout.addWidget(self._create_separator())
        main_layout.addSpacing(10)
        
        main_layout.addWidget(self._create_title("Simulation Settings"))
        self.grid_checkbox = QCheckBox("Show grid lines")
        self.grid_checkbox.setStyleSheet("background-color: transparent; color: #FFC0CB;")
        self.grid_checkbox.setChecked(True)
        self.grid_checkbox.toggled.connect(self.grid_lines_toggled.emit)

        main_layout.addWidget(self.grid_checkbox)
        
        self.keep_checkbox = QCheckBox("Keep all cells")
        self.keep_checkbox.setStyleSheet("background-color: transparent; color: #FFC0CB;")
        self.keep_checkbox.stateChanged.connect(lambda s: self.keep_all_cells_toggled.emit(s == Qt.Checked))
        main_layout.addWidget(self.keep_checkbox)
        
        main_layout.addWidget(self._create_subtitle("If disabled, far cells (> 1200px) from the center will be killed to optimize performance."))

        slider_row_layout = QHBoxLayout()
        slider_row_layout.setSpacing(10)

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setMinimum(0)
        self.speed_slider.setMaximum(4)
        self.speed_slider.setTickPosition(QSlider.TicksBelow)
        self.speed_slider.setTickInterval(1)
        self.speed_slider.setPageStep(1)
        self.speed_slider.setSingleStep(1)
        self.speed_slider.setStyleSheet("background-color: transparent;")

        self.speeds = [500, 250, 100, 50, 10]

        label_slow = QLabel("Slow")
        label_fast = QLabel("Fast")

        slider_row_layout.addWidget(label_slow, alignment=Qt.AlignLeft)
        slider_row_layout.addWidget(label_fast, alignment=Qt.AlignRight)

        main_layout.addLayout(slider_row_layout)
        main_layout.addWidget(self.speed_slider)

        self.speed_label = QLabel(f"Speed: 1 gen / {self.speeds[2]}ms")
        self.speed_label.setStyleSheet("color: #AAAAAA; font-size: 11px; background-color: transparent;")
        self.speed_label.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(self.speed_label)

        self.speed_slider.setValue(2)
        self.speed_slider.valueChanged.connect(self.on_speed_changed)
        self.speed_slider.setEnabled(False)

        self.current_dialog = None
        self.history_size = 10000
        self.cell_history = np.full(self.history_size, np.nan)
        self.gen_history = np.arange(self.history_size)

        self.graph_widget = pg.PlotWidget()

        self.graph_widget.setBackground('#1e1e1e')
        self.graph_widget.setLabel('left', 'Alive Cells')
        self.graph_widget.setLabel('bottom', 'Generations')
        self.graph_widget.showAxis('bottom', True)
        self.graph_widget.setLimits(xMin=0)
        self.graph_widget.showAxis('top', False)
        self.graph_widget.showAxis('right', False)
        self.graph_widget.showGrid(x=True, y=True, alpha=0.15)

        pen = pg.mkPen(color='#FFB6C1', width=1)

        self.data_line = self.graph_widget.plot([], [], pen=pen)

        self.graph_widget.setCursor(Qt.PointingHandCursor)
        self.graph_widget.mousePressEvent = self.open_large_graph

        main_layout.addWidget(self.graph_widget) 
        main_layout.addStretch()
        
        self.generations_label = QLabel("Generations: 0")
        self.generations_label.setStyleSheet("color: #888888; font-size: 12px; background-color: transparent;")
        main_layout.addWidget(self.generations_label, alignment=Qt.AlignBottom)


    def _on_seed_entered(self):
        seed_text = self.seed_input.text()
        if seed_text:
            self.seed_entered.emit(int(seed_text))

    def _create_separator(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: #3e3e42; margin: 10px 0px;")
        return line
    
    def _create_title(self, text, alignment=Qt.AlignLeft):
        label = QLabel(text)
        label.setAlignment(alignment)
        label.setStyleSheet("font-size: 14px; font-weight: bold; color: #cccccc;")
        label.setWordWrap(True)
        return label
    
    def _create_subtitle(self, text):
        label = QLabel(text)
        label.setAlignment(Qt.AlignLeft)
        label.setStyleSheet("font-size: 12px; color: #888888;")
        label.setWordWrap(True)
        return label
    
    def on_speed_changed(self, value):
        speed = self.speeds[value]
        self.speed_label.setText(f"Speed: 1 gen / {speed}ms")
        self.speed_change_requested.emit(speed)
    
    def update_generation_label(self, count):
        self.generations_label.setText(f"Generations: {count}")

    def update_graph(self, generation, cell_count):
        self.cell_history = np.roll(self.cell_history, -1)
        self.gen_history = np.roll(self.gen_history, -1)

        self.cell_history[-1] = cell_count
        self.gen_history[-1] = generation

        self.data_line.setData(self.gen_history, self.cell_history)

        if self.current_dialog is not None and self.current_dialog.isVisible():
            self.current_dialog.large_data_line.setData(self.gen_history, self.cell_history)

    def update_graph_batch(self, history):
        for generation, cell_count in history:
            self.cell_history = np.roll(self.cell_history, -1)
            self.gen_history = np.roll(self.gen_history, -1)

            self.cell_history[-1] = cell_count
            self.gen_history[-1] = generation

        self.data_line.setData(self.gen_history, self.cell_history)

        if self.current_dialog is not None and self.current_dialog.isVisible():
            self.current_dialog.large_data_line.setData(self.gen_history, self.cell_history)

    def open_large_graph(self, event):
        self.current_dialog = GraphDialog(self)
        self.current_dialog.large_data_line.setData(self.gen_history, self.cell_history)

        self.current_dialog.show()
