from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QFrame
from PySide6.QtGui import QIcon

from PySide6.QtCore import Qt, Signal, QSize, QTimer
from gui.fonts import awesome_icon
from .simulation_settings import SimulationSettingsDialog
from .simulation_stats import SimulationStats
from pathlib import Path

from ...ui.misc.button import PrimaryButton, SecondaryButton

import pyqtgraph as pg
import numpy as np

base = Path(__file__).resolve().parents[3]
svg = base / "assets" / "images" / "logo.svg"

class GraphDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cells Evolution")
        self.resize(800, 500)
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        help_text = QLabel("Scroll to zoom | drag to explore")
        help_text.setStyleSheet("color: #99999f; background: transparent;")
        toolbar.addWidget(help_text)
        toolbar.addStretch()
        self.follow_button = SecondaryButton(
            "Follow live", "fa6s.arrows-rotate", self.follow_live,
            hint="Reset zoom and follow new generations",
        )
        toolbar.addWidget(self.follow_button)
        layout.addLayout(toolbar)
        
        self.graph = pg.PlotWidget()
        self.graph.setBackground('#1e1e1e')
        self.graph.setLabel('left', 'Alive Cells')
        self.graph.setLabel('bottom', 'Generations')
        self.graph.showAxis('bottom', True)
        self.graph.setLimits(xMin=0, yMin=0, minXRange=1, minYRange=1)
        self.graph.showGrid(x=True, y=True, alpha=0.15)
        layout.addWidget(self.graph)
        
        pen = pg.mkPen(color='#FFB6C1', width=2)
        self.large_data_line = self.graph.plot([], [], pen=pen, antialias=False)
        self.large_data_line.setClipToView(True)
        self.large_data_line.setDownsampling(auto=True, method="peak")
        self.graph.getViewBox().sigRangeChangedManually.connect(self.stop_following)

    def set_history(self, generations, cells):
        self.large_data_line.setData(generations, cells)

    def stop_following(self, *args):
        self.graph.disableAutoRange()

    def follow_live(self):
        self.graph.autoRange()
        self.graph.enableAutoRange()

