
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt


ChunkMap = dict[tuple[int, int], npt.NDArray[np.uint8]]


@dataclass
class Snapshot:
    chunks: ChunkMap
    generations: int
    rewind_chunks: ChunkMap
    rewind_generations: int
