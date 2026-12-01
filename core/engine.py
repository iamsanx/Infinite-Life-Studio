from typing import Tuple, Optional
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

    def extract_pattern(self) -> Optional[npt.NDArray[np.uint8]]:
        bounds = self._find_living_bounds()
        if bounds is None:
            return None

        min_y, max_y, min_x, max_x = bounds
        return self.grid[min_y:max_y + 1, min_x:max_x + 1].copy()

    def has_living_cells(self) -> bool:
        return bool(np.any(self.grid))

    def count_living_cells(self) -> int:
        return self._living_count
