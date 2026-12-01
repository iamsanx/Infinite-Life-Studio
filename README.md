<p align="center">
  <img src="assets/images/logo.png" alt="Infinite Life Studio" width="520">
</p>

<h3 align="center">A little chaos. A lot of possibilities.</h3>

<p align="center">
  Draw a pattern. Trace an equation. Watch it come alive.<br>
  A desktop playground for Conway's Game of Life, built with Python and PySide6.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-ffc0cb?style=flat-square&amp;labelColor=252526" alt="Python 3.13">
  <img src="https://img.shields.io/badge/Desktop-Windows-ffc0cb?style=flat-square&amp;labelColor=252526" alt="Windows desktop">
  <img src="https://img.shields.io/badge/UI-PySide6-ffc0cb?style=flat-square&amp;labelColor=252526" alt="PySide6 interface">
  <img src="https://img.shields.io/badge/License-Noncommercial-ffc0cb?style=flat-square&amp;labelColor=252526" alt="Noncommercial license">
</p>

<p align="center">
  <a href="#get-started">Get started</a> ·
  <a href="#inside-the-studio">Explore the app</a> ·
  <a href="#equations-to-cells">Formula guide</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#project-history-and-contributions">Contribute</a>
</p>

![Infinite Life Studio running a simulation with population tracking and engine statistics](assets/screenshots/simulation.png)

<p align="center"><sub>Seed 42 · 250 generations · one of many possible worlds.</sub></p>

## Build it. Run it. See what survives.

Start with a random seed, pick a classic from the pattern library, or build
something yourself. Keep experiments in separate tabs and move between editing
and simulation whenever inspiration hits.

| Create | Explore | Go further |
| :--- | :--- | :--- |
| Draw, erase, rotate and place patterns | Pan and zoom a chunk-based infinite grid | Switch between sequential and parallel computation |
| Search the bundled `.ifst` library | Pause, rewind or jump 1,000 generations ahead | Configure threads and playback speed |
| Trace circles, curves and implicit equations | Follow population history and engine statistics | Export your patterns and start new experiments |

## Get started

**Windows · Python 3.13 · pip**

From the project root, run:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

<details>
<summary>PowerShell won't activate the virtual environment?</summary>

Allow scripts for the current terminal session, then run the activation command again:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

</details>

## Inside the Studio

### Pick your starting point

Generate a random world, enter your own seed, or open a blank Studio.

![Welcome screen with seed input and Studio entry point](assets/screenshots/welcome.png)

### Make something worth simulating

The Studio puts drawing, erasing, pattern search and placement in one sidebar.
Load a pattern, rotate it with **R**, and place it on the canvas. Export it as
`.ifst` or hit **Start simulation** to see what happens next.

![Studio with the Gosper glider gun, pattern library and editing tools](assets/screenshots/studio.png)

### Give your equations a life of their own

Select **Σ** to turn a mathematical equation into living cells. Add coordinate
axes, choose a domain, and experiment with a different kind of starting pattern.

![Circle traced from an implicit equation with numbered coordinate axes](assets/screenshots/formula.png)

<details>
<summary><strong>A closer look: custom domains and sin(1/x)</strong></summary>

Set both X and Y to `[-1, 1]` to inspect the oscillations near zero.
Details smaller than a cell cannot be resolved.

![Reciprocal sine traced with a custom domain and coordinate axes](assets/screenshots/formula-domain.png)

</details>

### Follow the numbers

The simulation sidebar shows population history, generation count and engine
activity alongside playback controls. Open the chart for a closer look: scroll
to zoom, drag to explore, or choose **Follow live** to resume tracking.

![Detailed population chart over 250 simulated generations](assets/screenshots/population.png)

<details>
<summary><strong>Set the pace: computation and playback settings</strong></summary>

Choose sequential or parallel computation, configure the thread limit, toggle
grid lines, and adjust playback speed from 500 ms between generations to
no-delay execution. Settings apply to the current simulation.

