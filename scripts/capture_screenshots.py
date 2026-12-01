"""Capture the application's documentation screenshots with Qt's offscreen backend."""

import os
from pathlib import Path
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication
from core.ifst import IFSTHelper
from gui.fonts import load_application_font
from gui.main import MainWindow
from gui.widgets.base import BaseGridWidget


def main():
    app = QApplication([])
    load_application_font(app)
    window = MainWindow()
    window.resize(1440, 1100)
    window.show()
    output = ROOT / "assets" / "screenshots"
    output.mkdir(parents=True, exist_ok=True)

    def capture(name, widget=window):
        for _ in range(5):
            app.processEvents()
        if not widget.grab().save(str(output / name)):
            raise RuntimeError(f"Could not save {name}")
        print(f"Saved {name}: {widget.width()}x{widget.height()}")

    capture("welcome.png")
    window._open_studio_tab()
    app.processEvents()
    editor = window.life_view
    pattern = IFSTHelper(filename=str(ROOT / "assets" / "patterns" / "gosper glider gun.ifst")).grid
    editor.engine.place_pattern(pattern, 0, 0)
    editor.cell_size = 18
    BaseGridWidget.center_on_activity(editor)
    window.toast_manager.clearFocus()
    capture("studio.png")

    editor.engine.reset()
    window.sidebar.btn_formula.click()
    window.sidebar.formula_input.setText("x^2 + y^2 = 400")
    window.sidebar.axes_checkbox.setChecked(True)
    editor._notify = lambda **kwargs: None
    editor.trace_formula("x^2 + y^2 = 400")
    window.sidebar.formula_input.clearFocus()
    capture("formula.png")
    editor.engine.reset()
    sidebar = window.sidebar
    sidebar.formula_input.setText("sin(1/x)")
    sidebar.formula_domain.setChecked(True)
    for field, value in ((sidebar.formula_x_min, "-1"), (sidebar.formula_x_max, "1"),
                         (sidebar.formula_y_min, "-1"), (sidebar.formula_y_max, "1")):
        field.setText(value)
    sidebar._emit_formula_trace()
    capture("formula-domain.png")

    window._open_simulation_tab(42)
    simulation = window.life_view
    simulation.timer.stop()
    simulation.running = False
    simulation.engine.configure_compute(False, 1)
    history = [(0, simulation.engine.count_living_cells())]
    for _ in range(250):
        simulation.engine.step()
        history.append((simulation.engine.generations, simulation.engine.count_living_cells()))
    sidebar = window.sidebar
    sidebar.update_graph_batch(history)
    sidebar._refresh_graphs()
    sidebar.update_generation_label(simulation.engine.generations)
    sidebar.stats.refresh()
    simulation.cell_size = 4
    BaseGridWidget.center_on_activity(simulation)
    capture("simulation.png")

    sidebar.open_large_graph(None)
    capture("population.png", sidebar.current_dialog)
    sidebar.current_dialog.close()
    sidebar.open_settings()
    capture("settings.png", sidebar.settings_dialog)
    sidebar.settings_dialog.close()
    window.close()


if __name__ == "__main__":
    main()
