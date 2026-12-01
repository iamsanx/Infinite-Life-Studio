import random
import math
import numpy as np

from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget
from PySide6.QtCore import QTimer, Qt, Signal, QPoint, QPointF
from PySide6.QtGui import QPainter, QColor, QMouseEvent, QPen

from core.enginev2 import InfiniteLifeEngine
from core.formula import trace_formula
from core.ifst import IFSTHelper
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
    pattern_exported_and_started = Signal(object)
    notification_requested = Signal(str, str, str, int)
    tool_changed = Signal(bool)

    def __init__(self, engine: InfiniteLifeEngine, parent: QWidget = None) -> None:
        super().__init__(engine=engine, parent=parent)
        self.running = False

        self.left_drag = False
        self.last_edited_cell = None
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(50)

        self.pending_pattern = None
        self.erasing = False
        self.formula_mode = False

    def _notify(self, title: str, text: str, type: str = "info", duration: int = 3000) -> None:
        self.notification_requested.emit(title, text, type, duration)

    def set_engine(self, engine: InfiniteLifeEngine) -> None:
        super().set_engine(engine)
        self.pending_pattern = None
        self.erasing = False
        self.formula_mode = False
        self.left_drag = False
        self.tool_changed.emit(False)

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

        if getattr(self.engine, "show_coordinate_axes", False):
            self.draw_coordinate_axes(painter)

        if self.pending_pattern is not None:
            self.draw_pending_pattern(painter)

        if self.erasing:
            self.draw_eraser(painter)

    def _coordinate_frame(self, x_range=None, y_range=None):
        left, top = math.floor(self.camera[0]), math.floor(self.camera[1])
        right = math.ceil(self.camera[0] + self.width() / self.cell_size) - 1
        bottom = math.ceil(self.camera[1] + self.height() / self.cell_size) - 1
        if x_range is None:
            return ((left + right) // 2, (top + bottom) // 2, 1.0, 1.0)
        sx = (x_range[1] - x_range[0]) / max(1, right - left)
        sy = (y_range[1] - y_range[0]) / max(1, bottom - top)
        return (left - x_range[0] / sx,
                top + y_range[1] / sy, sx, sy)

    def set_coordinate_axes(self, visible):
        self.engine.show_coordinate_axes = visible
        if visible and not hasattr(self.engine, "coordinate_frame"):
            self.engine.coordinate_frame = self._coordinate_frame()
        self.update()

    @staticmethod
    def _axis_step(units_per_pixel):
        target = units_per_pixel * 80
        power = 10 ** math.floor(math.log10(target))
        return next(multiplier * power for multiplier in (1, 2, 5, 10)
                    if multiplier * power >= target)

    def draw_coordinate_axes(self, painter):
        frame = getattr(self.engine, "coordinate_frame", None)
        if frame is None:
            frame = self._coordinate_frame()
        ox, oy, sx, sy = frame
        px = (ox - self.camera[0]) * self.cell_size
        py = (oy - self.camera[1]) * self.cell_size
        width, height = self.width(), self.height()
        painter.save()
        painter.setPen(QPen(QColor("#bd8995"), 1))
        font = painter.font()
        font.setPointSize(8)
        painter.setFont(font)
        metrics = painter.fontMetrics()

        def label(x, y, text):
            box = metrics.boundingRect(text).adjusted(-4, -2, 4, 2)
            box.moveTopLeft(QPoint(round(x), round(y)))
            box.moveLeft(max(2, min(box.left(), width - box.width() - 2)))
            box.moveTop(max(2, min(box.top(), height - box.height() - 2)))
            painter.fillRect(box, QColor("#252526"))
            painter.drawText(box, Qt.AlignmentFlag.AlignCenter, text)

        if 0 <= py < height:
            painter.drawLine(QPointF(0, py), QPointF(width, py))
            painter.drawLine(QPointF(width - 7, py - 4), QPointF(width - 1, py))
            painter.drawLine(QPointF(width - 7, py + 4), QPointF(width - 1, py))
            step = self._axis_step(sx / self.cell_size)
            start = math.ceil((-px / self.cell_size * sx) / step)
            end = math.floor(((width - px) / self.cell_size * sx) / step)
            for index in range(start, end + 1):
                if index == 0:
                    continue
                value = index * step
                x = px + value / sx * self.cell_size
                painter.drawLine(QPointF(x, py - 3), QPointF(x, py + 3))
                if x < width - 28:
                    label(x + 3, py + 6, f"{value:.4g}")
            label(width - 18, py - 23, "x")
        if 0 <= px < width:
            painter.drawLine(QPointF(px, 0), QPointF(px, height))
            painter.drawLine(QPointF(px - 4, 7), QPointF(px, 1))
            painter.drawLine(QPointF(px + 4, 7), QPointF(px, 1))
            step = self._axis_step(sy / self.cell_size)
            start = math.ceil(((py - height) / self.cell_size * sy) / step)
            end = math.floor((py / self.cell_size * sy) / step)
            for index in range(start, end + 1):
                if index == 0:
                    continue
                value = index * step
                y = py - value / sy * self.cell_size
                painter.drawLine(QPointF(px - 3, y), QPointF(px + 3, y))
                if y > 28:
                    label(px + 7, y + 3, f"{value:.4g}")
            label(px + 8, 3, "y")
        if 0 <= px < width and 0 <= py < height:
            label(px + 7, py + 6, "0")
        painter.restore()

    def center_on_activity(self) -> None:
        if random.randint(1, 6) == 1: # 1/6 chance of displaying this popup
            self._notify(
                title="Did you know ?",
                text="You can center the camera by using 'C' on your keyboard !",
                type="info",
            )
        super().center_on_activity()

    def draw_pending_pattern(self, painter: QPainter) -> None:
        h, w = self.pending_pattern.shape
        
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        world_x, world_y = self.screen_to_world(mouse_pos.x(), mouse_pos.y())
        top_left_world_x = world_x - w // 2
        top_left_world_y = world_y - h // 2

        ghost_color = QColor(*self.color)
        ghost_color.setAlpha(128)
        painter.setBrush(ghost_color)
        painter.setPen(Qt.NoPen)

        for y in range(h):
            for x in range(w):
                if self.pending_pattern[y, x] == 1:
                    world_cell_x = top_left_world_x + x
                    world_cell_y = top_left_world_y + y
                    screen_cell_x, screen_cell_y = self.world_to_screen(world_cell_x, world_cell_y)
                    
                    painter.drawRect(
                        int(screen_cell_x), int(screen_cell_y),
                        max(1, int(self.cell_size - 1)),
                        max(1, int(self.cell_size - 1))
                    )

    def draw_eraser(self, painter: QPainter) -> None:
        mouse_pos = self.mapFromGlobal(self.cursor().pos())
        world_x, world_y = self.screen_to_world(mouse_pos.x(), mouse_pos.y())

        eraser_size = 3
        offset = eraser_size // 2

        eraser_color = QColor(*self.color)
        eraser_color.setAlpha(128)
        painter.setBrush(eraser_color)

        for y in range(world_y - offset, world_y + offset + 1):
            for x in range(world_x - offset, world_x + offset + 1):
                screen_cell_x, screen_cell_y = self.world_to_screen(x, y)

                painter.drawRect(
                    int(screen_cell_x), int(screen_cell_y),
                    max(1, int(self.cell_size - 1)),
                    max(1, int(self.cell_size - 1))
                )
    
    def place_pending_pattern(self, screen_pos: QPoint) -> None:
        h, w = self.pending_pattern.shape
        world_x, world_y = self.screen_to_world(screen_pos.x(), screen_pos.y())
        top_left_world_x = world_x - w // 2
        top_left_world_y = world_y - h // 2
        self.engine.place_pattern(
            self.pending_pattern,
            top_left_world_x,
            top_left_world_y,
        )
        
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

        if event.button() == Qt.LeftButton and not self.formula_mode:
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
            self.last_edited_cell = None

    def toggle_cell(self, event: QMouseEvent) -> None:
        world_x, world_y = self.screen_to_world(event.position().x(), event.position().y())
        if (world_x, world_y) != self.last_edited_cell:
            self.engine.toggle_cell(world_x, world_y)
            self.last_edited_cell = (world_x, world_y)
            self.update()

    def erase_area(self, screen_pos: QPointF) -> None:
        world_x, world_y = self.screen_to_world(screen_pos.x(), screen_pos.y())
        if self.engine.erase_area(world_x, world_y, size=3):
            self.update()

    def load_pattern(self, pattern_path: str) -> None:
        self.set_eraser(False)
        self.pending_pattern = IFSTHelper(pattern_path).grid
        self.setCursor(Qt.CrossCursor)
        self.setFocus()
        self.update()
        self._notify(
            title="Info",
            text="You can rotate the pattern by pressing 'R' as many time as you want.",
            type="info",
        )

    def trace_formula(self, expression: str, domain: tuple[str, str, str, str] = ("", "", "", "")) -> None:
        min_x = math.floor(self.camera[0])
        max_x = math.ceil(self.camera[0] + self.width() / self.cell_size)
        min_y = math.floor(self.camera[1])
        max_y = math.ceil(self.camera[1] + self.height() / self.cell_size)

        try:
            x_min, x_max, y_min, y_max = domain
            x_range = None
            y_range = None
            if any((x_min, x_max, y_min, y_max)):
                if not all((x_min, x_max, y_min, y_max)):
                    raise ValueError("Set all four domain bounds.")
                x_range = (float(x_min), float(x_max))
                y_range = (float(y_min), float(y_max))

            points = trace_formula(
                expression,
                (min_x, min_y, max_x, max_y),
                self.cell_size,
                x_range,
                y_range,
            )
        except (SyntaxError, ValueError) as error:
            self._notify(
                title="Formula error",
                text=str(error),
                type="warning",
            )
            return

        if not points:
            self._notify(
                title="Nothing to trace",
                text="The formula has no points in the current view.",
                type="info",
            )
            return

        self.engine.coordinate_frame = self._coordinate_frame(x_range, y_range)
        added = sum(self.engine.set_cell(x, y, True) for x, y in points)

        self.update()
        self._notify(
            title="Formula traced",
            text=f"Added {added} cells from {expression}.",
            type="success",
        )

    def export_and_start_pattern(self) -> None:
        snapshot = self.engine.create_snapshot()

        if not snapshot.chunks:
            self._notify(
                title="Action unavailable",
                text="Add at least one living cell before starting the simulation.",
                type="warning",
            )
            return

        self.pattern_exported_and_started.emit(snapshot)

    def export_pattern(self) -> None:
        bounds = self.engine.get_living_bounds()
        pattern = self.engine.extract_pattern(bounds) if bounds is not None else None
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
            if not file_path.lower().endswith(".ifst"):
                file_path += ".ifst"
            helper.save(file_path)

            self._notify(
                title="Success",
                text=f"The pattern has been saved to {file_path}",
                type="success",
            )

    def toggle_eraser(self) -> None:
        self.set_eraser(not self.erasing)

        if random.randint(1, 6) == 1: # 1/6 chance of displaying this popup
            self._notify(
                title="Did you know ?",
                text="You can toggle eraser by using 'E' on your keyboard !",
                type="info",
            )

    def set_formula_tool(self) -> None:
        self.set_eraser(False)
        self.formula_mode = True
        self.left_drag = False
        self.last_edited_cell = None
        self.tool_changed.emit(False)

    def set_eraser(self, enabled: bool) -> None:
        self.formula_mode = False
        self.left_drag = False
        self.last_edited_cell = None
        self.erasing = enabled
        self.pending_pattern = None
        self.setCursor(Qt.CrossCursor if enabled else Qt.ArrowCursor)
        self.tool_changed.emit(enabled)
        self.update()

    def reset_grid(self) -> None:
        self.running = False
        self.set_eraser(False)
        
        self.engine.reset()
        self.update()
        
        self.generation_updated.emit(0)
        
        self._notify(title="Success", text="The grid has been reset.", type="success")
    
    def rotate_pending_pattern(self) -> None:
        self.pending_pattern = np.rot90(self.pending_pattern)
        self.update()
