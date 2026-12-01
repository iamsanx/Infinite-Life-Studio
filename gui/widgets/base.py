from PySide6.QtWidgets import QWidget, QMainWindow
from PySide6.QtGui import QPainter, QColor
from PySide6.QtSvg import QSvgRenderer

from PySide6.QtCore import Qt, QRectF
from core.engine import InfiniteLifeEngine

import numpy as np

from pathlib import Path

base = Path(__file__).resolve().parents[2]
svg = base / "assets" / "images" / "logo.svg"

class BaseGridWidget(QWidget):
    """
    Shared viewport widget for rendering and navigating an Infinite Life Studio grid.

    This base class centralizes the responsibilities that are common to the
    simulation and editor views:
    - drawing the background, logo, grid lines, and alive cells
    - storing camera and zoom state
    - converting between screen, world, and grid coordinates
    - centering the camera on the current living area
    - handling common navigation interactions such as zoom and right-drag pan

    It intentionally does not manage simulation timing or mode-specific tools.
    Subclasses are expected to provide their own behavior for ticking, editing,
    fast-forwarding, shortcuts, and any UI state that should temporarily disable
    interactions through interactions_enabled().
    """

    def __init__(self, engine: InfiniteLifeEngine, window: QMainWindow) -> None:
        super().__init__()

        self.window = window
        
        self.engine = engine
        
        self.cell_size = 8
        self.max_cell_size = 40
        self.min_cell_size = 2
        
        self.camera = (0,0)
        self.drag = False
        self.last_mouse_position = (0,0)
        
        self.grid_lines = True
        self.color = 255, 192, 203
        self.logo_renderer = QSvgRenderer(str(svg))

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

        self.center_on_activity()

    def interactions_enabled(self) -> bool:
        return True


    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        
        painter.fillRect(self.rect(), QColor(30, 30, 30))

        if self.logo_renderer.isValid():
            painter.save()
            painter.setOpacity(0.08) 
            
            view_box = self.logo_renderer.viewBox()

            ratio = view_box.width() / view_box.height()
            target_height = 400
            logo_height = target_height
            logo_width = logo_height * ratio
            
            x = (self.width() - logo_width) / 2
            y = (self.height() - logo_height) / 2
            
            self.logo_renderer.render(painter, QRectF(x, y, logo_width, logo_height))
            
            painter.restore()

        self.draw_grid_lines(painter)
        self.draw_cells(painter)

    def draw_grid_lines(self, painter: QPainter) -> None:
        if self.cell_size < 3: # do not draw grid lines if cells are too small
            return
        
        if not self.grid_lines: # do not draw grid lines if option is disabled
            return

        painter.setPen(QColor(50, 50, 50))
        
        w = self.width()
        h = self.height()
        
        offset_x = - (self.camera[0] * self.cell_size % self.cell_size)
        offset_y = - (self.camera[1] * self.cell_size % self.cell_size)
        
        x = offset_x
        while x < w:
            painter.drawLine(int(x), 0, int(x), h)
            x += self.cell_size
            
        y = offset_y
        while y < h:
            painter.drawLine(0, int(y), w, int(y))
            y += self.cell_size

    def draw_cells(self, painter: QPainter) -> None:
        x_start_idx = int(self.camera[0] - self.engine.offset_x)
        y_start_idx = int(self.camera[1] - self.engine.offset_y)
        
        num_cols = int(self.width() / self.cell_size) + 2
        num_rows = int(self.height() / self.cell_size) + 2

        h, w = self.engine.grid.shape
        x1 = max(0, min(w, x_start_idx))
        x2 = max(0, min(w, x_start_idx + num_cols))
        y1 = max(0, min(h, y_start_idx))
        y2 = max(0, min(h, y_start_idx + num_rows))

        visible_chunk = self.engine.grid[y1:y2, x1:x2]
        local_y, local_x = np.where(visible_chunk == 1)

        painter.setBrush(QColor(*self.color))
        painter.setPen(Qt.NoPen)

        for y, x in zip(local_y, local_x):
            world_x = x + x1 + self.engine.offset_x
            world_y = y + y1 + self.engine.offset_y

            screen_x = (world_x - self.camera[0]) * self.cell_size
            screen_y = (world_y - self.camera[1]) * self.cell_size

            painter.drawRect(
                int(screen_x), int(screen_y), 
                max(1, int(self.cell_size - 1)), 
                max(1, int(self.cell_size - 1))
            )

    def world_to_grid(self, world_x: int, world_y: int) -> tuple[int, int]:
        grid_x = int(world_x - self.engine.offset_x)
        grid_y = int(world_y - self.engine.offset_y)
        return grid_x, grid_y

    def world_to_screen(self, world_x: int, world_y: int) -> tuple[int, int]:
        screen_x = int((world_x - self.camera[0]) * self.cell_size)
        screen_y = int((world_y - self.camera[1]) * self.cell_size)
        return screen_x, screen_y

    def screen_to_world(self, screen_x: int, screen_y: int) -> tuple[int, int]:
        world_x = (screen_x / self.cell_size) + self.camera[0]
        world_y = (screen_y / self.cell_size) + self.camera[1]
        
        return int(world_x), int(world_y)
    
    def grid_to_world(self, grid_x: int, grid_y: int) -> tuple[int, int]:
        world_x = grid_x + self.engine.offset_x
        world_y = grid_y + self.engine.offset_y
        return world_x, world_y

    def center_on_activity(self) -> None:
        alive_cells = np.argwhere(self.engine.grid == 1)
        
        if alive_cells.size == 0:
            return

        min_y, min_x = alive_cells.min(axis=0)
        max_y, max_x = alive_cells.max(axis=0)
        
        world_min_x, world_min_y = self.grid_to_world(min_x, min_y)
        world_max_x, world_max_y = self.grid_to_world(max_x, max_y)
        
        center_world_x = (world_min_x + world_max_x) / 2
        center_world_y = (world_min_y + world_max_y) / 2
        
        width_in_cells = self.width() / self.cell_size
        height_in_cells = self.height() / self.cell_size
        
        new_camera_x = center_world_x - (width_in_cells / 2)
        new_camera_y = center_world_y - (height_in_cells / 2)
        
        self.camera = (new_camera_x, new_camera_y)
        self.update()

    def wheelEvent(self, event):
        if not self.interactions_enabled():
            return
        
        mouse_pos = event.position()
        
        world_x_before = (mouse_pos.x() / self.cell_size) + self.camera[0]
        world_y_before = (mouse_pos.y() / self.cell_size) + self.camera[1]
        
        zoom_factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        new_cell_size = self.cell_size * zoom_factor
        
        if self.min_cell_size <= new_cell_size <= self.max_cell_size:
            self.cell_size = new_cell_size

            new_world_x_under_mouse = (mouse_pos.x() / self.cell_size) + self.camera[0]
            new_world_y_under_mouse = (mouse_pos.y() / self.cell_size) + self.camera[1]

            self.camera = (
                self.camera[0] + (world_x_before - new_world_x_under_mouse),
                self.camera[1] + (world_y_before - new_world_y_under_mouse)
            )

            self.update()
    
    def mousePressEvent(self, event):
        if not self.interactions_enabled():
            return

        if event.button() == Qt.RightButton:
            self.last_mouse_position = event.pos()
            self.drag = True

    def mouseMoveEvent(self, event):
        if not self.interactions_enabled():
            return

        if self.drag:
            delta = event.pos() - self.last_mouse_position
            self.last_mouse_position = event.pos()

            rows_to_move = delta.y() / self.cell_size
            cols_to_move = delta.x() / self.cell_size

            self.camera = (
                self.camera[0] - cols_to_move,
                self.camera[1] - rows_to_move
            )
            
            self.update()

    def mouseReleaseEvent(self, event):
        if not self.interactions_enabled():
            return

        if event.button() == Qt.RightButton:
            self.drag = False

    def set_grid_lines(self, enabled: bool) -> None:
        self.grid_lines = enabled
        self.update()
