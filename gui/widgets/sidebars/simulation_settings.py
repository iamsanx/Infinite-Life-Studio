from numba import config
from PySide6.QtCore import Qt, Signal, QSettings
from PySide6.QtWidgets import (
    QAbstractSpinBox, QButtonGroup, QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel,
    QSlider, QSpinBox, QVBoxLayout,
)

from gui.ui.misc.button import PrimaryButton, SecondaryButton


SPEEDS = [500, 250, 100, 50, 10, 0]


class NoDelayWarning(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Caution !")
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setFixedWidth(440)
        self.setObjectName("noDelayWarning")
        self.setStyleSheet("""
            QDialog#noDelayWarning { background: #252526; }
            QLabel { background: transparent; color: #eeeeee; border: none; }
            QLabel#cautionHeading { color: #ffc0cb; font-size: 26pt; font-weight: bold; }
            QCheckBox { background: transparent; color: #aaaaaf; spacing: 10px; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(18)
        heading = QLabel("Caution !")
        heading.setObjectName("cautionHeading")
        layout.addWidget(heading)
        message = QLabel(
            "No delay runs generations as fast as your computer allows, "
            "without waiting between updates.\n\n"
            "On a less powerful computer, this can heavily load the CPU "
            "and make the simulation and interface slow or unresponsive.\n\n"
            "Parallel mode is recommended when using No delay. "
            "If performance drops, choose a slower speed."
        )
        message.setWordWrap(True)
        layout.addWidget(message)
        self.do_not_show = QCheckBox("Do not show again")
        layout.addWidget(self.do_not_show)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(SecondaryButton("Go back", "fa6s.arrow-left", self.reject))
        actions.addWidget(PrimaryButton("Use no delay", "fa6s.forward-fast", self.accept))
        layout.addLayout(actions)


class ComputeModeSelector(QFrame):
    currentIndexChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("modeSelector")
        self.setFixedSize(206, 40)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self.group = QButtonGroup(self)
        for index, text in enumerate(("Sequential", "Parallel")):
            button = SecondaryButton(text, "", None)
            button.setStyleSheet("")
            button.setObjectName("modeOption")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.group.addButton(button, index)
            layout.addWidget(button, 1)
        self.group.idClicked.connect(self.currentIndexChanged.emit)

    def currentIndex(self):
        return self.group.checkedId()

    def setCurrentIndex(self, index):
        self.group.button(index).setChecked(True)
        self.currentIndexChanged.emit(index)


class SimulationSettingsDialog(QDialog):
    def __init__(self, view, number: int, parent=None):
        super().__init__(parent)
        self.view = view
        self.preferences = QSettings("Infinite Life Studio", "Infinite Life Studio")
        self.setWindowTitle(f"Settings of Simulation #{number}")
        self.setMinimumWidth(480)
        self.setObjectName("simulationSettings")
        self.setStyleSheet("""
            QDialog#simulationSettings { background: #1e1e1e; }
            QLabel { color: #eeeeee; background: transparent; border: none; }
            QLabel#eyebrow { color: #ffc0cb; font-size: 9pt; }
            QLabel#heading { font-size: 20pt; color: #ffffff; }
            QLabel#muted { color: #99999f; font-size: 9pt; }
            QLabel#section { color: #ffc0cb; font-size: 10pt; }
            QFrame#settingsCard { background: #252526; border: 1px solid #373739; border-radius: 12px; }
            QFrame#modeSelector, QFrame#threadStepper {
                background: #1e1e20; border: 1px solid #39393d; border-radius: 9px;
            }
            QPushButton#modeOption {
                background: transparent; color: #99999f; border: none;
                border-radius: 5px; padding: 5px 7px; font-size: 9pt;
            }
            QPushButton#modeOption:hover { background: #303034; color: #eeeeee; }
            QPushButton#modeOption:checked { background: #ffc0cb; color: #252526; }
            QSpinBox#threadValue {
                background: transparent; color: #eeeeee; border: none;
                padding: 0; selection-background-color: #614650;
            }
            QPushButton#stepButton {
                background: #303034; color: #ffc0cb; border: none;
                border-radius: 5px; padding: 0; font-size: 14pt;
            }
            QPushButton#stepButton:hover { background: #454047; }
            QPushButton#stepButton:pressed { background: #ffc0cb; color: #252526; }
            QPushButton#stepButton:disabled, QSpinBox#threadValue:disabled {
                color: #626268; background: transparent;
            }
            QCheckBox { color: #eeeeee; spacing: 12px; background: transparent; }
            QCheckBox::indicator { width: 19px; height: 19px; border-radius: 5px;
                border: 1px solid #656568; background: #303032; }
            QCheckBox::indicator:checked { background: #ffc0cb; border-color: #ffc0cb;
                image: none; }
            QSlider { background: transparent; border: none; padding: 0 2px; min-height: 26px; }
            QSlider::groove:horizontal { background: #414145; border: none; height: 4px; border-radius: 2px; }
            QSlider::sub-page:horizontal { background: #ffc0cb; border: none; border-radius: 2px; }
            QSlider::add-page:horizontal { background: #414145; border: none; border-radius: 2px; }
            QSlider::handle:horizontal { background: #ffc0cb; border: 2px solid #252526;
                width: 14px; height: 14px; margin: -7px 0; border-radius: 9px; }
            QSlider::handle:horizontal:hover { background: #ffe1e7; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(16)
        layout.addWidget(self.label(f"SIMULATION #{number:02d}", "eyebrow"))
        layout.addWidget(self.label("Make it run your way.", "heading"))
        layout.addWidget(self.label("Fine-tune computation, pace and your view.", "muted"))

        compute = self.card(layout, "COMPUTATION")
        row = QHBoxLayout()
        row.addWidget(QLabel("Calculation mode"))
        row.addStretch()
        self.mode = ComputeModeSelector()
        self.mode.setCurrentIndex(int(view.engine.parallel))
        row.addWidget(self.mode)
        compute.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel("Maximum threads"))
        row.addStretch()
        stepper = QFrame()
        stepper.setObjectName("threadStepper")
        stepper.setFixedSize(132, 40)
        steps = QHBoxLayout(stepper)
        steps.setContentsMargins(4, 4, 4, 4)
        steps.setSpacing(4)
        decrement = SecondaryButton("−", "", lambda: self.threads.stepDown(), hint="Fewer threads")
        increment = SecondaryButton("+", "", lambda: self.threads.stepUp(), hint="More threads")
        for button, name in ((decrement, "Fewer threads"), (increment, "More threads")):
            button.setStyleSheet("")
            button.setObjectName("stepButton")
            button.setFixedSize(30, 30)
            button.setAccessibleName(name)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setAutoRepeat(True)
        self.threads = QSpinBox()
        self.threads.setObjectName("threadValue")
        self.threads.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.threads.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.threads.setFixedWidth(48)
        self.threads.setAccessibleName("Maximum threads")
        steps.addWidget(decrement)
        steps.addWidget(self.threads)
        steps.addWidget(increment)
        self.threads.setRange(1, config.NUMBA_NUM_THREADS)
        self.threads.setValue(view.engine.threads)
        stepper.setEnabled(view.engine.parallel)
        self.mode.currentIndexChanged.connect(lambda index: stepper.setEnabled(index == 1))
        row.addWidget(stepper)
        compute.addLayout(row)
        thread_hint = self.label(
            f"Up to {config.NUMBA_NUM_THREADS} threads available. Small workloads run sequentially to avoid overhead.",
            "muted",
        )
        thread_hint.setWordWrap(True)
        compute.addWidget(thread_hint)

        display = self.card(layout, "VIEW & PLAYBACK")
        self.grid = QCheckBox("Show grid lines")
        self.grid.setChecked(view.grid_lines)
        display.addWidget(self.grid)
        display.addSpacing(8)
        row = QHBoxLayout()
        row.addWidget(QLabel("Simulation speed"))
        row.addStretch()
        self.speed_value = self.label("", "eyebrow")
        row.addWidget(self.speed_value)
        display.addLayout(row)
        self.speed = QSlider(Qt.Orientation.Horizontal)
        self.speed.setTracking(False)
        self.speed.setRange(0, len(SPEEDS) - 1)
        self.speed.setValue(min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - view.playback_interval_ms)))
        self.last_speed_index = self.speed.value()
        self.speed.valueChanged.connect(self.on_speed_selected)
        self.update_speed_label(self.speed.value())
        display.addWidget(self.speed)
        row = QHBoxLayout()
        row.addWidget(self.label("Slow · take a closer look", "muted"))
        row.addStretch()
        row.addWidget(self.label("No delay · maximum speed", "muted"))
        display.addLayout(row)
        self.feedback = self.label("Changes apply to this simulation only.", "muted")
        self.feedback.setWordWrap(True)
        layout.addWidget(self.feedback)
        footer = QHBoxLayout()
        footer.addStretch()
        footer.addWidget(SecondaryButton("Cancel", "fa6s.xmark", self.reject))
        footer.addWidget(PrimaryButton("Apply settings", "fa6s.check", self.apply_settings))
        layout.addLayout(footer)

    @staticmethod
    def label(text, name):
        label = QLabel(text)
        label.setObjectName(name)
        return label

    def card(self, parent_layout, title):
        frame = QFrame()
        frame.setObjectName("settingsCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(16)
        layout.addWidget(self.label(title, "section"))
        parent_layout.addWidget(frame)
        return layout

    def update_speed_label(self, index):
        self.speed_value.setText("No delay" if SPEEDS[index] == 0 else f"1 gen / {SPEEDS[index]} ms")

    def on_speed_selected(self, index):
        previous = self.last_speed_index
        self.last_speed_index = index
        self.update_speed_label(index)
        if SPEEDS[index] != 0 or self.preferences.value("simulation/hide_no_delay_warning", False, type=bool):
            return
        warning = NoDelayWarning(self)

        def finish(result):
            if result == QDialog.DialogCode.Accepted:
                if warning.do_not_show.isChecked():
                    self.preferences.setValue("simulation/hide_no_delay_warning", True)
            else:
                self.speed.setValue(previous)
            warning.deleteLater()

        warning.finished.connect(finish)
        warning.open()

    def apply_settings(self):
        worker = self.view.first_generation_worker
        if self.view.fast_forward_in_progress or (worker is not None and worker.isRunning()):
            self.feedback.setText("Calculation in progress. Apply your settings once it finishes.")
            return
        engine = self.view.engine
        engine.configure_compute(self.mode.currentIndex() == 1, self.threads.value())
        engine.simulation_interval_ms = SPEEDS[self.speed.value()]
        engine.show_grid_lines = self.grid.isChecked()
        self.view.change_speed(engine.simulation_interval_ms)
        self.view.set_grid_lines(engine.show_grid_lines)
        self.accept()
