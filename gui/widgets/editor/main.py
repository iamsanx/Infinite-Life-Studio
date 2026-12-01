import random
import numpy as np

from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget
from PySide6.QtCore import QTimer, Qt, Signal, QPoint, QPointF
from PySide6.QtGui import QPainter, QColor, QMouseEvent

from core.engine import InfiniteLifeEngine
from core.ifst_helper import IFSTHelper
from gui.widgets.base import BaseGridWidget

class EditorWidget(BaseGridWidget):
    """
    Interactive pattern editor for Infinite Life Studio.

    EditorWidget extends BaseGridWidget with editing tools built on top of
    the shared grid viewport. It is responsible for the workflow around:
    - placing and removing cells manually
    - previewing, rotating, and placing imported patterns
    - exporting the current selection as an .ifst pattern
    - optionally running the edited pattern as a simulation

    Rendering, camera movement, zoom, coordinate conversions, and right-drag
    panning are delegated to BaseGridWidget, so this class can focus on
    editor-specific state and interactions.
    """
    generation_updated = Signal(int)
    pattern_exported_and_started = Signal(np.ndarray)
    notification_requested = Signal(str, str, str, int)

    def __init__(self, engine: InfiniteLifeEngine, parent: QWidget = None) -> None:
        super().__init__(engine=engine, parent=parent)
        self.running = False

        self.left_drag = False
        self.last_edited_cell = (-1, -1)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(50)

        self.pending_pattern = None
        self.erasing = False

    def _notify(self, title: str, text: str, type: str = "info", duration: int = 3000) -> None:
        self.notification_requested.emit(title, text, type, duration)

    def tick(self) -> None:
        if self.running:
            self.engine.step()
            self.generation_updated.emit(self.engine.generations)
            self.update()

    def toggle_pause(self) -> None:
        self.running = not self.running

    def paintEvent(self, event):
        super().paintEvent(event)

        painter = QPainter(self)

        if self.pending_pattern is not None:
            self.draw_pending_pattern(painter)

        if self.erasing:
            self.draw_eraser(painter)

    def center_on_activity(self) -> None:
        if random.randint(1, 6) == 1: # 1/6 chance of displaying this popup
            self._notify(
                title="Did you know ?",
                text="You can center the camera by using 'C' on your keyboard !",
                type="info",
            )
        super().center_on_activity()

    def draw_pending_pattern(self, painter: QPainter) -> None:
        self.setFocus() # give the focus back to the good widget after selecting a pending pattern

        h, w = self.pending_pattern.shape
        
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        world_x, world_y = self.screen_to_world(mouse_pos.x(), mouse_pos.y())
        grid_x, grid_y = self.world_to_grid(world_x, world_y)

        top_left_grid_x = grid_x - w // 2
        top_left_grid_y = grid_y - h // 2

        ghost_color = QColor(*self.color)
        ghost_color.setAlpha(128)
        painter.setBrush(ghost_color)
        painter.setPen(Qt.NoPen)

        for y in range(h):
            for x in range(w):
                if self.pending_pattern[y, x] == 1:
                    world_cell_x, world_cell_y = self.grid_to_world(top_left_grid_x + x, top_left_grid_y + y)
                    screen_cell_x, screen_cell_y = self.world_to_screen(world_cell_x, world_cell_y)
                    
                    painter.drawRect(
                        int(screen_cell_x), int(screen_cell_y),
                        max(1, int(self.cell_size - 1)),
                        max(1, int(self.cell_size - 1))
                    )

    def draw_eraser(self, painter: QPainter) -> None:
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        world_x, world_y = self.screen_to_world(mouse_pos.x(), mouse_pos.y())
        grid_x, grid_y = self.world_to_grid(world_x, world_y)

        eraser_size = 3
        offset = eraser_size // 2

        eraser_color = QColor(*self.color)
        eraser_color.setAlpha(128)
        painter.setBrush(eraser_color)

        for y in range(grid_y - offset, grid_y + offset + 1):
            for x in range(grid_x - offset, grid_x + offset + 1):
                world_cell_x, world_cell_y = self.grid_to_world(x, y)
                screen_cell_x, screen_cell_y = self.world_to_screen(world_cell_x, world_cell_y)

                painter.drawRect(
                    int(screen_cell_x), int(screen_cell_y),
                    max(1, int(self.cell_size - 1)),
                    max(1, int(self.cell_size - 1))
                )
    
    def place_pending_pattern(self, screen_pos: QPoint) -> None:
        h, w = self.pending_pattern.shape
        world_x, world_y = self.screen_to_world(screen_pos.x(), screen_pos.y())
        grid_x, grid_y = self.world_to_grid(world_x, world_y)

        top_left_grid_x = grid_x - w // 2
        top_left_grid_y = grid_y - h // 2

        for y in range(h):
            for x in range(w):
                target_grid_x = top_left_grid_x + x
                target_grid_y = top_left_grid_y + y
                
                if 0 <= target_grid_x < self.engine.grid.shape[1] and 0 <= target_grid_y < self.engine.grid.shape[0]:
                    if self.pending_pattern[y, x] == 1:
                        self.engine.grid[target_grid_y, target_grid_x] = 1
        
        self.update()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Space:
            self.toggle_pause()
        
        elif event.key() == Qt.Key_C:
            self.center_on_activity()

        elif event.key() == Qt.Key_R:
            if self.pending_pattern is not None:
                self.rotate_pending_pattern()

        elif event.key() == Qt.Key_E:
            self.toggle_eraser()
    
    def mousePressEvent(self, event):
        if event.button() == Qt.RightButton:
            super().mousePressEvent(event)

        if event.button() == Qt.LeftButton:
            self.left_drag = True
            if self.pending_pattern is not None:
                self.place_pending_pattern(event.pos())
                self.pending_pattern = None
                self.setCursor(Qt.ArrowCursor)
            else:
                self.toggle_cell(event)

    def mouseMoveEvent(self, event):
        if self.pending_pattern is not None:
            self.update()
            return
        
        if self.erasing:
            self.update()

        if self.drag:
            super().mouseMoveEvent(event)
        
        if self.left_drag and self.pending_pattern is None:
            if self.erasing:
                self.erase_area(event.position())
            else:
                self.toggle_cell(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.RightButton:
            super().mouseReleaseEvent(event)
        
        if event.button() == Qt.LeftButton:
            self.left_drag = False
            self.last_edited_cell = (-1, -1)

    def toggle_cell(self, event: QMouseEvent) -> None:
        world_x, world_y = self.screen_to_world(event.position().x(), event.position().y())
        grid_x, grid_y = self.world_to_grid(world_x, world_y)

        if 0 <= grid_x < self.engine.grid.shape[1] and 0 <= grid_y < self.engine.grid.shape[0]:
            if (grid_x, grid_y) != self.last_edited_cell:
                self.engine.grid[grid_y, grid_x] = 1 - self.engine.grid[grid_y, grid_x]
                self.last_edited_cell = (grid_x, grid_y)
                self.update()

    def erase_area(self, screen_pos: QPointF) -> None:
        world_x, world_y = self.screen_to_world(screen_pos.x(), screen_pos.y())
        grid_x, grid_y = self.world_to_grid(world_x, world_y)

        eraser_size = 3
        offset = eraser_size // 2

        changed = False

        for y in range(grid_y - offset, grid_y + offset + 1):
            for x in range(grid_x - offset, grid_x + offset + 1):
                if 0 <= y < self.engine.grid.shape[0] and 0 <= x < self.engine.grid.shape[1]:
                    if self.engine.grid[y, x] == 1:
                        self.engine.grid[y, x] = 0
                        changed = True # optimize to refresh only if a cell has changed
        
        if changed:
            self.update()

    def load_pattern(self, pattern_path: str) -> None:
        self.pending_pattern = IFSTHelper(pattern_path).grid
        self.setCursor(Qt.CrossCursor)
        self.update()
        self._notify(
            title="Info",
            text="You can rotate the pattern by pressing 'R' as many time as you want.",
            type="info",
        )

    def export_and_start_pattern(self) -> None:
        pattern = self.engine.extract_pattern()
        if pattern is None:
            self._notify(
                title="Action unavailable",
                text="Add at least one living cell before starting the simulation.",
                type="warning",
            )
            return
        
        self.pattern_exported_and_started.emit(pattern)

    def export_pattern(self) -> None:
        pattern = self.engine.extract_pattern()
        if pattern is None:
            QMessageBox.warning(self, "No Cells", "No alive cells to export!")
            return

        helper = IFSTHelper(from_grid=pattern)

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save the pattern",
            "my_pattern.ifst",
            "Infinite Life Studio File (*.ifst)"
        )

        if file_path:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(helper.converted)

            self._notify(
                title="Success",
                text=f"The pattern has been saved to {file_path}",
                type="success",
            )

    def toggle_eraser(self) -> None:
        self.erasing = not self.erasing
        self.setCursor(Qt.CrossCursor if self.erasing else Qt.ArrowCursor)
        self.update()

        if random.randint(1, 6) == 1: # 1/6 chance of displaying this popup
            self._notify(
                title="Did you know ?",
                text="You can toggle eraser by using 'E' on your keyboard !",
                type="info",
            )

    def reset_grid(self) -> None:
        self.running = False
        
        self.engine.reset()
        
        h, w = self.engine.grid.shape
        self.camera = (w/2, h/2)
        
        self.update()
        
        self.generation_updated.emit(0)
        
        self._notify(title="Success", text="The grid has been reset.", type="success")
    
    def rotate_pending_pattern(self) -> None:
        self.pending_pattern = np.rot90(self.pending_pattern)
        self.update()
