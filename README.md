# Infinite Life Studio

<p align="center">
  <img src="assets/images/logo.png" alt="Infinite Life Studio" width="620">
</p>

<p align="center">
  <i>“Life is a process which may be abstracted from other media.”</i>
  <br>
  John von Neumann
</p>

**Infinite Life Studio** is a desktop application for exploring, creating, and simulating configurations from Conway's Game of Life.

Built with PySide6, it combines a dark graphical interface, a simulation engine optimized with Numba, and an integrated pattern editor.

---

## Features

- **Real-time simulation** using a numeric seed or a custom pattern
- **Studio mode** for drawing, erasing, loading, rotating, and exporting patterns
- **Pattern library** containing classic configurations in the `.ifst` format
- **Chunk-based infinite grid** for exploring large spaces
- **Sequential or parallel computation** with configurable thread count
- **Rewind** support for moving back through generations
- **Population graph** with live tracking and a detailed view
- **Playback control** from 500 ms between generations to no-delay execution
- **Persistent settings** using `QSettings`

## Overview

The application provides two main workflows:

1. **Start a simulation** using a custom or randomly generated seed.
2. **Open Studio mode** to build a configuration cell by cell or choose one from the pattern library.

Patterns can be launched directly in a simulation or exported as `.ifst` files.

## Installation

### Requirements

- Python 3.13
- Windows
- pip

### Install dependencies

From the project root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks script execution:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Running the application

```powershell
python main.py
```

## Controls

### Navigation

| Action | Control |
|---|---|
| Move the camera | Hold right click and drag |
| Center on active cells | `C` |
| Pause / resume | `Space` |
| Fast forward | `1,000` generations |
| Rewind | `100` generations |

### Editor

| Action | Control |
|---|---|
| Draw | Left click |
| Draw multiple cells | Hold left click |
| Erase | Eraser tool or `E` |
| Rotate a placed pattern | `R` |
| Move the camera | Hold right click and drag |
| Center on the pattern | `C` |
| Load a pattern | Select it in the library |

In the editor, a loaded pattern follows the cursor. Click the grid to place it, then use `R` to rotate it.

## `.ifst` format

Patterns use a binary format:

- 4 bytes contain the grid height as an unsigned 32-bit integer
- 4 bytes contain the grid width as an unsigned 32-bit integer
- The remaining bytes store packed cell data

Pattern files are located in `assets/patterns/`.

## Dependencies

Python dependencies are listed in [`requirements.txt`](requirements.txt).

| Dependency | Purpose |
|---|---|
| PySide6 / Shiboken6 | Qt graphical interface |
| NumPy | Cell grid representation |
| Numba | Sequential and parallel computation |
| pyqtgraph | Population charts |
| QtAwesome | Interface icons |

## Project structure

```text
refacto/
├── assets/
│   ├── fonts/
│   ├── images/
│   └── patterns/
├── core/
│   ├── compute.py
│   ├── engine.py
│   ├── enginev2.py
│   └── ifst.py
├── gui/
│   ├── systems/
│   ├── ui/
│   └── widgets/
├── models/
│   └── snapshot.py
├── main.py
└── requirements.txt
```
