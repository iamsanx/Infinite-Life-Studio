from dataclasses import dataclass
from core.enginev2 import InfiniteLifeEngine
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QTabBar, QToolButton, QSizePolicy
from gui.fonts import awesome_icon

@dataclass
class Tab:
    type: str
    number: int = 1
    engine: InfiniteLifeEngine | None = None

    @property
    def closable(self) -> bool:
        return self.type != "welcome"

    @property
    def title(self) -> str:
        if self.type == "welcome":
            return "Welcome tab"
        label = {"simulation": "Simulation", "studio": "Studio"}.get(self.type)
        return f"{label} #{self.number}"

class TabsManager(QWidget):
    current_changed = Signal(object)

    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setStyleSheet("TabsManager { background: #252526; border-bottom: 1px solid #555555; }")
        self.tabs: list[Tab] = [Tab(type="welcome")]
        self.active_index = 0

        self.tab_bar = QTabBar(self)
        self.tab_bar.setTabsClosable(False)
        self.tab_bar.setMovable(False)
        self.tab_bar.setExpanding(False)
        self.tab_bar.setDrawBase(False)
        self.tab_bar.setStyleSheet("""
            QTabBar { background: transparent; }
            QTabBar::tab {
                color: #eeeeee;
                background: #252526;
                border-right: 1px solid #555555;
                padding: 7px 9px;
                min-width: 0;
                font-size: 11px;
            }
            QTabBar::tab:selected { background: #333333; }
            QTabBar::tab:hover:!selected { background: #2d2d2d; }
            QToolButton { color: #ffc0cb; background: transparent; border: 0; padding: 0 2px; }
            QToolButton:hover { color: #ffffff; }
        """)
        self.tab_bar.addTab(awesome_icon("fa6s.house", "#eeeeee"), self.tabs[0].title)
        self.tab_bar.currentChanged.connect(self._on_current_changed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.tab_bar, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)

    @property
    def current(self) -> Tab:
        return self.tabs[self.active_index]

    def select(self, index: int) -> Tab:
        if not 0 <= index < len(self.tabs):
            raise IndexError(f"Tab index {index} is out of range.")
        self.tab_bar.setCurrentIndex(index)
        self.active_index = index
        return self.current

    def _on_current_changed(self, index: int) -> None:
        if 0 <= index < len(self.tabs):
            self.active_index = index
            self.current_changed.emit(self.current)

    def add(self, type: str):
        last = next((item for item in reversed(self.tabs) if item.type == type), None)
        number = last.number + 1 if last else 1
        tab = Tab(type=type, number=number, engine=InfiniteLifeEngine(editing=type == "studio"))
        self.tabs.append(tab)
        index = self.tab_bar.addTab(self._icon(type), tab.title)
        self._add_close_button(index, tab)
        self.select(index)
        return tab

    def _icon(self, tab_type: str):
        name = "fa6s.house" if tab_type == "welcome" else (
            "fa6s.circle-play" if tab_type == "simulation" else "fa6s.pen-to-square"
        )
        return awesome_icon(name, "#eeeeee")

    def _add_close_button(self, index: int, tab: Tab) -> None:
        if not tab.closable:
            return
        button = QToolButton(self.tab_bar)
        button.setText("×")
        # Keep the close button's font in point units. A pixel-sized stylesheet
        # font can have pointSize() == -1, which Qt mishandles during hover.
        font = button.font()
        font.setPointSize(14)
        button.setFont(font)
        button.clicked.connect(lambda checked=False, item=tab: self.close_tab(item))
        self.tab_bar.setTabButton(index, QTabBar.ButtonPosition.RightSide, button)

    def rename(self, tab: Tab, new_type: str) -> None:
        if tab not in self.tabs:
            raise ValueError("Tab does not belong to this manager.")
        tab.type = new_type
        index = self.tabs.index(tab)
        self.tab_bar.setTabText(index, tab.title)
        self.tab_bar.setTabIcon(index, self._icon(tab.type))

    def close(self, type: str, number: int):
        searched = next((item for item in self.tabs if item.type == type and item.number == number), None)
        if searched is None:
            raise ValueError(f"Tab #{number} ({type}) is not found.")
        self._remove(searched)

    def _remove(self, tab: Tab) -> None:
        index = self.tabs.index(tab)
        self.tabs.remove(tab)
        if not self.tabs:
            self.tabs.append(Tab(type="welcome"))
        if index < self.active_index:
            self.active_index -= 1
        elif index == self.active_index:
            self.active_index = min(index, len(self.tabs) - 1)
        signals_were_blocked = self.tab_bar.blockSignals(True)
        self.tab_bar.removeTab(index)
        self.tab_bar.setCurrentIndex(self.active_index)
        self.tab_bar.blockSignals(signals_were_blocked)
        self.current_changed.emit(self.current)

    def close_tab(self, tab: Tab) -> None:
        if not tab.closable:
            raise ValueError("The welcome tab cannot be closed.")
        self._remove(tab)

    def close_at(self, index: int) -> Tab:
        tab = self.tabs[index]
        self.close_tab(tab)
        return tab
