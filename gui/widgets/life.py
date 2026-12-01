from PySide6.QtWidgets import QWidget, QProgressDialog
from PySide6.QtCore import QTimer, Qt, QThread, Signal
from shiboken6 import isValid

from models.snapshot import Snapshot

from core.enginev2 import InfiniteLifeEngine
from gui.widgets.base import BaseGridWidget

import time



class FastForwardWorker(QThread):
    progress_changed = Signal(int, int)
    state_ready = Signal(Snapshot, object)

    def __init__(self, engine: InfiniteLifeEngine, generations: int) -> None:
        super().__init__()
        self.generations = generations
        self.chunk_size = engine.chunk_size
        self.parallel = engine.parallel
        self.threads = engine.threads
        self.worker_engine = None

        # we use a temp snapshot to prevent ui showing the grid while loading
        self.snapshot = engine.create_snapshot()

    def run(self) -> None:
        history = []
        last_progress = time.perf_counter()

        def report_progress(completed, total):
            nonlocal last_progress
            now = time.perf_counter()
            if completed == total or now - last_progress >= 0.05:
                self.progress_changed.emit(completed, total)
                last_progress = now

        def collect_history(generation: int, cell_count: int) -> None:
            history.append((generation, cell_count))

        worker_engine = InfiniteLifeEngine(
            chunk_size=self.chunk_size, parallel=self.parallel, threads=self.threads
        )
        worker_engine.from_snapshot(snapshot=self.snapshot)
        self.worker_engine = worker_engine
        worker_engine.fast_forward(
            self.generations,
            progress_callback=report_progress,
            history_callback=collect_history,
        )

        self.state_ready.emit(worker_engine.create_snapshot(), history)


class FirstGenerationWorker(QThread):
    state_ready = Signal(Snapshot)

    def __init__(self, engine: InfiniteLifeEngine) -> None:
        super().__init__()
        self.snapshot = engine.create_snapshot()
        self.chunk_size = engine.chunk_size
        self.parallel = engine.parallel
        self.threads = engine.threads

    def run(self) -> None:
        worker_engine = InfiniteLifeEngine(
            chunk_size=self.chunk_size,
            parallel=self.parallel,
            threads=self.threads,
        )
        worker_engine.from_snapshot(self.snapshot)
        worker_engine.step()
        self.state_ready.emit(worker_engine.create_snapshot())


