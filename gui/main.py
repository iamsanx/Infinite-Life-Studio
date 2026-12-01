from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout
from PySide6.QtGui import QIcon
from typing import Optional
from pathlib import Path
from core.enginev2 import InfiniteLifeEngine
from gui.widgets.life import LifeWidget
from gui.widgets.editor.main import EditorWidget

from gui.widgets.sidebars.simulation import SimulationSidebarWidget
from gui.widgets.sidebars.editor import EditorSidebarWidget

from gui.systems.toast import ToastManager
from gui.systems.tabs import TabsManager

from gui.ui.views.welcome import WelcomeView

from models.snapshot import Snapshot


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

        self.tabs_manager = TabsManager()

        self.main_layout = QHBoxLayout()
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.tabs_manager.current_changed.connect(self._render_tab)

        self.sidebar = None
        self.life_view = WelcomeView(self)
        self.life_view.seed_entered.connect(self._open_simulation_tab)
        self.life_view.editor_mode_requested.connect(self._open_studio_tab)
        self.main_layout.addWidget(self.life_view)

        app_layout = QVBoxLayout()
        app_layout.setContentsMargins(0, 0, 0, 0)
        app_layout.setSpacing(0)
        app_layout.addWidget(self.tabs_manager)
        app_layout.addLayout(self.main_layout, 1)
        central_widget.setLayout(app_layout)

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

    def _add_tab(self, tab_type: str):
        return self.tabs_manager.add(tab_type)

    def _open_simulation_tab(self, seed_value: int) -> None:
        tab = self._add_tab("simulation")
        tab.engine.from_seed(seed=seed_value)
        self._render_tab(tab)

    def _open_studio_tab(self) -> None:
        self._add_tab("studio")

    def _render_tab(self, tab) -> None:
        desired = {"welcome": WelcomeView, "simulation": LifeWidget, "studio": EditorWidget}[tab.type]

        if not isinstance(self.life_view, desired):
            self.main_layout.removeWidget(self.life_view)
            self.life_view.deleteLater()
            if tab.type == "welcome":
                self.life_view = WelcomeView(self)
                self.life_view.seed_entered.connect(self._open_simulation_tab)
                self.life_view.editor_mode_requested.connect(self._open_studio_tab)
            elif tab.type == "simulation":
                self.life_view = LifeWidget(engine=tab.engine)
            else:
                self.life_view = EditorWidget(engine=tab.engine)
            self.main_layout.addWidget(self.life_view, 1)
        elif tab.engine is not None and isinstance(self.life_view, (LifeWidget, EditorWidget)):
            self.life_view.set_engine(tab.engine)

        self._set_active_sidebar(tab.type)
        if tab.type == "simulation":
            self.sidebar.bind_simulation(self.life_view, tab.number)
        elif tab.type == "studio":
            self.sidebar.bind_editor(self.life_view, tab.number)
        self.current_life_widget = self.life_view if isinstance(self.life_view, (LifeWidget, EditorWidget)) else None
        self.editing = tab.type == "studio"

    def _set_active_sidebar(self, tab_type: str) -> None:
        sidebar_type = None if tab_type == "welcome" else (EditorSidebarWidget if tab_type == "studio" else SimulationSidebarWidget)
        if (self.sidebar is None and sidebar_type is None) or (
            self.sidebar is not None and type(self.sidebar) is sidebar_type
        ):
            return
        if self.sidebar is not None:
            self.main_layout.removeWidget(self.sidebar)
            self.sidebar.deleteLater()
            self.sidebar = None
        if sidebar_type is EditorSidebarWidget:
            self.sidebar = self._create_editor_sidebar(self.life_view)
        elif sidebar_type is SimulationSidebarWidget:
            self.sidebar = self._create_simulation_sidebar()
            if isinstance(self.life_view, LifeWidget):
                self._connect_simulation(self.sidebar, self.life_view)
        if self.sidebar is not None:
            self.main_layout.insertWidget(0, self.sidebar)

    def _create_simulation_sidebar(self) -> SimulationSidebarWidget:
        sidebar = SimulationSidebarWidget(self)
        sidebar.editor_mode_requested.connect(self.enter_editor_mode)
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
        life_widget.playback_changed.connect(sidebar.refresh_pause_button)

        sidebar.toggle_pause_requested.connect(life_widget.toggle_pause)
        sidebar.toggle_pause_requested.connect(sidebar.refresh_pause_button)
        sidebar.center_camera_requested.connect(life_widget.center_on_activity)
        sidebar.fast_forward_requested.connect(life_widget.perform_fast_forward)

    def _create_editor_sidebar(self, editor_widget: EditorWidget) -> EditorSidebarWidget:
        sidebar = EditorSidebarWidget(self)
        sidebar.center_camera_requested.connect(editor_widget.center_on_activity)
        sidebar.grid_lines_toggled.connect(editor_widget.set_grid_lines)
        sidebar.coordinate_axes_toggled.connect(editor_widget.set_coordinate_axes)
        sidebar.editor_mode_exited.connect(self.exit_editor_mode)
        sidebar.pattern_load_requested.connect(editor_widget.load_pattern)
        sidebar.export_and_start_requested.connect(editor_widget.export_and_start_pattern)
        sidebar.export_requested.connect(editor_widget.export_pattern)
        sidebar.formula_trace_requested.connect(editor_widget.trace_formula)
        sidebar.formula_tool_requested.connect(editor_widget.set_formula_tool)
        sidebar.eraser_requested.connect(editor_widget.toggle_eraser)
        sidebar.draw_requested.connect(lambda: editor_widget.set_eraser(False))
        editor_widget.tool_changed.connect(sidebar.sync_tools)
        sidebar.reset_requested.connect(editor_widget.reset_grid)

        editor_widget.pattern_exported_and_started.connect(self.start_simulation_with_pattern)
        editor_widget.notification_requested.connect(self._show_notification)
        return sidebar

    def handle_reset_requested(self) -> None:
        if self.current_life_widget and not self.editing:
            self.tabs_manager.current.engine.reset()
            self.current_life_widget.update()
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
        self.sidebar.refresh_pause_button()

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
            else Snapshot(chunks={}, generations=0, rewind_chunks={}, rewind_generations=0)
        )
        engine = InfiniteLifeEngine(editing=True)
        engine.from_snapshot(snapshot=snapshot)
        tab = self.tabs_manager.current
        self.tabs_manager.rename(tab, "studio")
        tab.engine = engine
        self._render_tab(tab)
        
    def exit_editor_mode(self, engine: Optional[InfiniteLifeEngine] = None) -> None:
        if not self.editing:
            self.toast_manager.add_toast(
                title="Action unavailable",
                text="Editor mode is not currently open.",
                type="warning",
            )
            return 
        
        tab = self.tabs_manager.current
        self.tabs_manager.rename(tab, "simulation")
        if engine is not None:
            tab.engine = engine
        elif tab.engine is None:
            tab.engine = InfiniteLifeEngine()
        self._render_tab(tab)
    
    def start_simulation_with_pattern(self, snapshot: Snapshot) -> None:
        engine = InfiniteLifeEngine()
        engine.restore(snapshot)
        engine.running = True
        self.exit_editor_mode(engine)
