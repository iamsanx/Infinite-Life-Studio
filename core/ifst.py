import struct
import numpy as np


class IFSTHelper:
    """
    Binary file format helper for Infinite Life Studio Templates (.ifst).

    Format:
        - 4 bytes: grid height (uint32)
        - 4 bytes: grid width (uint32)
        - N bytes: packed binary cell data
    """

    HEADER = struct.Struct("<II")

    def __init__(self, filename: str = None, from_grid: np.ndarray = None):
        self.from_grid = from_grid
        self.data = None

        if filename:
            with open(filename, "rb") as f:
                self.data = f.read()

    @property
    def grid(self) -> np.ndarray:
        if self.data is None or len(self.data) < self.HEADER.size:
            raise ValueError("Invalid .ifst file")

        height, width = self.HEADER.unpack_from(self.data)
        if height == 0 or width == 0:
            raise ValueError("Invalid .ifst file")

        cell_count = height * width
        packed_size = (cell_count + 7) // 8
        if len(self.data) != self.HEADER.size + packed_size:
            raise ValueError("Invalid or legacy text-based .ifst file")

        packed = np.frombuffer(
            self.data,
            dtype=np.uint8,
            offset=self.HEADER.size
        )

        return np.unpackbits(
            packed,
            count=height * width
        ).reshape(height, width)

    @property
    def converted(self) -> bytes:
        height, width = self.from_grid.shape

        header = self.HEADER.pack(height, width)
        packed = np.packbits(self.from_grid == 1)

        return header + packed.tobytes()

    def save(self, filename: str) -> None:
        if self.from_grid is None:
            raise ValueError("No grid to save")

        with open(filename, "wb") as f:
            f.write(self.converted)