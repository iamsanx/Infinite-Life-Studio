from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout
from PySide6.QtGui import QIcon
from typing import Optional
from pathlib import Path
from core.engine import InfiniteLifeEngine
from gui.widgets.life import LifeWidget
from gui.widgets.editor.main import EditorWidget

from gui.widgets.sidebars.simulation import SimulationSidebarWidget
from gui.widgets.sidebars.editor import EditorSidebarWidget
from gui.systems.toast import ToastManager

from gui.ui.views.placeholder import PlaceholderView

from .utils import replace_sidebar, replace_life_view

import numpy as np

base = Path(__file__).resolve().parents[1]
icon = base / "assets" / "images" / "icon.png"

class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle("Infinite Life Studio")
        self.setWindowIcon(QIcon(str(icon)))

        self.resize(1200, 800)
        self.setStyleSheet("background-color: #1e1e1e;") 

        self.current_life_widget = None
        self.editing = False

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.sidebar = self._create_simulation_sidebar()
        self.main_layout.addWidget(self.sidebar)

        self.life_view = PlaceholderView(self)
        self.main_layout.addWidget(self.life_view)

        self.toast_manager = ToastManager(self)
        self.toast_manager.resize(self.size())
        self.toast_manager.show()
        self.toast_manager.raise_()

    def resizeEvent(self, event):
        self.toast_manager.setGeometry(self.rect())
        super().resizeEvent(event)

    def _show_notification(self, title: str, text: str, type: str, duration: int) -> None:
        self.toast_manager.add_toast(
            title=title,
            text=text,
            type=type,
            duration=duration,
        )

    def _create_simulation_sidebar(self) -> SimulationSidebarWidget:
        sidebar = SimulationSidebarWidget(self)
        sidebar.seed_entered.connect(self.on_seed_entered)
        sidebar.editor_mode_requested.connect(self.enter_editor_mode)
        sidebar.keep_all_cells_toggled.connect(self.handle_keep_checkbox)
        sidebar.reset_requested.connect(self.handle_reset_requested)
        sidebar.rewind_requested.connect(self.handle_rewind_requested)
        return sidebar

    def _connect_simulation(
        self,
        sidebar: SimulationSidebarWidget,
        life_widget: LifeWidget,
    ) -> None:
        life_widget.generation_updated.connect(sidebar.update_generation_label)
        life_widget.graph_point_added.connect(sidebar.update_graph)
        life_widget.graph_batch_ready.connect(sidebar.update_graph_batch)
        life_widget.notification_requested.connect(self._show_notification)

        sidebar.toggle_pause_requested.connect(life_widget.toggle_pause)
        sidebar.center_camera_requested.connect(life_widget.center_on_activity)
        sidebar.fast_forward_requested.connect(life_widget.perform_fast_forward)
        sidebar.grid_lines_toggled.connect(life_widget.set_grid_lines)
        sidebar.speed_change_requested.connect(life_widget.change_speed)
        sidebar.speed_slider.setEnabled(True)

    def _create_editor_sidebar(self, editor_widget: EditorWidget) -> EditorSidebarWidget:
        sidebar = EditorSidebarWidget(self)
        sidebar.center_camera_requested.connect(editor_widget.center_on_activity)
        sidebar.grid_lines_toggled.connect(editor_widget.set_grid_lines)
        sidebar.editor_mode_exited.connect(self.exit_editor_mode)
        sidebar.pattern_load_requested.connect(editor_widget.load_pattern)
        sidebar.export_and_start_requested.connect(editor_widget.export_and_start_pattern)
        sidebar.export_requested.connect(editor_widget.export_pattern)
        sidebar.eraser_requested.connect(editor_widget.toggle_eraser)
        sidebar.reset_requested.connect(editor_widget.reset_grid)

        editor_widget.pattern_exported_and_started.connect(self.start_simulation_with_pattern)
        editor_widget.notification_requested.connect(self._show_notification)
        return sidebar

    def on_seed_entered(self, seed_value: int) -> None:
        engine = InfiniteLifeEngine(seed=seed_value)
        new_life_widget = LifeWidget(engine=engine)
        self.current_life_widget = new_life_widget

        self._connect_simulation(self.sidebar, new_life_widget)
        replace_life_view(self, new_life_widget)
            
    def handle_keep_checkbox(self, state: bool) -> None:
        if self.current_life_widget:
            self.current_life_widget.engine.keep_all_cells = state

    def handle_reset_requested(self) -> None:
        if self.current_life_widget and not self.editing:
            replace_life_view(self, PlaceholderView(self))
            self.current_life_widget = None
            self.sidebar.update_generation_label(0)
            self.main_layout.update()
        elif self.editing:
            self.toast_manager.add_toast(
                title="Action unavailable",
                text="Exit editor mode before resetting the simulation view.",
                type="warning",
            )
        else:
            self.toast_manager.add_toast(
                title="Nothing to reset",
                text="Start a simulation first, then you can reset it.",
                type="warning",
            )

    def handle_rewind_requested(self) -> None:
        if self.current_life_widget is None:
            self.toast_manager.add_toast(
                title="Action unavailable",
                text="Start a simulation before using rewind.",
                type="warning",
            )
            return
        
        self.current_life_widget.engine.rewind()
        self.current_life_widget.running = False

        self.current_life_widget.update()
        self.sidebar.update_generation_label(self.current_life_widget.engine.generations)

        self.toast_manager.add_toast(title="Success", text=f"Rewind done to {self.current_life_widget.engine.generations} generations. You will now have to resume the simulation.", type="success")

    def enter_editor_mode(self) -> None:
        if self.editing:
            self.toast_manager.add_toast(
                title="Already in editor",
                text="You are already in editor mode.",
                type="info",
            )
            return

        snapshot = (
            self.current_life_widget.engine.create_snapshot()
            if self.current_life_widget is not None
            else None
        )
        engine = InfiniteLifeEngine(snapshot=snapshot, editing=True)

        editor_widget = EditorWidget(engine=engine)
        self.editor_sidebar = self._create_editor_sidebar(editor_widget)

        replace_sidebar(self, self.editor_sidebar)
        replace_life_view(self, editor_widget)
        self.current_life_widget = editor_widget
        self.editing = True
        
    def exit_editor_mode(self, engine: Optional[InfiniteLifeEngine] = None) -> None:
        if not self.editing:
            self.toast_manager.add_toast(
                title="Action unavailable",
                text="Editor mode is not currently open.",
                type="warning",
            )
            return 
        
        self.editing = False

        new_sidebar = self._create_simulation_sidebar()
        replace_sidebar(self, new_sidebar)

        if engine is not None:
            new_life_widget = LifeWidget(engine=engine)
            self.current_life_widget = new_life_widget

            self._connect_simulation(self.sidebar, new_life_widget)

            replace_life_view(self, new_life_widget)
        else:
            replace_life_view(self, PlaceholderView(self))
            self.current_life_widget = None

        self.main_layout.update()
        self.editing = False
    
    def start_simulation_with_pattern(self, pattern: np.ndarray) -> None:
        engine = InfiniteLifeEngine(initial_grid=pattern)
        engine.running = True
        self.exit_editor_mode(engine)
