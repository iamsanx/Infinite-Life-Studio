import numpy as np

class IFSTHelper:
    """
    IFSTHelper is the home-made .ifst (which stands for "Infinite Life Studio Template") file format helper.
    It allows to read the format but also to convert a numpy array to a file from this format
    The .ifst file format is a simple text format designed to store simple templates of cell configurations for use in Infinite Life Studio's editor mode.
    It encodes a grid of cells as a simple text representation, allowing users to save and load custom patterns.
    """
    def __init__(self, filename: str = None, from_grid: np.ndarray = None):
        self.from_grid = from_grid
        if filename:
            with open(filename, 'rb') as f:
                self.lines = f.read().decode('utf-8').splitlines()

    @property
    def grid(self) -> np.ndarray:
        return np.array([[1 if char == 'O' else 0 for char in line] for line in self.lines], dtype=np.uint8)

    @property
    def converted(self) -> str:
        height, width = self.from_grid.shape
        lines = [['.' for _ in range(width)] for _ in range(height)]
        
        coords = np.where(self.from_grid == 1)
        
        for y, x in zip(coords[0], coords[1]):
            lines[y][x] = 'O'
            
        return "\n".join(["".join(line) for line in lines])
    
        

    