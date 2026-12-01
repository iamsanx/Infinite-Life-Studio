from time import perf_counter

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout


class SimulationStats(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.view = None
        self.source = None
        self.previous = (0, 0, 0.0)
        self.sampled_at = perf_counter()
        self.setObjectName("simulationStats")
        self.setStyleSheet("""
            QFrame#simulationStats { background: #202022; border: 1px solid #343438; border-radius: 10px; }
            QFrame#statTile { background: transparent; border: none; }
            QLabel { background: transparent; border: none; padding: 0; }
            QLabel#statsHeading { color: #929298; font-size: 8pt; }
            QLabel#statValue { color: #ffc0cb; font-size: 14pt; }
            QLabel#statCaption { color: #929298; font-size: 8pt; }
            QLabel#statsMode { color: #b4b4ba; font-size: 8pt; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)
        heading = QLabel("ENGINE")
        heading.setObjectName("statsHeading")
        layout.addWidget(heading)
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(16)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        self.values = {}
        stats = (
            ("generations", "generations / s", "Actual generation throughput, including playback delay and rendering."),
            ("cells", "cells / s", "Cells evaluated per second, including empty cells in candidate chunks. Not living cells."),
            ("compute", "ms / generation", "Average engine calculation time, excluding playback delay and drawing."),
            ("chunks", "active chunks", "Chunks containing living cells in the current simulation."),
        )
        for index, (key, caption, hint) in enumerate(stats):
            tile = QFrame()
            tile.setObjectName("statTile")
            tile.setToolTip(hint)
            column = QVBoxLayout(tile)
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(3)
            value = QLabel("—")
            value.setObjectName("statValue")
            value.setTextFormat(Qt.TextFormat.PlainText)
            value.setAccessibleName(caption)
            label = QLabel(caption)
            label.setObjectName("statCaption")
            column.addWidget(value)
            column.addWidget(label)
            self.values[key] = value
            grid.addWidget(tile, index // 2, index % 2)
        layout.addLayout(grid)
        self.mode = QLabel("Waiting for simulation")
        self.mode.setObjectName("statsMode")
        self.mode.setWordWrap(True)
        layout.addWidget(self.mode)
        self.timer = QTimer(self)
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()

    @staticmethod
    def compact(value):
        for divisor, suffix in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
            if value >= divisor:
                return f"{value / divisor:.1f}{suffix}"
        return f"{value:.0f}"

    def bind(self, view):
        self.view = view
        self.source = None
        for value in self.values.values():
            value.setText("—")
        self.refresh()

    def refresh(self):
        if self.view is None:
            return
        engine = self.view.engine
        fast_forward = self.view.fast_forward_in_progress
        if fast_forward:
            worker = getattr(self.view, "worker", None)
            worker_engine = getattr(worker, "worker_engine", None)
            if worker_engine is None:
                self.mode.setText("Preparing fast-forward…")
                return
            engine = worker_engine
        now = perf_counter()
        totals = engine.performance_totals
        if engine is not self.source or totals[0] < self.previous[0]:
            self.source = engine
            self.previous = totals
            self.sampled_at = now
            for key in ("generations", "cells", "compute"):
                self.values[key].setText("—")
        else:
            elapsed = max(now - self.sampled_at, 1e-9)
            steps = totals[0] - self.previous[0]
            cells = totals[1] - self.previous[1]
            seconds = totals[2] - self.previous[2]
            self.values["generations"].setText(self.compact(steps / elapsed))
            self.values["cells"].setText(self.compact(cells / elapsed))
            self.values["compute"].setText(f"{seconds * 1000 / steps:.2f}" if steps else "—")
            self.previous = totals
            self.sampled_at = now
        self.values["chunks"].setText(self.compact(len(engine.chunks)))
        threads = engine.last_compute_threads
        execution = f"Parallel ({threads} threads)" if threads > 1 else "Sequential"
        if engine.parallel and threads == 1:
            execution += "- auto"
        state = "Fast-forward" if fast_forward else ("Running" if self.view.running else "Paused")
        self.mode.setText(f"{state}: {execution}")
