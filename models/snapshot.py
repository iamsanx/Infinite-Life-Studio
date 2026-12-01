from pydantic import BaseModel
from pydantic import ConfigDict
import numpy.typing as npt

import numpy as np

class Snapshot(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    grid: npt.NDArray[np.uint8]
    generations: int
    offset_x: int
    offset_y: int
    rewind_cache: npt.NDArray[np.uint8]
    rewind_generations: int
    rewind_offset_x: int
    rewind_offset_y: int
