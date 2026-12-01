from typing import Tuple, Optional
from numba import jit

import numpy as np
import numpy.typing as npt

from models.snapshot import Snapshot

@jit(nopython=True) # numba usage for better perfomances during simulation (thanks a lot to this package!!!)
def compute_next_grid(grid):
    rows, cols = grid.shape
    new_grid = np.zeros((rows, cols), dtype=np.uint8)
    
    for r in range(1, rows - 1):
        for c in range(1, cols - 1):

            neighbors = (
                grid[r-1, c-1] + grid[r-1, c] + grid[r-1, c+1] +
                grid[r, c-1]   +                grid[r, c+1]   +
                grid[r+1, c-1] + grid[r+1, c] + grid[r+1, c+1]
            )
            
            if grid[r, c] == 1:
                if neighbors == 2 or neighbors == 3:
                    new_grid[r, c] = 1
            else:
                if neighbors == 3:
                    new_grid[r, c] = 1
    return new_grid

class InfiniteLifeEngine:
    """
    Core engine for Infinite Life Studio, implementing Conway's Game of Life.

    This engine simulates an infinite grid by dynamically expanding the NumPy array
    using padding when active cells approach the boundaries and cropping the array
    to fit the living cells plus a margin, maintaining computational efficiency.
    Calculation of the next generation is accelerated using Numba JIT compilation.

    Attributes:
        generations (int): Current generation number, incremented after each step.
        grid (np.ndarray): 2D NumPy array representing the cell states (0 or 1).
        margin (int): Number of cells to pad around the active area for expansion buffer.
        offset_x (int): Horizontal offset of the top-left corner of the grid in simulated space.
        offset_y (int): Vertical offset of the top-left corner of the grid in simulated space.
        keep_all_cells (bool): If True, disables distance-based cell killing.
        editing (bool): True if the engine is in a manual editing mode.
        rewind_cache (np.ndarray): Cached state of the grid for rewinding (updated every 100 gens).

    Methods:
        __init__(size, seed, editing, initial_grid): Initializes the engine state.
        step(): Executes one generation cycle (padding, computation, limiting, and cropping).
        fast_forward(generations, progress_callback, batch_size): Optimized generation loop for bulk simulation.
        reset(): Clears the grid and resets generation count and offsets.
        rewind(): Restores the grid state to the last cache point.
        create_snapshot(): Returns an independent copy of the current engine state.
        restore(snapshot): Restores the engine from a snapshot without sharing arrays.
        extract_pattern(): Returns the living-cell bounding box without mutating the engine.
        has_living_cells(): Reports whether at least one cell is alive.
        count_living_cells(): Returns the current number of living cells.
        _process_generation(): Applies rules to generate the next state using Numba.
        _ensure_padding(): Expands the grid if living cells reach the margins.
        _auto_crop(): Crops the grid to fit living cells and re-adds margins.
        _apply_distance_limit(): Kills cells exceeding a maximum distance from the center.
    """

    def __init__(self, size: Tuple[int, int] = (256, 256), seed: int = None, editing: bool = False, initial_grid: npt.NDArray[np.uint8] = None, snapshot: Snapshot = None):
        self.generations = 0

        self.keep_all_cells = False
        self.editing = editing

        self.margin = 64

        self.offset_x = 0
        self.offset_y = 0

        if snapshot is not None:
            self.restore(snapshot)

        elif seed is not None:
            np.random.seed(seed)
            self.grid = np.random.randint(0, 2, size=size, dtype=np.uint8)

        elif self.editing:
            self.grid = np.zeros(size, dtype=np.uint8)
            self.grid[size[0]//2, size[1]//2] = 1 # start with a single alive cell in the center
        
        elif initial_grid is not None:
            self.grid = np.pad(
                initial_grid,
                ((self.margin, self.margin),
                (self.margin, self.margin)),
                mode='constant'
            )

        else:
            self.grid = np.zeros(size, dtype=np.uint8) # we put a default empty grid, the user will have to input a seed to start the simulation

        if snapshot is None:
            self.rewind_cache = self.grid.copy()

    def _process_generation(self):
        self.grid = compute_next_grid(self.grid)
        self.generations += 1

        if self.generations % 100 == 0:
            self.rewind_cache = self.grid.copy()

    def _ensure_padding(self):
        top = self.grid[:self.margin, :]
        bottom = self.grid[-self.margin:, :]
        left = self.grid[:, :self.margin]
        right = self.grid[:, -self.margin:]

        if np.any(top) or np.any(bottom) or np.any(left) or np.any(right):

            self.grid = np.pad(
                self.grid,
                ((self.margin, self.margin),
                (self.margin, self.margin)),
                mode='constant'
            )

            self.offset_x -= self.margin
            self.offset_y -= self.margin

            return True

        return False

    
    def _auto_crop(self, pad: bool = True):
        ys, xs = np.where(self.grid == 1)

        if len(xs) == 0:
            return False

        min_x, max_x = xs.min(), xs.max()
        min_y, max_y = ys.min(), ys.max()

        self.offset_x += min_x - self.margin
        self.offset_y += min_y - self.margin

        cropped = self.grid[min_y:max_y+1, min_x:max_x+1]

        if pad:
            self.grid = np.pad(
                cropped,
                ((self.margin, self.margin),
                (self.margin, self.margin)),
                mode='constant'
            )
            
            return True

        self.grid = cropped

        return True
    
    def _apply_distance_limit(self, max_distance=1200):
        if self.keep_all_cells:
            return

        alive_y, alive_x = np.where(self.grid == 1)
        
        if alive_y.size == 0:
            return

        center_y, center_x = self.grid.shape[0] / 2, self.grid.shape[1] / 2
        
        squared_distances = (alive_x - center_x)**2 + (alive_y - center_y)**2
        
        too_far_mask = squared_distances > max_distance**2
        
        self.grid[alive_y[too_far_mask], alive_x[too_far_mask]] = 0

    def step(self):
        self._ensure_padding()
        self._process_generation()
        self._apply_distance_limit()
        self._auto_crop()

    def fast_forward(self, generations: int, progress_callback=None, history_callback=None, batch_size: int = 25):
        if generations <= 0:
            return

        batch_size = max(1, batch_size)
        start_generation = self.generations
        progress_step = max(1, generations // 100)

        for completed in range(1, generations + 1):
            self._ensure_padding()
            self._process_generation()

            if history_callback:
                history_callback(self.generations, int(np.count_nonzero(self.grid)))

            if completed % batch_size == 0 or completed == generations:
                self._apply_distance_limit()
                self._auto_crop()

            if progress_callback and (completed % progress_step == 0 or completed == generations):
                progress_callback(self.generations - start_generation, generations)

    def reset(self):
        self.generations = 0
        self.offset_x = 0
        self.offset_y = 0
        self.grid.fill(0)
        self.rewind_cache = self.grid

    def rewind(self):
        self.generations -= self.generations % 100 # Rewind to the last hundred
        self.grid = self.rewind_cache

    def create_snapshot(self) -> Snapshot:
        return Snapshot(
            grid=self.grid.copy(),
            generations=self.generations,
            offset_x=self.offset_x,
            offset_y=self.offset_y,
            rewind_cache=self.rewind_cache.copy(),
            keep_all_cells=self.keep_all_cells,
        )

    def restore(self, snapshot: Snapshot) -> None:
        self.grid = snapshot.grid.copy()
        self.generations = snapshot.generations
        self.offset_x = snapshot.offset_x
        self.offset_y = snapshot.offset_y
        self.rewind_cache = snapshot.rewind_cache.copy()
        self.keep_all_cells = snapshot.keep_all_cells

    def extract_pattern(self) -> Optional[npt.NDArray[np.uint8]]:
        alive_cells = np.argwhere(self.grid == 1)

        if alive_cells.size == 0:
            return None

        min_y, min_x = alive_cells.min(axis=0)
        max_y, max_x = alive_cells.max(axis=0)

        return self.grid[min_y:max_y + 1, min_x:max_x + 1].copy()

    def has_living_cells(self) -> bool:
        return bool(np.any(self.grid))

    def count_living_cells(self) -> int:
        return int(np.count_nonzero(self.grid))
