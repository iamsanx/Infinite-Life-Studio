from PySide6.QtWidgets import QWidget, QMainWindow, QProgressDialog
from PySide6.QtCore import QTimer, Qt, QThread, Signal

from models.snapshot import Snapshot

from core.engine import InfiniteLifeEngine
from gui.widgets.base import BaseGridWidget

import numpy as np
import time



class FastForwardWorker(QThread):
    progress_changed = Signal(int, int)
    state_ready = Signal(Snapshot, object)

    def __init__(self, engine: InfiniteLifeEngine, generations: int) -> None:
        super().__init__()
        self.generations = generations

        # we use a temp snapshot to prevent ui showing the grid while loading
        self.snapshot = Snapshot(
            grid=engine.grid.copy(),
            generations=engine.generations,
            offset_x=engine.offset_x,
            offset_y=engine.offset_y,
            rewind_cache=engine.rewind_cache.copy(),
            keep_all_cells=engine.keep_all_cells
        )

    def run(self) -> None:
        history = []

        def collect_history(generation: int, cell_count: int) -> None:
            history.append((generation, cell_count))

        worker_engine = InfiniteLifeEngine(size=self.snapshot.grid.shape, snapshot=self.snapshot)
        worker_engine.fast_forward(
            self.generations,
            progress_callback=self.progress_changed.emit,
            history_callback=collect_history,
            batch_size=25,
        )

        self.state_ready.emit(
            Snapshot(
                grid=worker_engine.grid,
                generations=worker_engine.generations,
                offset_x=worker_engine.offset_x,
                offset_y=worker_engine.offset_y,
                rewind_cache=worker_engine.rewind_cache,
                keep_all_cells=worker_engine.keep_all_cells,
            ),
            history,
        )


class LifeWidget(BaseGridWidget):
    """
    Simulation view for Infinite Life Studio.

    LifeWidget extends BaseGridWidget with runtime simulation behavior:
    - advances the engine on a timer
    - updates the sidebar graph and generation counter
    - handles pause and speed changes
    - runs fast-forward work in a background thread with progress feedback

    Rendering, camera movement, zoom, and coordinate conversions are delegated
    to BaseGridWidget, so this class focuses only on the simulation needs.
    """

    generation_updated = Signal(int)

    def __init__(self, engine: InfiniteLifeEngine, window: QMainWindow, sidebar: QWidget) -> None:
        super().__init__(engine=engine, window=window)
        self.sidebar = sidebar
        self.running = True

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(100)
        self.fast_forward_in_progress = False
        self.was_running_before_fast_forward = False
        self.progress_dialog = None

    def interactions_enabled(self) -> bool:
        return not self.fast_forward_in_progress

    def tick(self) -> None:
        if self.running:
            self.engine.step()
            cell_count = int(np.count_nonzero(self.engine.grid))
            self.sidebar.update_graph(self.engine.generations, cell_count)
            self.generation_updated.emit(self.engine.generations)
            self.update()

    def change_speed(self, interval_ms: int) -> None:
        if self.fast_forward_in_progress:
            self.window.toast_manager.add_toast(
                title="Action unavailable",
                text="Wait for the current fast forward to finish before changing the speed.",
                type="warning",
            )
            return

        if self.running:
            self.timer.start(interval_ms)
        else:
            self.timer.setInterval(interval_ms)

    def toggle_pause(self) -> None:
        if self.fast_forward_in_progress:
            self.window.toast_manager.add_toast(
                title="Action unavailable",
                text="Wait for the current fast forward to finish before pausing or resuming.",
                type="warning",
            )
            return

        self.running = not self.running

    def keyPressEvent(self, event):
        if self.fast_forward_in_progress:
            return

        if event.key() == Qt.Key_Space:
            self.toggle_pause()
        
        elif event.key() == Qt.Key_C:
            self.center_on_activity()
    
    def perform_fast_forward(self, gens: int = 1000) -> None:
        if self.fast_forward_in_progress:
            self.window.toast_manager.add_toast(
                title="Fast forward running",
                text="A fast forward is already in progress. Please wait for it to finish.",
                type="warning",
            )
            return

        self.fast_forward_in_progress = True
        self.was_running_before_fast_forward = self.running
        self.timer.stop()
        self.fastforward_start = time.time()
        self.progress_dialog = QProgressDialog("Fast-forwarding simulation...", None, 0, gens, self.window)
        self.progress_dialog.setWindowTitle("Fast Forward")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setAutoClose(False)
        self.progress_dialog.setAutoReset(False)
        self.progress_dialog.setValue(0)
        self.progress_dialog.setLabelText(f"Calculating generations... 0 / {gens}")
        self.progress_dialog.show()
        
        self.worker = FastForwardWorker(self.engine, gens)
        self.worker.progress_changed.connect(self.on_fast_forward_progress)
        self.worker.state_ready.connect(self.on_fast_forward_finished)
        self.worker.start()

        self.window.toast_manager.add_toast(
            title="Info",
            text=f"Fast Forward (+{gens} generations) is running in the background.",
            type="info",
            duration=4000,
        )

    def on_fast_forward_progress(self, completed: int, total: int) -> None:
        dialog = self.progress_dialog
        if dialog is None or not self.fast_forward_in_progress:
            return

        dialog.setValue(completed)
        dialog.setLabelText(f"Calculating generations... {completed} / {total}")

    def on_fast_forward_finished(self, snapshot: Snapshot, history: object) -> None:
        self.engine._compute_snapshot(snapshot=snapshot)
        self.fast_forward_in_progress = False

        if self.progress_dialog is not None:
            self.progress_dialog.setValue(self.progress_dialog.maximum())
            self.progress_dialog.close()
            self.progress_dialog.deleteLater()
            self.progress_dialog = None

        if history:
            self.sidebar.update_graph_batch(history)

        self.update()
        self.generation_updated.emit(self.engine.generations)

        if self.was_running_before_fast_forward:
            self.timer.start()

        self.window.toast_manager.add_toast(title="Success", text=f"Fast Forward has been done. ({(time.time() - self.fastforward_start):.2f}s)", type="success")
