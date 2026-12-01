
from typing import Iterator
from threading import local
from time import perf_counter
import numpy as np
import numpy.typing as npt
from numba import set_num_threads

from .compute import (
    compute_parallelized, compute_sequential,
    compute_chunks_parallelized, compute_chunks_sequential,
)
from models.snapshot import Snapshot


Chunk = npt.NDArray[np.uint8]
ChunkMap = dict[tuple[int, int], Chunk]
_compute_context = local()


def _apply_compute_threads(threads: int) -> None:
    if getattr(_compute_context, "threads", None) != threads:
        set_num_threads(threads)
        _compute_context.threads = threads


class InfiniteLifeEngine:
    def __init__(self, chunk_size: int = 64, parallel: bool = True, threads: int = 4, editing: bool = False):
        self.chunk_size = chunk_size
        self.chunks: ChunkMap = {}
        self.parallel = parallel
        self.threads = threads
        self.editing = editing
        self.configure_compute(parallel, threads)
        self.generations = 0
        self.performance_totals = (0, 0, 0.0)
        self.last_compute_threads = 1
        self.last_evaluated_cells = 0
        self._rewind_chunks: ChunkMap = {}
        self._rewind_generations = 0

    def from_seed(self, seed: int):
        self.reset()
        rng = np.random.default_rng(seed)

        for x in range(3):
            for y in range(3):
                self.create_chunk(
                    x, y,
                    rng.integers(0, 2, size=(self.chunk_size, self.chunk_size), dtype=np.uint8)
                )

    def from_snapshot(self, snapshot: Snapshot):
        self.reset()
        self.chunks = snapshot.chunks
        self.generations = snapshot.generations
        self._rewind_chunks = snapshot.rewind_chunks
        self._rewind_generations = snapshot.rewind_generations


    def configure_compute(self, parallel: bool, threads: int = 4) -> None:
        self.parallel = parallel
        self.threads = max(1, threads)

        if self.parallel:
            _apply_compute_threads(self.threads)
            self.compute = compute_parallelized
        else:
            self.compute = compute_sequential

    def _create_chunk(self) -> Chunk:
        return np.zeros((self.chunk_size + 2, self.chunk_size + 2), dtype=np.uint8)

    def create_chunk(self, x: int, y: int, content: npt.ArrayLike = None) -> Chunk:
        chunk = self._create_chunk()

        if content is not None:
            chunk[1:-1, 1:-1] = np.asarray(content, dtype=np.uint8).reshape(
                self.chunk_size, self.chunk_size
            )

        self.chunks[(x, y)] = chunk
        return chunk

    def _get_chunk_coords(self, world_x: int, world_y: int) -> tuple[tuple[int, int], tuple[int, int]]:
        chunk_x = world_x // self.chunk_size
        chunk_y = world_y // self.chunk_size
        local_x = world_x % self.chunk_size
        local_y = world_y % self.chunk_size
        return (chunk_x, chunk_y), (local_x + 1, local_y + 1)

    def _sync_chunk_halo(self, chunk_coords: tuple[int, int], grid: Chunk) -> None:
        cx, cy = chunk_coords
        size = self.chunk_size

        top = self.chunks.get((cx, cy - 1))
        if top is not None:
            grid[0, 1:-1] = top[-2, 1:-1]
        else:
            grid[0, 1:-1] = 0

        bottom = self.chunks.get((cx, cy + 1))
        if bottom is not None:
            grid[-1, 1:-1] = bottom[1, 1:-1]
        else:
            grid[-1, 1:-1] = 0

        left = self.chunks.get((cx - 1, cy))
        if left is not None:
            grid[1:-1, 0] = left[1:-1, -2]
        else:
            grid[1:-1, 0] = 0

        right = self.chunks.get((cx + 1, cy))
        if right is not None:
            grid[1:-1, -1] = right[1:-1, 1]
        else:
            grid[1:-1, -1] = 0

        neighbors = {
            (-1, -1): (0, 0),
            (1, -1): (0, -1),
            (-1, 1): (-1, 0),
            (1, 1): (-1, -1),
        }

        for (dx, dy), (source_y, source_x) in neighbors.items():
            neighbor = self.chunks.get((cx + dx, cy + dy))
            if neighbor is None:
                grid[0 if dy == -1 else -1, 0 if dx == -1 else -1] = 0
            else:
                grid[0 if dy == -1 else -1, 0 if dx == -1 else -1] = neighbor[source_y, source_x]

    def _get_active_chunks(self) -> set[tuple[int, int]]:
        active = set()

        for (cx, cy), chunk in self.chunks.items():
            if np.any(chunk[1:-1, 1:-1]):
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        active.add((cx + dx, cy + dy))

        return active

    def get_cell(self, world_x: int, world_y: int) -> bool:
        chunk_coords, local_coords = self._get_chunk_coords(world_x, world_y)
        chunk = self.chunks.get(chunk_coords)

        if chunk is None:
            return False

        local_x, local_y = local_coords
        return bool(chunk[local_y, local_x])

    def set_cell(self, world_x: int, world_y: int, alive: bool = True) -> bool:
        chunk_coords, local_coords = self._get_chunk_coords(world_x, world_y)
        x, y = chunk_coords
        chunk = self.chunks.get(chunk_coords)

        if chunk is None:
            if not alive:
                return False
            chunk = self.create_chunk(x, y)

        local_x, local_y = local_coords
        previous = bool(chunk[local_y, local_x])
        chunk[local_y, local_x] = 1 if alive else 0

        if not np.any(chunk[1:-1, 1:-1]):
            self.chunks.pop(chunk_coords, None)

        return previous != alive

    def _set_cell(self, world_x: int, world_y: int, alive: bool = True) -> bool:
        return self.set_cell(world_x, world_y, alive)

    def toggle_cell(self, world_x: int, world_y: int) -> bool:
        alive = not self.get_cell(world_x, world_y)
        self.set_cell(world_x, world_y, alive)
        return alive

    def _step(self) -> None:
        active_chunks = self._get_active_chunks()
        self.last_evaluated_cells = len(active_chunks) * self.chunk_size ** 2
        self.last_compute_threads = 1
        if self.parallel:
            _apply_compute_threads(self.threads)
            self._step_parallel(active_chunks)
            return
        new_chunks: ChunkMap = {}

        for coords in active_chunks:
            old_grid = self.chunks.get(coords)

            if old_grid is None:
                old_grid = self._create_chunk()

            self._sync_chunk_halo(coords, old_grid)

            output = self._create_chunk()
            self.compute(old_grid, output)

            if np.any(output[1:-1, 1:-1]):
                new_chunks[coords] = output

        self.chunks = new_chunks

    def _step_parallel(self, active_chunks) -> None:
        if not active_chunks:
            self.chunks = {}
            return

        coords_list = list(active_chunks)
        side = self.chunk_size + 2
        grids = np.empty((len(coords_list), side, side), dtype=np.uint8)
        for index, coords in enumerate(coords_list):
            grid = self.chunks.get(coords)
            if grid is None:
                grid = self._create_chunk()
            self._sync_chunk_halo(coords, grid)
            grids[index] = grid

        outputs = np.zeros_like(grids)
        # Tiny batches do not amortize scheduling a full thread pool.
        compute_batch = (
            compute_chunks_parallelized
            if self.threads > 1 and len(coords_list) >= 4 * self.threads
            else compute_chunks_sequential
        )
        self.last_compute_threads = self.threads if compute_batch is compute_chunks_parallelized else 1
        counts = compute_batch(grids, outputs)
        self.chunks = {
            coords: outputs[index]
            for index, coords in enumerate(coords_list)
            if counts[index] > 0
        }

    def step(self) -> None:
        started = perf_counter()
        self._step()
        self.generations += 1

        if self.generations % 100 == 0:
            self._rewind_chunks = {coords: chunk.copy() for coords, chunk in self.chunks.items()}
            self._rewind_generations = self.generations

        steps, cells, seconds = self.performance_totals
        self.performance_totals = (
            steps + 1,
            cells + self.last_evaluated_cells,
            seconds + perf_counter() - started,
        )

    def fast_forward(self, generations: int, progress_callback=None, history_callback=None) -> None:
        generations = max(0, generations)

        for i in range(generations):
            self.step()

            if progress_callback is not None:
                progress_callback(i + 1, generations)

            if history_callback is not None:
                history_callback(self.generations, self.count_living_cells())

    def count_living_cells(self) -> int:
        return sum(int(np.count_nonzero(chunk[1:-1, 1:-1])) for chunk in self.chunks.values())

    def has_living_cells(self) -> bool:
        return bool(self.chunks)

    def get_living_bounds(self) -> tuple[int, int, int, int] | None:
        if not self.chunks:
            return None

        min_x = min_y = float("inf")
        max_x = max_y = float("-inf")

        for (cx, cy), chunk in self.chunks.items():
            ys, xs = np.where(chunk[1:-1, 1:-1])

            if len(xs) == 0:
                continue

            min_x = min(min_x, cx * self.chunk_size + int(xs.min()))
            max_x = max(max_x, cx * self.chunk_size + int(xs.max()))
            min_y = min(min_y, cy * self.chunk_size + int(ys.min()))
            max_y = max(max_y, cy * self.chunk_size + int(ys.max()))

        if min_x == float("inf"):
            return None

        return int(min_x), int(min_y), int(max_x), int(max_y)

    def iter_cells_in_rect(self, rect: tuple[int, int, int, int]) -> Iterator[tuple[int, int]]:
        min_x, min_y, max_x, max_y = rect

        for (cx, cy), chunk in self.chunks.items():
            chunk_min_x = cx * self.chunk_size
            chunk_min_y = cy * self.chunk_size
            chunk_max_x = chunk_min_x + self.chunk_size - 1
            chunk_max_y = chunk_min_y + self.chunk_size - 1

            if chunk_max_x < min_x or chunk_min_x > max_x or chunk_max_y < min_y or chunk_min_y > max_y:
                continue

            local_min_x = max(0, min_x - chunk_min_x)
            local_min_y = max(0, min_y - chunk_min_y)
            local_max_x = min(self.chunk_size - 1, max_x - chunk_min_x)
            local_max_y = min(self.chunk_size - 1, max_y - chunk_min_y)

            region = chunk[local_min_y + 1:local_max_y + 2, local_min_x + 1:local_max_x + 2]
            ys, xs = np.where(region)

            for x, y in zip(xs, ys):
                yield chunk_min_x + local_min_x + int(x), chunk_min_y + local_min_y + int(y)

    def extract_pattern(self, rect: tuple[int, int, int, int]) -> Chunk | None:
        min_x, min_y, max_x, max_y = rect

        if max_x < min_x or max_y < min_y:
            return None

        pattern = np.zeros((max_y - min_y + 1, max_x - min_x + 1), dtype=np.uint8)
        found = False

        for x, y in self.iter_cells_in_rect(rect):
            pattern[y - min_y, x - min_x] = 1
            found = True

        return pattern if found else None

    def place_pattern(self, pattern: npt.ArrayLike, world_x: int, world_y: int) -> None:
        array = np.asarray(pattern, dtype=np.uint8)

        if array.ndim != 2:
            raise ValueError("Pattern must be a 2D array.")

        ys, xs = np.where(array)

        for x, y in zip(xs, ys):
            self.set_cell(world_x + int(x), world_y + int(y), True)

    def erase_area(self, world_x: int, world_y: int, size: int) -> bool:
        if size <= 0:
            return False

        min_x = world_x - size // 2
        min_y = world_y - size // 2
        max_x = min_x + size - 1
        max_y = min_y + size - 1

        cells = list(self.iter_cells_in_rect((min_x, min_y, max_x, max_y)))

        for x, y in cells:
            self.set_cell(x, y, False)

        return bool(cells)

    def reset(self) -> None:
        self.chunks.clear()
        self.generations = 0
        self.performance_totals = (0, 0, 0.0)
        self.last_evaluated_cells = 0
        self.last_compute_threads = 1
        self._rewind_chunks = {}
        self._rewind_generations = 0

    def create_snapshot(self) -> Snapshot:
        return Snapshot(
            chunks={coords: chunk.copy() for coords, chunk in self.chunks.items()},
            generations=self.generations,
            rewind_chunks={coords: chunk.copy() for coords, chunk in self._rewind_chunks.items()},
            rewind_generations=self._rewind_generations,
        )

    def restore(self, snapshot: Snapshot) -> None:
        self.from_snapshot(snapshot=snapshot)

    def rewind(self) -> bool:
        if self.generations <= self._rewind_generations:
            return False

        self.chunks = {coords: chunk.copy() for coords, chunk in self._rewind_chunks.items()}
        self.generations = self._rewind_generations
        return True
