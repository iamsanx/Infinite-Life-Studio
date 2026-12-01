from typing import Iterator, Tuple, Optional
from numba import jit

import numpy as np
import numpy.typing as npt

from models.snapshot import Snapshot

@jit(nopython=True) # numba usage for better perfomances during simulation (thanks a lot to this package!!!)
def compute_next_grid(grid, output):
    rows, cols = grid.shape
    output.fill(0)

    min_y = rows
    max_y = -1
    min_x = cols
    max_x = -1
    living_count = 0

    for y in range(1, rows - 1):
        for x in range(1, cols - 1):
            neighbors = (
                grid[y-1, x-1] + grid[y-1, x] + grid[y-1, x+1] +
                grid[y, x-1]   +                grid[y, x+1]   +
                grid[y+1, x-1] + grid[y+1, x] + grid[y+1, x+1]
            )

            alive = neighbors == 3 or (grid[y, x] == 1 and neighbors == 2)

            if alive:
                output[y, x] = 1
                living_count += 1
                min_y = min(min_y, y)
                max_y = max(max_y, y)
                min_x = min(min_x, x)
                max_x = max(max_x, x)

    return min_y, max_y, min_x, max_x, living_count

class InfiniteLifeEngine:
    """
    Core engine for Infinite Life Studio, implementing Conway's Game of Life.

    This engine simulates an infinite grid with two reusable NumPy buffers. The
    active area is recentered inside the existing capacity when it approaches an
    edge, and the buffers grow geometrically only when more capacity is required.
    Generation calculation and living-cell bounds are computed together by Numba.

    Attributes:
        generations (int): Current generation number, incremented after each step.
        grid (np.ndarray): 2D NumPy array representing the cell states (0 or 1).
        margin (int): Number of cells to pad around the active area for expansion buffer.
        offset_x (int): Horizontal offset of the top-left corner of the grid in simulated space.
        offset_y (int): Vertical offset of the top-left corner of the grid in simulated space.
        editing (bool): True if the engine is in a manual editing mode.
        rewind_cache (np.ndarray): Cached state of the grid for rewinding (updated every 100 gens).

    Methods:
        __init__(size, seed, editing, initial_grid): Initializes the engine state.
        step(): Executes one generation cycle.
        fast_forward(generations, progress_callback): Optimized generation loop for bulk simulation.
        reset(): Clears the grid and resets generation count and offsets.
        rewind(): Restores the grid state to the last cache point.
        create_snapshot(): Returns an independent copy of the current engine state.
        restore(snapshot): Restores the engine from a snapshot without sharing arrays.
        get_cell(world_x, world_y): Returns whether a world-space cell is alive.
        set_cell(world_x, world_y, alive): Sets a world-space cell state.
        toggle_cell(world_x, world_y): Toggles a world-space cell state.
        place_pattern(pattern, world_x, world_y): Places a pattern from its top-left corner.
        erase_area(world_x, world_y, size): Clears a square centered on a world cell.
        iter_cells_in_rect(rect): Iterates living world-space cells in a rectangle.
        get_living_bounds(): Returns the living world-space bounding rectangle.
        extract_pattern(): Returns the living-cell bounding box without mutating the engine.
        has_living_cells(): Reports whether at least one cell is alive.
        count_living_cells(): Returns the current number of living cells.
        _process_generation(): Applies rules and collects bounds using Numba.
        _maintain_capacity(): Recenters or grows the reusable buffers when needed.
    """

    def __init__(self, size: Tuple[int, int] = (256, 256), seed: int = None, editing: bool = False, initial_grid: npt.NDArray[np.uint8] = None, snapshot: Snapshot = None):
        self.generations = 0

        self.editing = editing

        self.margin = 64

        self.offset_x = 0
        self.offset_y = 0
        self._living_bounds = None
        self._living_count = 0

        if snapshot is not None:
            self.restore(snapshot)

        elif seed is not None:
            rng = np.random.RandomState(seed)
            self.grid = rng.randint(0, 2, size=size, dtype=np.uint8)

        elif self.editing:
            self.grid = np.zeros(size, dtype=np.uint8)
            self.grid[size[0]//2, size[1]//2] = 1 # start with a single alive cell in the center
        
        elif initial_grid is not None:
            pattern = np.asarray(initial_grid, dtype=np.uint8)
            height, width = pattern.shape
            rows = max(size[0], height + self.margin * 2)
            cols = max(size[1], width + self.margin * 2)
            start_y = (rows - height) // 2
            start_x = (cols - width) // 2
            self.grid = np.zeros(
                (rows, cols),
                dtype=np.uint8,
            )
            self.grid[
                start_y:start_y + height,
                start_x:start_x + width,
            ] = pattern

        else:
            self.grid = np.zeros(size, dtype=np.uint8) # we put a default empty grid, the user will have to input a seed to start the simulation

        if snapshot is None:
            self.next_grid = np.zeros_like(self.grid)
            self._refresh_living_metadata()
            self._maintain_capacity()
            self._cache_rewind_state()

    def _find_living_bounds(self) -> Optional[Tuple[int, int, int, int]]:
        occupied_rows = np.any(self.grid, axis=1)
        if not occupied_rows.any():
            return None

        occupied_columns = np.any(self.grid, axis=0)
        min_y = int(occupied_rows.argmax())
        max_y = int(len(occupied_rows) - 1 - occupied_rows[::-1].argmax())
        min_x = int(occupied_columns.argmax())
        max_x = int(len(occupied_columns) - 1 - occupied_columns[::-1].argmax())
        return min_y, max_y, min_x, max_x

    def _refresh_living_metadata(self) -> None:
        self._living_bounds = self._find_living_bounds()
        self._living_count = int(np.count_nonzero(self.grid))

    def _move_active_area(
        self,
        bounds: Tuple[int, int, int, int],
        target_shape: Tuple[int, int],
    ) -> None:
        min_y, max_y, min_x, max_x = bounds
        active_height = max_y - min_y + 1
        active_width = max_x - min_x + 1
        target_rows, target_cols = target_shape
        target_y = (target_rows - active_height) // 2
        target_x = (target_cols - active_width) // 2

        if target_shape == self.grid.shape:
            self.next_grid.fill(0)
            destination = self.next_grid
        else:
            destination = np.zeros(target_shape, dtype=np.uint8)

        destination[
            target_y:target_y + active_height,
            target_x:target_x + active_width,
        ] = self.grid[min_y:max_y + 1, min_x:max_x + 1]

        shift_y = target_y - min_y
        shift_x = target_x - min_x
        self.offset_y -= shift_y
        self.offset_x -= shift_x

        if target_shape == self.grid.shape:
            self.grid, self.next_grid = self.next_grid, self.grid
        else:
            self.grid = destination
            self.next_grid = np.zeros_like(destination)

        self._living_bounds = (
            target_y,
            target_y + active_height - 1,
            target_x,
            target_x + active_width - 1,
        )

    def _maintain_capacity(self) -> None:
        if self._living_bounds is None:
            return

        min_y, max_y, min_x, max_x = self._living_bounds
        rows, cols = self.grid.shape
        active_height = max_y - min_y + 1
        active_width = max_x - min_x + 1
        required_rows = active_height + self.margin * 2
        required_cols = active_width + self.margin * 2

        if required_rows > rows or required_cols > cols:
            target_rows = rows
            target_cols = cols
            while target_rows < required_rows:
                target_rows *= 2
            while target_cols < required_cols:
                target_cols *= 2
            self._move_active_area(self._living_bounds, (target_rows, target_cols))
            return

        near_edge = (
            min_y < self.margin
            or rows - max_y - 1 < self.margin
            or min_x < self.margin
            or cols - max_x - 1 < self.margin
        )
        if near_edge:
            self._move_active_area(self._living_bounds, self.grid.shape)

    def _ensure_safe_margin(self) -> None:
        margin = self.margin
        if (
            np.any(self.grid[:margin, :])
            or np.any(self.grid[-margin:, :])
            or np.any(self.grid[:, :margin])
            or np.any(self.grid[:, -margin:])
        ):
            self._refresh_living_metadata()
            self._maintain_capacity()

    def _process_generation(self) -> None:
        min_y, max_y, min_x, max_x, living_count = compute_next_grid(
            self.grid,
            self.next_grid,
        )
        self.grid, self.next_grid = self.next_grid, self.grid
        self.generations += 1
        self._living_count = living_count
        self._living_bounds = (
            None
            if living_count == 0
            else (min_y, max_y, min_x, max_x)
        )

    def _advance_generation(self) -> None:
        self._ensure_safe_margin()
        self._process_generation()
        self._maintain_capacity()

        if self.generations % 100 == 0:
            self._cache_rewind_state()

    def _cache_rewind_state(self) -> None:
        self.rewind_cache = self.grid.copy()
        self.rewind_generations = self.generations
        self.rewind_offset_x = self.offset_x
        self.rewind_offset_y = self.offset_y

    def step(self) -> None:
        self._advance_generation()

    def fast_forward(self, generations: int, progress_callback=None, history_callback=None):
        if generations <= 0:
            return

        start_generation = self.generations
        progress_step = max(1, generations // 100)

        for completed in range(1, generations + 1):
            self._advance_generation()

            if history_callback:
                history_callback(self.generations, self._living_count)

            if progress_callback and (completed % progress_step == 0 or completed == generations):
                progress_callback(self.generations - start_generation, generations)

    def reset(self):
        self.generations = 0
        self.offset_x = 0
        self.offset_y = 0
        self.grid.fill(0)
        self.next_grid.fill(0)
        self._living_bounds = None
        self._living_count = 0
        self._cache_rewind_state()

    def rewind(self):
        self.generations = self.rewind_generations
        self.offset_x = self.rewind_offset_x
        self.offset_y = self.rewind_offset_y
        self.grid = self.rewind_cache.copy()
        self.next_grid = np.zeros_like(self.grid)
        self._refresh_living_metadata()

    def create_snapshot(self) -> Snapshot:
        return Snapshot(
            grid=self.grid.copy(),
            generations=self.generations,
            offset_x=self.offset_x,
            offset_y=self.offset_y,
            rewind_cache=self.rewind_cache.copy(),
            rewind_generations=self.rewind_generations,
            rewind_offset_x=self.rewind_offset_x,
            rewind_offset_y=self.rewind_offset_y,
        )

    def restore(self, snapshot: Snapshot) -> None:
        self.grid = snapshot.grid.copy()
        self.generations = snapshot.generations
        self.offset_x = snapshot.offset_x
        self.offset_y = snapshot.offset_y
        self.rewind_cache = snapshot.rewind_cache.copy()
        self.rewind_generations = snapshot.rewind_generations
        self.rewind_offset_x = snapshot.rewind_offset_x
        self.rewind_offset_y = snapshot.rewind_offset_y
        self.next_grid = np.zeros_like(self.grid)
        self._refresh_living_metadata()

    def _ensure_world_rect_capacity(
        self,
        min_world_x: int,
        min_world_y: int,
        max_world_x: int,
        max_world_y: int,
    ) -> None:
        rows, cols = self.grid.shape
        safe_min_x = self.offset_x + self.margin
        safe_min_y = self.offset_y + self.margin
        safe_max_x = self.offset_x + cols - self.margin - 1
        safe_max_y = self.offset_y + rows - self.margin - 1

        if (
            min_world_x >= safe_min_x
            and min_world_y >= safe_min_y
            and max_world_x <= safe_max_x
            and max_world_y <= safe_max_y
        ):
            return

        living_bounds = self.get_living_bounds()
        if living_bounds is not None:
            living_min_x, living_min_y, living_max_x, living_max_y = living_bounds
            min_world_x = min(min_world_x, living_min_x)
            min_world_y = min(min_world_y, living_min_y)
            max_world_x = max(max_world_x, living_max_x)
            max_world_y = max(max_world_y, living_max_y)

        required_rows = max_world_y - min_world_y + 1 + self.margin * 2
        required_cols = max_world_x - min_world_x + 1 + self.margin * 2
        target_rows = rows
        target_cols = cols
        while target_rows < required_rows:
            target_rows *= 2
        while target_cols < required_cols:
            target_cols *= 2

        extra_rows = target_rows - required_rows
        extra_cols = target_cols - required_cols
        new_offset_y = min_world_y - self.margin - extra_rows // 2
        new_offset_x = min_world_x - self.margin - extra_cols // 2

        if (target_rows, target_cols) == self.grid.shape:
            self.next_grid.fill(0)
            destination = self.next_grid
        else:
            destination = np.zeros((target_rows, target_cols), dtype=np.uint8)

        if self._living_bounds is not None:
            min_y, max_y, min_x, max_x = self._living_bounds
            world_min_x = min_x + self.offset_x
            world_min_y = min_y + self.offset_y
            target_x = world_min_x - new_offset_x
            target_y = world_min_y - new_offset_y
            active_height = max_y - min_y + 1
            active_width = max_x - min_x + 1
            destination[
                target_y:target_y + active_height,
                target_x:target_x + active_width,
            ] = self.grid[min_y:max_y + 1, min_x:max_x + 1]

            self._living_bounds = (
                target_y,
                target_y + active_height - 1,
                target_x,
                target_x + active_width - 1,
            )

        if (target_rows, target_cols) == self.grid.shape:
            self.grid, self.next_grid = self.next_grid, self.grid
        else:
            self.grid = destination
            self.next_grid = np.zeros_like(destination)

        self.offset_x = new_offset_x
        self.offset_y = new_offset_y

    def get_cell(self, world_x: int, world_y: int) -> bool:
        grid_x = int(world_x) - self.offset_x
        grid_y = int(world_y) - self.offset_y
        if not (0 <= grid_x < self.grid.shape[1] and 0 <= grid_y < self.grid.shape[0]):
            return False
        return bool(self.grid[grid_y, grid_x])

    def set_cell(self, world_x: int, world_y: int, alive: bool) -> bool:
        world_x = int(world_x)
        world_y = int(world_y)
        alive = bool(alive)

        if not alive and not self.get_cell(world_x, world_y):
            return False

        if alive:
            self._ensure_world_rect_capacity(world_x, world_y, world_x, world_y)

        grid_x = world_x - self.offset_x
        grid_y = world_y - self.offset_y
        was_alive = bool(self.grid[grid_y, grid_x])
        if was_alive == alive:
            return False

        self.grid[grid_y, grid_x] = 1 if alive else 0
        if alive:
            self._living_count += 1
            if self._living_bounds is None:
                self._living_bounds = (grid_y, grid_y, grid_x, grid_x)
            else:
                min_y, max_y, min_x, max_x = self._living_bounds
                self._living_bounds = (
                    min(min_y, grid_y),
                    max(max_y, grid_y),
                    min(min_x, grid_x),
                    max(max_x, grid_x),
                )
        else:
            self._living_count -= 1
            min_y, max_y, min_x, max_x = self._living_bounds
            if self._living_count == 0:
                self._living_bounds = None
            elif grid_y in (min_y, max_y) or grid_x in (min_x, max_x):
                self._living_bounds = self._find_living_bounds()
        return True

    def toggle_cell(self, world_x: int, world_y: int) -> bool:
        return self.set_cell(world_x, world_y, not self.get_cell(world_x, world_y))

    def place_pattern(
        self,
        pattern: npt.NDArray[np.uint8],
        world_x: int,
        world_y: int,
    ) -> bool:
        pattern = np.asarray(pattern, dtype=np.uint8)
        if pattern.ndim != 2:
            raise ValueError("A pattern must be a two-dimensional array.")
        if pattern.size == 0 or not np.any(pattern):
            return False

        height, width = pattern.shape
        world_x = int(world_x)
        world_y = int(world_y)
        self._ensure_world_rect_capacity(
            world_x,
            world_y,
            world_x + width - 1,
            world_y + height - 1,
        )

        grid_x = world_x - self.offset_x
        grid_y = world_y - self.offset_y
        target = self.grid[grid_y:grid_y + height, grid_x:grid_x + width]
        normalized_pattern = pattern != 0
        changed = bool(np.any(normalized_pattern & (target == 0)))
        if changed:
            target[normalized_pattern] = 1
            self._refresh_living_metadata()
        return changed

    def erase_area(self, world_x: int, world_y: int, size: int) -> bool:
        size = int(size)
        if size <= 0:
            raise ValueError("Erase size must be greater than zero.")

        min_world_x = int(world_x) - size // 2
        min_world_y = int(world_y) - size // 2
        max_world_x = min_world_x + size - 1
        max_world_y = min_world_y + size - 1
        min_grid_x = max(0, min_world_x - self.offset_x)
        min_grid_y = max(0, min_world_y - self.offset_y)
        max_grid_x = min(self.grid.shape[1] - 1, max_world_x - self.offset_x)
        max_grid_y = min(self.grid.shape[0] - 1, max_world_y - self.offset_y)

        if min_grid_x > max_grid_x or min_grid_y > max_grid_y:
            return False

        area = self.grid[
            min_grid_y:max_grid_y + 1,
            min_grid_x:max_grid_x + 1,
        ]
        if not np.any(area):
            return False

        area.fill(0)
        self._refresh_living_metadata()
        return True

    def iter_cells_in_rect(
        self,
        rect: Tuple[int, int, int, int],
    ) -> Iterator[Tuple[int, int]]:
        min_world_x, min_world_y, max_world_x, max_world_y = rect
        min_grid_x = max(0, int(min_world_x) - self.offset_x)
        min_grid_y = max(0, int(min_world_y) - self.offset_y)
        max_grid_x = min(self.grid.shape[1] - 1, int(max_world_x) - self.offset_x)
        max_grid_y = min(self.grid.shape[0] - 1, int(max_world_y) - self.offset_y)

        if min_grid_x > max_grid_x or min_grid_y > max_grid_y:
            return

        visible = self.grid[
            min_grid_y:max_grid_y + 1,
            min_grid_x:max_grid_x + 1,
        ]
        local_y, local_x = np.nonzero(visible)
        for y, x in zip(local_y, local_x):
            yield (
                int(x + min_grid_x + self.offset_x),
                int(y + min_grid_y + self.offset_y),
            )

    def get_living_bounds(self) -> Optional[Tuple[int, int, int, int]]:
        if self._living_bounds is None:
            return None
        min_y, max_y, min_x, max_x = self._living_bounds
        return (
            min_x + self.offset_x,
            min_y + self.offset_y,
            max_x + self.offset_x,
            max_y + self.offset_y,
        )

    def extract_pattern(self) -> Optional[npt.NDArray[np.uint8]]:
        if self._living_bounds is None:
            return None

        min_y, max_y, min_x, max_x = self._living_bounds
        return self.grid[min_y:max_y + 1, min_x:max_x + 1].copy()

    def has_living_cells(self) -> bool:
        return self._living_count > 0

    def count_living_cells(self) -> int:
        return self._living_count
