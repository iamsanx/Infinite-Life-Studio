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
- **Formula tracing** in Studio mode with a safe expression parser

## Overview

The application provides two main workflows:

1. **Start a simulation** using a custom or randomly generated seed.
2. **Open Studio mode** to build a configuration cell by cell or choose one from the pattern library.

Patterns can be launched directly in a simulation or exported as `.ifst` files.

## Screenshots

### Welcome

Start from a random or manually entered seed, or open a Studio to create a pattern.

![Welcome screen with seed input and Studio entry point](assets/screenshots/welcome.png)

### Studio and pattern library

Draw and erase cells, search the bundled patterns, rotate before placing, and
pan or zoom the infinite grid. Export a configuration as `.ifst` or launch it
with **Start simulation**. Each Studio has its own tab.

![Studio with the Gosper glider gun, pattern library, editing tools and export controls](assets/screenshots/studio.png)

### Equations and coordinate axes

The **Σ Formula** tool supports implicit equations, including circles and
ellipses. Coordinate axes and grid lines can be toggled independently; the
sidebar lists the supported mathematical functions.

![Circle traced from an implicit equation with numbered coordinate axes](assets/screenshots/formula.png)

Enable **Custom domain** to inspect a specific mathematical interval, such as
`sin(1/x)` on X and Y ranges of `[-1, 1]`.

![Reciprocal sine traced with a custom domain and coordinate axes](assets/screenshots/formula-domain.png)

### Simulation and engine statistics

Pause or resume, rewind, fast-forward, center the camera, reset, or return to
the editor. The sidebar tracks population, generation count, computation mode,
and engine activity. This example shows seed `42` after 250 generations, paused.

![Simulation with playback controls, population chart and engine statistics](assets/screenshots/simulation.png)

### Population history

Open the population chart for a larger view, zoom and pan through the history,
and use **Follow live** to restore tracking.

![Detailed population chart over 250 simulated generations](assets/screenshots/population.png)

### Simulation settings

Choose sequential or parallel computation, configure the thread limit, toggle
grid lines, and adjust playback speed, including no-delay execution.

![Simulation settings for computation, thread count, grid lines and playback speed](assets/screenshots/settings.png)

Screenshots are captured from the application with Qt's offscreen backend.
Regenerate them from the project root after installing the dependencies:

```powershell
python scripts/capture_screenshots.py
```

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

Select the **Σ Formula** tool to open its dedicated sidebar, then enter an
equation, for example:

- `x^2 + y^2 = 25` — circle of radius 5
- `x^2/25 + y^2/9 = 1` — ellipse
- `y = sin(x)` — sine curve
- `x = 3` — vertical line

Without custom bounds, equations use one mathematical unit per cell with the
origin at the center of the visible grid. Enable **Custom domain** to map the
chosen X and Y ranges onto the view. Unequal scales can stretch a circle.
Enable **Show coordinate axes** to display a muted pink X/Y frame with adaptive
numbered ticks. It remains anchored while panning and zooming, independently of
grid lines. Tracing an equation realigns the frame to its domain; visibility is
kept separately for each Studio.

Tracing adds cells to the existing pattern. Switch back to Draw or Eraser to
return to the pattern library. Formula mode keeps canvas panning and zooming
available while disabling freehand drawing; equation settings are preserved
when switching tools.

Expressions such as `sin(x)` and `x^2` remain supported as function shortcuts,
using the same coordinate scale as `y = ...` and other equations. Without
custom bounds, one unit corresponds to one cell on both axes. To inspect
`sin(1/x)` near zero, enable Custom domain with X from `-1` to `1` and Y from
`-1` to `1`; oscillations smaller than a cell cannot be resolved.

Supported functions: `abs`, `sin`, `cos`, `tan`, `sqrt`, `exp`, `log`.
Constants: `pi`, `e`. Both `^` and `**` mean exponentiation; implicit
multiplication such as `2x`, `2sin(x)` and `x(x-1)` is accepted.
The parser accepts only restricted mathematical syntax and never executes Python.

Contours are approximated at a bounded sampling resolution. Features smaller
than a cell, isolated roots, and roots that touch zero without changing sign
may be missed. Use an equivalent sign-changing equation (for example `x = 0`
instead of `x^2 = 0`) and zoom in for fine details. Undefined samples break the
contour; pole rejection is heuristic. Identities such as `0 = 0` have no unique
contour and produce no cells.

Run the formula regression checks with `python -m unittest discover -s tests -v`.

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
