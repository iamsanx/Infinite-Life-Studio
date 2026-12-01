from numba import njit, prange
import numpy as np

@njit(cache=True, nogil=True)
def compute_sequential(grid, output):
    n = grid.shape[0] - 2
    living = 0

    for y in range(1, n + 1):
        for x in range(1, n + 1):
            neighbors = (
                grid[y - 1, x - 1] + grid[y - 1, x] + grid[y - 1, x + 1]
                + grid[y, x - 1] + grid[y, x + 1]
                + grid[y + 1, x - 1] + grid[y + 1, x] + grid[y + 1, x + 1]
            )

            alive = grid[y, x] == 1
            output[y, x] = int(
                neighbors == 3 or (alive and neighbors == 2)
            )
            living += output[y, x]

    return living

@njit(parallel=True, cache=True, nogil=True)
def compute_parallelized(grid, output):
    n = grid.shape[0] - 2

    for y in prange(1, n + 1):
        for x in range(1, n + 1):
            neighbors = (
                grid[y - 1, x - 1] + grid[y - 1, x] + grid[y - 1, x + 1]
                + grid[y, x - 1] + grid[y, x + 1]
                + grid[y + 1, x - 1] + grid[y + 1, x] + grid[y + 1, x + 1]
            )

            alive = grid[y, x] == 1
            output[y, x] = int(
                neighbors == 3 or (alive and neighbors == 2)
            )


@njit(parallel=True, cache=True, nogil=True)
def compute_chunks_parallelized(grids, outputs):
    counts = np.empty(grids.shape[0], dtype=np.int64)
    for index in prange(grids.shape[0]):
        counts[index] = compute_sequential(grids[index], outputs[index])
    return counts


@njit(cache=True, nogil=True)
def compute_chunks_sequential(grids, outputs):
    counts = np.empty(grids.shape[0], dtype=np.int64)
    for index in range(grids.shape[0]):
        counts[index] = compute_sequential(grids[index], outputs[index])
    return counts
