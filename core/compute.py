from numba import njit, prange

@njit()
def compute_sequential(grid, output):
    n = grid.shape[0] - 2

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

@njit(parallel=True)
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