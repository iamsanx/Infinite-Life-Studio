from . import InfiniteLifeView

from ...widgets.sidebars.simulation import SimulationSidebarWidget
from ...widgets.sidebars.editor import EditorSidebarWidget

from PySide6.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame
from PySide6.QtGui import QIcon
from PySide6.QtCore import Qt

class SimulationSidebar(InfiniteLifeView):
    def create(self):
        sidebar = SimulationSidebarWidget(self.parent)
        sidebar.seed_entered.connect(self.parent.on_seed_entered)
        sidebar.editor_mode_requested.connect(self.parent.enter_editor_mode)
        sidebar.keep_all_cells_toggled.connect(self.parent.handle_keep_checkbox)
        sidebar.reset_requested.connect(self.parent.handle_reset_requested)
        return sidebar

class EditorSidebar(InfiniteLifeView):
    def create(self):
        return EditorSidebarWidget(self.parent)