<p align="center">
  <img src="assets/screenshots/settings.png" alt="Simulation settings for computation, thread count, grid lines and playback speed" width="480">
</p>

</details>

## Equations to cells

A few starting points for the **Σ Formula** tool:

| Try this | Get this |
| :--- | :--- |
| `x^2 + y^2 = 25` | Circle of radius 5 |
| `x^2/25 + y^2/9 = 1` | Ellipse |
| `y = sin(x)` | Sine curve |
| `x = 3` | Vertical line |
| `sin(1/x)` | Oscillations near zero; try a custom domain |

<details>
<summary><strong>Syntax, coordinates and tracing limits</strong></summary>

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

</details>

## Controls

| Action | Control |
| :--- | :--- |
| Draw / place a pattern | Left click |
| Draw or erase multiple cells | Left drag with the selected tool |
| Eraser | **E** or the eraser tool |
| Rotate a pending pattern | **R** |
| Move the camera | Right drag |
| Zoom | Mouse wheel |
| Center on active cells | **C** |
| Pause / resume a simulation | **Space** |
| Jump ahead 1,000 generations | Fast-forward button |
| Rewind 100 generations | Rewind button |
| Trace an equation | **Σ** tool → **Trace formula** |

## Under the hood

Python handles the app, PySide6 draws the interface, and NumPy + Numba power
the simulation. Worlds are stored in chunks, so the grid can grow beyond the
visible canvas. Population charts use pyqtgraph.

<details>
<summary><strong>Dependencies, pattern format and project structure</strong></summary>

### Pattern format

Patterns use a binary format:

- 4 bytes contain the grid height as an unsigned 32-bit integer
- 4 bytes contain the grid width as an unsigned 32-bit integer
- The remaining bytes store packed cell data

Pattern files are located in `assets/patterns/`.

### Dependencies

Python dependencies are listed in [`requirements.txt`](requirements.txt).

| Dependency | Purpose |
|---|---|
| PySide6 / Shiboken6 | Qt graphical interface |
| NumPy | Cell grid representation |
| Numba | Sequential and parallel computation |
| pyqtgraph | Population charts |
| QtAwesome | Interface icons |

### Project structure

```text
refacto/
├── assets/
│   ├── fonts/
│   ├── images/
│   ├── screenshots/
│   └── patterns/
├── core/
│   ├── compute.py
│   ├── engine.py
│   ├── enginev2.py
│   ├── formula.py
│   └── ifst.py
├── gui/
│   ├── systems/
│   ├── ui/
│   └── widgets/
├── models/
│   └── snapshot.py
├── scripts/
│   └── capture_screenshots.py
├── tests/
│   └── test_formula.py
├── LICENSE.md
├── main.py
└── requirements.txt
```

</details>

<details>
<summary><strong>Checks and screenshot generation</strong></summary>

Run the formula regression checks:

```powershell
python -m unittest discover -s tests -v
```

The screenshots above are captured from the actual application using Qt's
offscreen backend. Regenerate all seven after installing the dependencies:

```powershell
python scripts/capture_screenshots.py
```

</details>

## License

[PolyForm Noncommercial 1.0.0](LICENSE.md). Use, modify and share the project
for the purposes permitted by the license. Commercial use, including selling
the code or application, requires separate permission from the copyright
holders. Third-party dependencies keep their own licenses.

## Project history and contributions

Originally coded by **[iamsanx](https://github.com/iamsanx)** for a school
competition, Infinite Life Studio kept growing after the event. [iamsanx](https://github.com/iamsanx) later
refactored and improved it to make it better structured, more performant and
more complete.

**Contributions are welcome.** Found a bug, have an idea, or want to improve
something? [Open an issue](https://github.com/iamsanx/Infinite-Life-Studio/issues)
or [submit a pull request](https://github.com/iamsanx/Infinite-Life-Studio/pulls).

---

<p align="center">
  <i>“Life is a process which may be abstracted from other media.”</i><br>
  <sub>John von Neumann</sub>
</p>