class SimulationSidebarWidget(QFrame):
    editor_mode_requested = Signal()
    toggle_pause_requested = Signal()
    center_camera_requested = Signal()
    fast_forward_requested = Signal(int)
    rewind_requested = Signal()
    reset_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = None
        self.settings_dialog = None
        self.setObjectName("simulationSidebar")
        self.setFixedWidth(248)
        self.setStyleSheet("""
            QFrame#simulationSidebar { background: #252526; border-right: 1px solid #3e3e42; }
            QLabel { color: #eeeeee; background: transparent; border: none; }
            QLabel#sectionLabel { color: #929298; font-size: 8pt; }
            QLabel#simulationName { color: #ffc0cb; font-size: 12pt; }
        """)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(18, 22, 18, 18)
        main_layout.setSpacing(12)
        image = QLabel()
        image.setPixmap(QIcon(str(svg)).pixmap(146, 100))
        main_layout.addWidget(image, alignment=Qt.AlignCenter)
        main_layout.addSpacing(8)
        self.simulation_name = QLabel("Simulation")
        self.simulation_name.setObjectName("simulationName")
        main_layout.addWidget(self.simulation_name)
        self.btn_editor_mode = PrimaryButton("Open Editor Mode", "fa6s.pencil", self.editor_mode_requested.emit)
        self.btn_editor_mode.setFixedHeight(40)
        self.btn_editor_mode.setIconSize(QSize(20, 20))
        main_layout.addWidget(self.btn_editor_mode)
        main_layout.addSpacing(6)
        section = QLabel("PLAYBACK")
        section.setObjectName("sectionLabel")
        main_layout.addWidget(section)

        transport = QHBoxLayout()
        transport.setSpacing(8)
        self.btn_rewind = SecondaryButton("", "fa6s.backward", self.rewind_requested.emit,
                                         hint="Previous Hundred · rewind generations")
        self.btn_pause = PrimaryButton("", "fa6s.pause", self.toggle_pause_requested.emit,
                                       hint="Pause / Resume · Space")
        self.btn_fast_forward = SecondaryButton("", "fa6s.forward-fast", lambda: self.fast_forward_requested.emit(1000),
                                               hint="Fast Forward · 1,000 generations")
        for button, name in ((self.btn_rewind, "Previous Hundred"), (self.btn_pause, "Pause / Resume"),
                             (self.btn_fast_forward, "Fast Forward")):
            button.setAccessibleName(name)
            button.setFixedHeight(40)
            button.setIconSize(QSize(20, 20))
            transport.addWidget(button, 1)
        main_layout.addLayout(transport)
        self.btn_center = SecondaryButton("Center camera", "fa6s.crosshairs", self.center_camera_requested.emit,
                                         hint="Center on living cells · C")
        self.reset_btn = SecondaryButton("Reset simulation", "fa6s.rotate", self.reset_requested.emit)
        main_layout.addWidget(self.btn_center)
        main_layout.addWidget(self.reset_btn)
        self.settings_btn = SecondaryButton("Simulation settings", "fa6s.sliders", self.open_settings)
        for button in (self.btn_center, self.reset_btn, self.settings_btn):
            button.setFixedHeight(40)
            button.setIconSize(QSize(20, 20))
        main_layout.addWidget(self.settings_btn)
        main_layout.addSpacing(14)
        section = QLabel("POPULATION")
        section.setObjectName("sectionLabel")
        main_layout.addWidget(section)

        self.current_dialog = None
        self.history_size = 10000
        self.cell_history = np.full(self.history_size, np.nan)
        self.gen_history = np.arange(self.history_size)
        self.last_history_generation = None
        self.chart_dirty = False
        self.graph_widget = pg.PlotWidget()
        self.graph_widget.setBackground('#252526')
        self.graph_widget.setMinimumHeight(130)
        self.graph_widget.setMaximumHeight(220)
        self.graph_widget.setLabel('left', 'Living cells')
        self.graph_widget.setLabel('bottom', 'Generations')
        self.graph_widget.setLimits(xMin=0)
        self.graph_widget.showGrid(x=True, y=True, alpha=0.08)
        for axis in ('left', 'bottom'):
            self.graph_widget.getAxis(axis).setPen(pg.mkPen('#454548'))
            self.graph_widget.getAxis(axis).setTextPen(pg.mkPen('#929298'))
        self.data_line = self.graph_widget.plot([], [], pen=pg.mkPen('#ffc0cb', width=2))
        self.data_line.setClipToView(True)
        self.data_line.setDownsampling(auto=True, method="peak")
        self.graph_widget.setCursor(Qt.PointingHandCursor)
        self.graph_widget.mousePressEvent = self.open_large_graph
        main_layout.addWidget(self.graph_widget, 1)
        caption = QLabel("Click the chart to explore ↗")
        caption.setObjectName("sectionLabel")
        main_layout.addWidget(caption)
        main_layout.addSpacing(8)
        self.stats = SimulationStats(self)
        main_layout.addWidget(self.stats)
        main_layout.addStretch()
        self.generations_label = QLabel("Generation 0")
        self.generations_label.setStyleSheet("color: #ffc0cb; background: transparent;")
        main_layout.addWidget(self.generations_label)
        self.chart_timer = QTimer(self)
        self.chart_timer.setInterval(50)
        self.chart_timer.timeout.connect(self._refresh_graphs)
        self.chart_timer.start()

    def bind_simulation(self, view, number):
        if self.settings_dialog is not None:
            self.settings_dialog.close()
            self.settings_dialog = None
        self.view = view
        self.simulation_number = number
        self.simulation_name.setText(f"Simulation #{number:02d}")
        view.change_speed(getattr(view.engine, "simulation_interval_ms", 100))
        view.set_grid_lines(getattr(view.engine, "show_grid_lines", True))
        self.update_generation_label(view.engine.generations)
        self.cell_history[:] = np.nan
        self.last_history_generation = None
        self.chart_dirty = True
        self.data_line.setData([], [])
        if self.current_dialog is not None:
            self.current_dialog.close()
            self.current_dialog.set_history([], [])
        self.refresh_pause_button()
        self.stats.bind(view)

    def refresh_pause_button(self):
        if self.view is not None:
            self.btn_pause.setIcon(awesome_icon("fa6s.pause" if self.view.running else "fa6s.play", "#1e1e1e"))

    def open_settings(self):
        if self.view is None:
            return
        if self.settings_dialog is None or not self.settings_dialog.isVisible():
            self.settings_dialog = SimulationSettingsDialog(self.view, self.simulation_number, self)
        self.settings_dialog.show()
        self.settings_dialog.raise_()
        self.settings_dialog.activateWindow()

    def update_generation_label(self, count):
        self.generations_label.setText(f"Generation {count:,}")
        self.refresh_pause_button()

    def update_graph(self, generation, cell_count):
        self.update_graph_batch([(generation, cell_count)])

    def update_graph_batch(self, history):
        history = list(history)[-self.history_size:]
        if not history:
            return
        if self.last_history_generation is not None and history[0][0] <= self.last_history_generation:
            # Discard the old future after a rewind; clipping needs sorted X.
            self.cell_history[self.gen_history >= history[0][0]] = np.nan
        count = len(history)
        generations, cells = zip(*history)
        self.cell_history = np.roll(self.cell_history, -count)
        self.gen_history = np.roll(self.gen_history, -count)
        self.cell_history[-count:] = cells
        self.gen_history[-count:] = generations
        self.last_history_generation = generations[-1]
        self.chart_dirty = True

    def _refresh_graphs(self):
        if not self.chart_dirty:
            return
        self.chart_dirty = False
        valid = np.isfinite(self.cell_history) & np.isfinite(self.gen_history)
        generations = self.gen_history[valid]
        cells = self.cell_history[valid]
        self.data_line.setData(generations, cells)

        if self.current_dialog is not None and self.current_dialog.isVisible():
            self.current_dialog.set_history(generations, cells)

    def open_large_graph(self, event):
        if self.current_dialog is None:
            self.current_dialog = GraphDialog(self)
        self.current_dialog.show()
        self.current_dialog.raise_()
        self.current_dialog.activateWindow()
        self.chart_dirty = True
        self._refresh_graphs()
        self.current_dialog.follow_live()