class LifeWidget(BaseGridWidget):
    """
    Simulation view for Infinite Life Studio.

    LifeWidget extends BaseGridWidget with runtime simulation behavior:
    - advances the engine on a timer
    - emits generation and graph data for presentation widgets
    - handles pause and speed changes
    - runs fast-forward work in a background thread with progress feedback

    Rendering, camera movement, zoom, and coordinate conversions are delegated
    to BaseGridWidget, so this class focuses only on the simulation needs.
    """

    generation_updated = Signal(int)
    graph_point_added = Signal(int, int)
    graph_batch_ready = Signal(object)
    notification_requested = Signal(str, str, str, int)
    playback_changed = Signal(bool)

    def __init__(self, engine: InfiniteLifeEngine, parent: QWidget = None) -> None:
        super().__init__(engine=engine, parent=parent)
        self.running = True
        self.playback_interval_ms = 100

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(100)
        self.fast_forward_in_progress = False
        self.was_running_before_fast_forward = False
        self.progress_dialog = None
        self.engine_revision = 0
        self.first_generation_pending = True
        self.first_generation_dialog = None
        self.first_generation_worker = None

    def interactions_enabled(self) -> bool:
        return not self.fast_forward_in_progress

    def set_engine(self, engine: InfiniteLifeEngine) -> None:
        self.engine_revision += 1
        self.fast_forward_in_progress = False
        self.first_generation_pending = False
        for attr in ("progress_dialog", "first_generation_dialog"):
            dialog = getattr(self, attr)
            setattr(self, attr, None)
            if dialog is not None and isValid(dialog):
                dialog.close()
                dialog.deleteLater()
        super().set_engine(engine)
        self.running = True
        self.timer.start()

    def tick(self) -> None:
        if self.running:
            if self.first_generation_pending:
                self.first_generation_pending = False
                self.timer.stop()
                self.first_generation_dialog = QProgressDialog(
                    "Engine is loading...", None, 0, 0, self
                )
                self.first_generation_dialog.setWindowTitle("Starting simulation")
                self.first_generation_dialog.setWindowModality(Qt.WindowModal)
                self.first_generation_dialog.setCancelButton(None)
                self.first_generation_dialog.setMinimumDuration(0)
                self.first_generation_dialog.setAutoClose(False)
                self.first_generation_dialog.setAutoReset(False)
                self.first_generation_dialog.show()

                self.first_generation_worker = FirstGenerationWorker(self.engine)
                revision = self.engine_revision
                self.first_generation_worker.state_ready.connect(
                    lambda snapshot, rev=revision: self.on_first_generation_ready(snapshot, rev)
                )
                self.first_generation_worker.start()
                return

            if self.playback_interval_ms == 0:
                # Keep simulation throughput independent of chart repaint rate.
                deadline = time.perf_counter() + 0.008
                history = []
                while True:
                    self.engine.step()
                    history.append((self.engine.generations, self.engine.count_living_cells()))
                    if time.perf_counter() >= deadline or len(history) >= 256:
                        break
                self.graph_batch_ready.emit(history)
            else:
                self.engine.step()
                cell_count = self.engine.count_living_cells()
                self.graph_point_added.emit(self.engine.generations, cell_count)
            self.generation_updated.emit(self.engine.generations)
            self.update()

    def on_first_generation_ready(self, snapshot: Snapshot, revision: int | None = None) -> None:
        if revision is not None and revision != self.engine_revision:
            return
        self.engine.restore(snapshot)
        dialog = self.first_generation_dialog
        self.first_generation_dialog = None
        if dialog is not None and isValid(dialog):
            dialog.close()
            dialog.deleteLater()

        cell_count = self.engine.count_living_cells()
        self.graph_point_added.emit(self.engine.generations, cell_count)
        self.generation_updated.emit(self.engine.generations)
        self.update()

        if self.running:
            self.timer.start()

    def _notify(self, title: str, text: str, type: str = "info", duration: int = 3000) -> None:
        self.notification_requested.emit(title, text, type, duration)

    def change_speed(self, interval_ms: int) -> None:
        if self.fast_forward_in_progress:
            self._notify(
                title="Action unavailable",
                text="Wait for the current fast forward to finish before changing the speed.",
                type="warning",
            )
            return

        self.playback_interval_ms = interval_ms
        # No delay batches generations, but yields to mouse/paint events.
        timer_interval = max(1, interval_ms)
        if self.running:
            self.timer.start(timer_interval)
        else:
            self.timer.setInterval(timer_interval)

    def toggle_pause(self) -> None:
        if self.fast_forward_in_progress:
            self._notify(
                title="Action unavailable",
                text="Wait for the current fast forward to finish before pausing or resuming.",
                type="warning",
            )
            return

        self.running = not self.running
        self.playback_changed.emit(self.running)

    def keyPressEvent(self, event):
        if self.fast_forward_in_progress:
            return

        if event.key() == Qt.Key_Space:
            self.toggle_pause()
        
        elif event.key() == Qt.Key_C:
            self.center_on_activity()
    
    def perform_fast_forward(self, gens: int = 1000) -> None:
        if self.fast_forward_in_progress:
            self._notify(
                title="Fast forward running",
                text="A fast forward is already in progress. Please wait for it to finish.",
                type="warning",
            )
            return

        self.fast_forward_in_progress = True
        self.was_running_before_fast_forward = self.running
        self.timer.stop()
        self.fastforward_start = time.time()
        self.progress_dialog = QProgressDialog("Fast-forwarding simulation...", None, 0, gens, self)
        self.progress_dialog.setWindowTitle("Fast Forward")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setAutoClose(False)
        self.progress_dialog.setAutoReset(False)
        self.progress_dialog.setValue(0)
        self.progress_dialog.setLabelText(f"Calculating generations... 0 / {gens}")
        self.progress_dialog.show()
        
        self.worker = FastForwardWorker(self.engine, gens)
        revision = self.engine_revision
        self.worker.progress_changed.connect(
            lambda completed, total, rev=revision: self.on_fast_forward_progress(completed, total, rev)
        )
        self.worker.state_ready.connect(
            lambda snapshot, history, rev=revision: self.on_fast_forward_finished(snapshot, history, rev)
        )
        self.worker.start()

        self._notify(
            title="Info",
            text=f"Fast Forward (+{gens} generations) is running in the background.",
            type="info",
            duration=4000,
        )

    def on_fast_forward_progress(self, completed: int, total: int, revision: int | None = None) -> None:
        if revision is not None and revision != self.engine_revision:
            return
        dialog = self.progress_dialog
        if dialog is None or not isValid(dialog) or not self.fast_forward_in_progress:
            self.progress_dialog = None
            return

        dialog.setValue(completed)
        dialog.setLabelText(f"Calculating generations... {completed} / {total}")

    def on_fast_forward_finished(
        self, snapshot: Snapshot, history: object, revision: int | None = None
    ) -> None:
        if revision is not None and revision != self.engine_revision:
            return
        self.engine.restore(snapshot)
        self.fast_forward_in_progress = False

        dialog = self.progress_dialog
        self.progress_dialog = None
        if dialog is not None and isValid(dialog):
            dialog.setValue(dialog.maximum())
            dialog.close()
            dialog.deleteLater()

        if history:
            self.graph_batch_ready.emit(history)

        self.update()
        self.generation_updated.emit(self.engine.generations)

        if self.was_running_before_fast_forward:
            self.timer.start()

        self._notify(
            title="Success",
            text=f"Fast Forward has been done. ({(time.time() - self.fastforward_start):.2f}s)",
            type="success",
        )
