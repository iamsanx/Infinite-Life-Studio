from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt
from typing import Optional
from pathlib import Path
from core.engine import InfiniteLifeEngine
from gui.widgets.life import LifeWidget
from gui.widgets.editor.main import EditorWidget
from models.snapshot import Snapshot

from gui.widgets.sidebar import SidebarWidget 
from gui.widgets.editor.sidebar import EditorSidebarWidget
from gui.systems.toast import ToastManager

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

        self.life_view = self._create_placeholder_view()
        self.main_layout.addWidget(self.life_view)

        self.toast_manager = ToastManager(self)
        self.toast_manager.resize(self.size())
        self.toast_manager.show()
        self.toast_manager.raise_()

    def resizeEvent(self, event):
        self.toast_manager.setGeometry(self.rect())
        super().resizeEvent(event)

    def _create_placeholder_view(self) -> QFrame:
        placeholder = QFrame()
        placeholder.setStyleSheet("background-color: #1a1a1a; border: none;")

        layout = QVBoxLayout(placeholder)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)

        self.config_label = QLabel("Configure the seed in the sidebar or create a custom map using editor mode to start !")
        self.config_label.setAlignment(Qt.AlignCenter)
        self.config_label.setStyleSheet("color: #888888; font-size: 16px; background-color: transparent;")
        layout.addWidget(self.config_label)

        return placeholder

    def _create_simulation_sidebar(self) -> SidebarWidget:
        sidebar = SidebarWidget()
        sidebar.seed_entered.connect(self.on_seed_entered)
        sidebar.editor_mode_requested.connect(self.enter_editor_mode)
        sidebar.keep_all_cells_toggled.connect(self.handle_keep_checkbox)
        sidebar.reset_requested.connect(self.handle_reset_requested)
        return sidebar

    def _bind_simulation_sidebar(self, sidebar: SidebarWidget, life_widget: LifeWidget) -> None:
        life_widget.generation_updated.connect(sidebar.update_generation_label)

        sidebar.toggle_pause_requested.connect(life_widget.toggle_pause)
        sidebar.center_camera_requested.connect(life_widget.center_on_activity)
        sidebar.fast_forward_requested.connect(life_widget.perform_fast_forward)
        sidebar.grid_lines_toggled.connect(life_widget.set_grid_lines)
        sidebar.rewind_requested.connect(self.handle_rewind_requested)
        sidebar.speed_change_requested.connect(life_widget.change_speed)
        sidebar.speed_slider.setEnabled(True)

    def _create_editor_sidebar(self) -> EditorSidebarWidget:
        return EditorSidebarWidget()

    def _bind_editor_sidebar(self, sidebar: EditorSidebarWidget, editor_widget: EditorWidget) -> None:
        sidebar.center_camera_requested.connect(editor_widget.center_on_activity)
        sidebar.grid_lines_toggled.connect(editor_widget.set_grid_lines)
        sidebar.editor_mode_exited.connect(self.exit_editor_mode)
        sidebar.pattern_load_requested.connect(editor_widget.load_pattern)
        sidebar.export_and_start_requested.connect(editor_widget.export_and_start_pattern)
        sidebar.export_requested.connect(editor_widget.export_pattern)
        sidebar.eraser_requested.connect(editor_widget.toggle_eraser)
        sidebar.reset_requested.connect(editor_widget.reset_grid)
        editor_widget.pattern_exported_and_started.connect(self.start_simulation_with_pattern)

    def _replace_life_view(self, new_widget: QWidget) -> None:
        old_life_view = self.life_view
        self.main_layout.replaceWidget(old_life_view, new_widget)
        old_life_view.deleteLater()
        self.life_view = new_widget

    def _replace_sidebar(self, new_sidebar: QWidget) -> None:
        old_sidebar = self.sidebar
        self.main_layout.replaceWidget(old_sidebar, new_sidebar)
        old_sidebar.deleteLater()
        self.sidebar = new_sidebar

    def _clear_config_label(self) -> None:
        if self.config_label is not None:
            self.config_label.deleteLater()
            self.config_label = None

    def _build_current_snapshot(self) -> Optional[Snapshot]:
        if self.current_life_widget is None:
            return None

        engine = self.current_life_widget.engine

        return Snapshot(
            grid=engine.grid.copy(),
            generations=engine.generations,
            offset_x=engine.offset_x,
            offset_y=engine.offset_y,
            rewind_cache=engine.rewind_cache.copy(),
            keep_all_cells=engine.keep_all_cells,
        )

    def on_seed_entered(self, seed_value: int) -> None:
        engine = InfiniteLifeEngine(seed=seed_value)
        new_life_widget = LifeWidget(engine=engine, window=self, sidebar=self.sidebar)
        self.current_life_widget = new_life_widget

        self._bind_simulation_sidebar(self.sidebar, new_life_widget)
        self._clear_config_label()
        self._replace_life_view(new_life_widget)
            
    def handle_keep_checkbox(self, state: bool) -> None:
        if self.current_life_widget:
            self.current_life_widget.engine.keep_all_cells = state

    def handle_reset_requested(self) -> None:
        if self.current_life_widget and not self.editing:
            self._replace_life_view(self._create_placeholder_view())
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

        snapshot = self._build_current_snapshot()
        if snapshot is not None:
            engine = InfiniteLifeEngine(snapshot=snapshot, editing=True)
        else:
            engine = InfiniteLifeEngine(editing=True)

        editor_widget = EditorWidget(engine=engine, window=self)
        
        self.editor_sidebar = self._create_editor_sidebar()
        self._bind_editor_sidebar(self.editor_sidebar, editor_widget)

        self._replace_sidebar(self.editor_sidebar)
        self._replace_life_view(editor_widget)
        self.current_life_widget = editor_widget
        self.editing = True
        
        self._clear_config_label()
        
    def exit_editor_mode(self, engine: Optional[InfiniteLifeEngine] = None) -> None:
        if not self.editing:
            self.toast_manager.add_toast(
                title="Action unavailable",
                text="Editor mode is not currently open.",
                type="warning",
            )
            return 
        
        self.editing = False
        old_life_view = self.life_view

        new_sidebar = self._create_simulation_sidebar()
        self._replace_sidebar(new_sidebar)

        if engine is not None:
            new_life_widget = LifeWidget(engine=engine, window=self, sidebar=self.sidebar)
            self.current_life_widget = new_life_widget

            self._bind_simulation_sidebar(self.sidebar, new_life_widget)

            self._replace_life_view(new_life_widget)
        else:
            self._replace_life_view(self._create_placeholder_view())
            self.current_life_widget = None

        self.main_layout.update()
        self.editing = False
    
    def start_simulation_with_pattern(self, pattern: np.ndarray) -> None:
        engine = InfiniteLifeEngine(initial_grid=pattern)
        engine.running = True
        self.exit_editor_mode(engine)
