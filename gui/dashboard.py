"""Main PySide6 application window and simulator pages."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from algorithms import ALGORITHMS
from algorithms.models import Direction, ScheduleResult
from gui.components import MetricCard, make_card, make_heading, section_header
from gui.playback import PlaybackController, explain_movement
from gui.simulation import SimulationPage
from gui.styles import APP_STYLESHEET, COLORS
from gui.visualization import ComparisonChart, MovementChart

DEFAULT_QUEUE = "98, 183, 37, 122, 14, 124, 65, 67"
DEFAULT_HEAD = 53
DEFAULT_CYLINDERS = 200


def _scroll_page(page: QWidget) -> QScrollArea:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidget(page)
    return scroll


def _section_label(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("Muted")
    return label


def _make_table(headers: list[str]) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(35)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def _navigation_handler(
    navigate: Callable[[int], None], page_index: int
) -> Callable[[], None]:
    """Bind a page index to a zero-argument Qt button callback."""
    return lambda: navigate(page_index)


class SimulatorPage(QWidget):
    """Input controls, a single-algorithm result, and a movement chart."""

    def __init__(
        self, run_callback: Callable[[], None], reset_callback: Callable[[], None]
    ) -> None:
        super().__init__()
        self.setObjectName("Page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 25, 30, 35)
        outer.setSpacing(19)
        outer.addWidget(
            make_heading(
                "Disk simulator",
                (
                    "Configure a workload, choose a scheduling policy, and inspect "
                    "every head movement."
                ),
            )
        )

        config_card = make_card()
        config_layout = QVBoxLayout(config_card)
        config_layout.setContentsMargins(20, 19, 20, 20)
        config_layout.setSpacing(15)
        config_layout.addWidget(
            section_header("Disk configuration", "Cylinder numbers start at 0")
        )

        fields = QGridLayout()
        fields.setHorizontalSpacing(14)
        fields.setVerticalSpacing(8)
        fields.addWidget(_section_label("REQUEST QUEUE"), 0, 0)
        fields.addWidget(_section_label("INITIAL HEAD"), 0, 1)
        fields.addWidget(_section_label("TOTAL CYLINDERS"), 0, 2)
        self.direction_label = _section_label("DIRECTION")
        fields.addWidget(self.direction_label, 0, 3)
        self.queue_input = QLineEdit(DEFAULT_QUEUE)
        self.queue_input.setPlaceholderText("e.g. 98, 183, 37, 122")
        self.queue_input.setClearButtonEnabled(True)
        self.head_input = QSpinBox()
        self.head_input.setRange(0, 1_000_000)
        self.head_input.setValue(DEFAULT_HEAD)
        self.cylinders_input = QSpinBox()
        self.cylinders_input.setRange(1, 1_000_001)
        self.cylinders_input.setValue(DEFAULT_CYLINDERS)
        self.direction_input = QComboBox()
        self.direction_input.addItem("Right | higher cylinders", "right")
        self.direction_input.addItem("Left | lower cylinders", "left")
        fields.addWidget(self.queue_input, 1, 0)
        fields.addWidget(self.head_input, 1, 1)
        fields.addWidget(self.cylinders_input, 1, 2)
        fields.addWidget(self.direction_input, 1, 3)
        fields.setColumnStretch(0, 3)
        for column in range(1, 4):
            fields.setColumnStretch(column, 1)
        config_layout.addLayout(fields)

        algorithm_row = QHBoxLayout()
        algorithm_row.addWidget(_section_label("SCHEDULING ALGORITHM"))
        algorithm_row.addSpacing(8)
        self.algorithm_input = QComboBox()
        self.algorithm_input.addItems(ALGORITHMS.keys())

        def update_direction_visibility(algorithm: str) -> None:
            visible = algorithm not in {"FCFS", "SSTF"}
            self.direction_label.setVisible(visible)
            self.direction_input.setVisible(visible)

        self.algorithm_input.currentTextChanged.connect(
            update_direction_visibility
        )
        update_direction_visibility(self.algorithm_input.currentText())
        self.algorithm_input.setMinimumWidth(170)
        algorithm_row.addWidget(self.algorithm_input, 1)
        self.error_label = QLabel("")
        self.error_label.setObjectName("Error")
        self.error_label.setWordWrap(True)
        config_layout.addLayout(algorithm_row)
        config_layout.addWidget(self.error_label)
        self.error_label.hide()

        controls = QHBoxLayout()
        self.run_button = QPushButton("Run simulation")
        self.run_button.setObjectName("Primary")
        self.run_button.clicked.connect(lambda: run_callback())
        self.reset_button = QPushButton("Reset to sample")
        self.reset_button.setObjectName("Danger")
        self.reset_button.clicked.connect(lambda: reset_callback())
        controls.addWidget(self.run_button)
        controls.addWidget(self.reset_button)
        controls.addStretch(1)
        config_layout.addLayout(controls)
        outer.addWidget(config_card)

        self.playback = PlaybackController(self)
        playback_card = make_card()
        playback_layout = QVBoxLayout(playback_card)
        playback_layout.setContentsMargins(17, 13, 17, 13)
        playback_layout.setSpacing(10)
        playback_header = QHBoxLayout()
        playback_header.addWidget(section_header("Trace playback"))
        playback_header.addStretch(1)
        self.playback_state_label = QLabel("Run a simulation to prepare a trace")
        self.playback_state_label.setObjectName("PlaybackStatus")
        playback_header.addWidget(self.playback_state_label)
        playback_layout.addLayout(playback_header)
        playback_controls = QHBoxLayout()
        self.play_button = QPushButton("Play")
        self.pause_button = QPushButton("Pause")
        self.resume_button = QPushButton("Resume")
        self.previous_step_button = QPushButton("Previous step")
        self.next_step_button = QPushButton("Next step")
        self.playback_reset_button = QPushButton("Reset")
        self.play_button.clicked.connect(lambda: self.playback.play())
        self.pause_button.clicked.connect(lambda: self.playback.pause())
        self.resume_button.clicked.connect(lambda: self.playback.resume())
        self.previous_step_button.clicked.connect(
            lambda: self.playback.previous_step()
        )
        self.next_step_button.clicked.connect(lambda: self.playback.next_step())
        self.playback_reset_button.clicked.connect(lambda: self.playback.reset())
        for button in (
            self.play_button,
            self.pause_button,
            self.resume_button,
            self.previous_step_button,
            self.next_step_button,
            self.playback_reset_button,
        ):
            playback_controls.addWidget(button)
        playback_controls.addStretch(1)
        playback_controls.addWidget(_section_label("SPEED"))
        self.speed_input = QComboBox()
        for speed in PlaybackController.SPEEDS:
            self.speed_input.addItem(f"{speed:g}x", speed)
        self.speed_input.setCurrentIndex(1)
        self.speed_input.setFixedWidth(92)
        self.speed_input.currentIndexChanged.connect(self._change_playback_speed)
        playback_controls.addWidget(self.speed_input)
        playback_layout.addLayout(playback_controls)
        outer.addWidget(playback_card)

        self.metric_requests = MetricCard("Requests", "-", "Queued cylinders")
        self.metric_movement = MetricCard(
            "Head movement", "-", "Total cylinders moved"
        )
        self.metric_average = MetricCard("Average / request", "-", "Movement per I/O")
        self.metric_algorithm = MetricCard(
            "Selected policy", "-", "Current algorithm"
        )
        metrics = QGridLayout()
        metrics.setHorizontalSpacing(12)
        for column, metric in enumerate(
            (
                self.metric_requests,
                self.metric_movement,
                self.metric_average,
                self.metric_algorithm,
            )
        ):
            metrics.addWidget(metric, 0, column)
            metrics.setColumnStretch(column, 1)
        chart_card = make_card()
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(19, 17, 19, 15)
        chart_layout.setSpacing(7)
        chart_layout.addWidget(
            section_header(
                "Head movement path",
                "Dashed amber lines mark circular jumps",
            )
        )
        self.movement_chart = MovementChart()
        chart_layout.addWidget(self.movement_chart)
        outer.addWidget(chart_card)
        outer.addLayout(metrics)

        explanation_card = make_card()
        explanation_layout = QVBoxLayout(explanation_card)
        explanation_layout.setContentsMargins(19, 16, 19, 17)
        explanation_layout.setSpacing(8)
        explanation_layout.addWidget(
            section_header("Step-by-step explanation", "Updated during playback")
        )
        self.step_label = QLabel("No active trace")
        self.step_label.setObjectName("Accent")
        self.step_label.setStyleSheet("font-weight: 700;")
        self.movement_detail_label = QLabel(
            "Previous cylinder -  ->  Destination cylinder -"
        )
        self.movement_detail_label.setWordWrap(True)
        self.step_distance_label = QLabel("Movement distance: -")
        self.step_distance_label.setObjectName("Muted")
        self.explanation_label = QLabel(
            "Run a simulation to see why each movement is part of the trace."
        )
        self.explanation_label.setWordWrap(True)
        self.explanation_label.setObjectName("Muted")
        explanation_layout.addWidget(self.step_label)
        explanation_layout.addWidget(self.movement_detail_label)
        explanation_layout.addWidget(self.step_distance_label)
        explanation_layout.addWidget(self.explanation_label)
        outer.addWidget(explanation_card)

        result_card = make_card()
        result_layout = QVBoxLayout(result_card)
        result_layout.setContentsMargins(19, 17, 19, 19)
        result_layout.setSpacing(12)
        result_layout.addWidget(
            section_header(
                "Simulation results",
                "Boundary travel and wrap-around are included in movement totals",
            )
        )
        self.sequence_label = QLabel(
            "Run a simulation to see its final service order."
        )
        self.sequence_label.setObjectName("Muted")
        self.sequence_label.setWordWrap(True)
        self.sequence_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        result_layout.addWidget(self.sequence_label)
        self.movement_table = _make_table(
            [
                "Step",
                "Physical movement",
                "Cylinders moved",
                "Movement type",
                "Status",
            ]
        )
        self.movement_table.setMinimumHeight(190)
        result_layout.addWidget(self.movement_table)
        outer.addWidget(result_card)
        for metric in (
            self.metric_requests,
            self.metric_movement,
            self.metric_average,
            self.metric_algorithm,
        ):
            metric.hide()
        for simulation_widget in (
            playback_card,
            chart_card,
            explanation_card,
            result_card,
        ):
            simulation_widget.hide()
        outer.addStretch(1)
        self.current_result: ScheduleResult | None = None
        self.direction: Direction = "right"
        self._last_table_signature: tuple[int, int, bool] | None = None
        self.playback.updated.connect(self._refresh_playback)
        self.movement_chart.plot(
            ScheduleResult("Ready", DEFAULT_HEAD, (), (), 0, 0),
            DEFAULT_CYLINDERS,
        )
        self._refresh_playback()

    def read_configuration(self) -> tuple[list[int], int, int, str, str]:
        queue_text = self.queue_input.text().strip()
        if not queue_text:
            requests: list[int] = []
        else:
            parts = queue_text.split(",")
            if any(not part.strip() for part in parts):
                raise ValueError(
                    "Separate request cylinders with commas; remove empty entries."
                )
            try:
                requests = [int(part.strip()) for part in parts]
            except ValueError as error:
                raise ValueError(
                    "Requests must be comma-separated whole cylinder numbers."
                ) from error
        return (
            requests,
            self.head_input.value(),
            self.cylinders_input.value(),
            self.direction_input.currentData(),
            self.algorithm_input.currentText(),
        )

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()

    def clear_error(self) -> None:
        self.error_label.clear()
        self.error_label.hide()

    def show_result(
        self,
        result: ScheduleResult,
        cylinders: int,
        comparison_totals: dict[str, int],
        direction: Direction,
    ) -> None:
        self.clear_error()
        self.current_result = result
        self.direction = direction
        self._last_table_signature = None
        self.metric_requests.set_value(str(result.request_count), "Queued cylinders")
        self.metric_average.set_value(
            f"{result.average_movement_per_request:.1f}", "Movement per I/O"
        )
        best_total = min(comparison_totals.values())
        best_names = [
            name for name, total in comparison_totals.items() if total == best_total
        ]
        self.metric_algorithm.set_value(
            result.algorithm_name,
            f"Best: {', '.join(best_names)} | {best_total:,} cylinders",
        )
        if result.seek_sequence:
            sequence = "  ->  ".join(
                str(cylinder) for cylinder in result.seek_sequence
            )
        else:
            sequence = "No requests - the head remains at its initial position."
        self.sequence_label.setText(f"Final service order:  {sequence}")
        self.movement_table.setRowCount(len(result.movements))
        for row, step in enumerate(result.movements):
            values = [
                str(row + 1),
                f"{step.start}  ->  {step.end}",
                f"{step.distance:,}",
                step.description,
                "Pending",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column in (0, 2):
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.movement_table.setItem(row, column, item)
        self.movement_chart.plot(result, cylinders)
        self.playback.load_result(result)

    def _change_playback_speed(self, index: int) -> None:
        speed = self.speed_input.itemData(index)
        self.playback.set_speed(float(speed))

    def _refresh_playback(self) -> None:
        result = self.current_result
        state = self.playback.state
        if self.playback_state_label.property("state") != state:
            self.playback_state_label.setProperty("state", state)
            self.playback_state_label.style().unpolish(
                self.playback_state_label
            )
            self.playback_state_label.style().polish(self.playback_state_label)
        self.playback_state_label.setText(
            f"{state.title()}  |  Head {self.playback.current_head:.1f}"
        )
        has_trace = result is not None and bool(result.movements)
        self.play_button.setEnabled(has_trace and state in {"ready", "complete"})
        self.pause_button.setEnabled(has_trace and state == "playing")
        self.resume_button.setEnabled(has_trace and state == "paused")
        self.previous_step_button.setEnabled(
            has_trace
            and (self.playback.progress > 0 or self.playback.completed_steps > 0)
        )
        self.next_step_button.setEnabled(
            has_trace
            and self.playback.completed_steps < len(result.movements)
        )
        self.playback_reset_button.setEnabled(result is not None)
        self.speed_input.setEnabled(has_trace)
        if result is None:
            self.playback_state_label.setText(
                "Run a simulation to prepare a trace"
            )
            self.metric_movement.set_value("-", "Total cylinders moved")
            return

        self.metric_movement.set_value(
            f"{self.playback.total_movement_so_far:.1f}",
            f"of {result.total_head_movement:,} cylinders",
        )
        self.movement_chart.update_animation(
            self.playback.completed_steps,
            self.playback.progress,
            self.playback.current_head,
            self.playback.total_movement_so_far,
        )
        step_index = self.playback.current_step_index
        if step_index is None:
            self.step_label.setText("No movement steps")
            self.movement_detail_label.setText(
                f"The head remains at cylinder {result.initial_head}."
            )
            self.step_distance_label.setText("Movement distance: 0 cylinders")
            self.explanation_label.setText(
                "The request queue is empty, so no head movement is required."
            )
            return

        step = result.movements[step_index]
        self.step_label.setText(
            f"STEP {step_index + 1:02d} / {len(result.movements)}"
        )
        self.movement_detail_label.setText(
            f"Previous cylinder {step.start}  ->  Destination cylinder {step.end}"
        )
        self.step_distance_label.setText(
            f"|{step.end} - {step.start}| = {step.distance} cylinders"
        )
        self.explanation_label.setText(
            explain_movement(result, step_index, self.direction)
        )
        table_signature = (
            self.playback.completed_steps,
            step_index,
            bool(self.playback.progress),
        )
        if table_signature != self._last_table_signature:
            for row in range(self.movement_table.rowCount()):
                status_item = self.movement_table.item(row, 4)
                if row < self.playback.completed_steps:
                    status_item.setText("Completed")
                elif row == self.playback.completed_steps and self.playback.progress:
                    status_item.setText("In progress")
                else:
                    status_item.setText("Pending")
            self.movement_table.selectRow(step_index)
            self._last_table_signature = table_signature

    def reset(self) -> None:
        self.current_result = None
        self._last_table_signature = None
        self.playback.clear()
        self.queue_input.setText(DEFAULT_QUEUE)
        self.head_input.setValue(DEFAULT_HEAD)
        self.cylinders_input.setValue(DEFAULT_CYLINDERS)
        self.direction_input.setCurrentIndex(0)
        self.algorithm_input.setCurrentText("FCFS")
        self.speed_input.setCurrentIndex(1)
        self.clear_error()
        self.metric_requests.set_value("-", "Queued cylinders")
        self.metric_movement.set_value("-", "Total cylinders moved")
        self.metric_average.set_value("-", "Movement per I/O")
        self.metric_algorithm.set_value("-", "Current algorithm")
        self.sequence_label.setText(
            "Run a simulation to see its final service order."
        )
        self.movement_table.setRowCount(0)
        self.movement_chart.plot(
            ScheduleResult("Ready", DEFAULT_HEAD, (), (), 0, 0),
            DEFAULT_CYLINDERS,
        )


class DashboardHome(QWidget):
    """Premium gaming-style dashboard and latest simulation snapshot."""

    def __init__(self, open_simulator: Callable[[], None]) -> None:
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 30)
        layout.setSpacing(18)

        # Page heading
        layout.addWidget(
            make_heading(
                "Command Center",
                "Disk Scheduling Studio  /  Operating Systems Lab",
            )
        )

        # Hero section
        hero = make_card()
        hero.setStyleSheet(
            f"QFrame#Card {{ background-color: {COLORS['surface']}; "
            f"border: 1px solid {COLORS['accent']}; border-radius: 16px; }}"
        )

        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(25, 23, 25, 23)
        hero_layout.setSpacing(20)

        hero_text = QVBoxLayout()
        hero_text.setSpacing(9)

        eyebrow = QLabel("DISK SCHEDULING  /  PERFORMANCE LAB")
        eyebrow.setObjectName("Accent")
        eyebrow.setStyleSheet(
            "font-size: 10px; font-weight: 800; letter-spacing: 2px;"
        )

        title = QLabel("Master Every Disk Movement.")
        title.setStyleSheet(
            f"color: {COLORS['text']}; font-size: 25px; font-weight: 800;"
        )
        title.setWordWrap(True)

        description = QLabel(
            "Simulate, visualize and compare six classic disk scheduling "
            "algorithms with live head movement analysis."
        )
        description.setObjectName("Muted")
        description.setWordWrap(True)

        hero_text.addWidget(eyebrow)
        hero_text.addWidget(title)
        hero_text.addWidget(description)
        hero_layout.addLayout(hero_text, 1)

        launch = QPushButton("LAUNCH SIMULATOR  >")
        launch.setObjectName("Primary")
        launch.setMinimumHeight(44)
        launch.clicked.connect(open_simulator)
        hero_layout.addWidget(
            launch, alignment=Qt.AlignmentFlag.AlignVCenter
        )

        layout.addWidget(hero)

        # Statistics
        stats_heading = section_header(
            "Performance Overview", "LATEST SIMULATION"
        )
        layout.addWidget(stats_heading)

        self.request_metric = MetricCard(
            "Requests", "--", "Total I/O requests"
        )
        self.head_metric = MetricCard(
            "Initial Head", "--", "Starting cylinder"
        )
        self.movement_metric = MetricCard(
            "Head Movement", "--", "Total physical travel"
        )
        self.algorithm_metric = MetricCard(
            "Algorithm", "--", "Selected scheduling policy"
        )

        metric_layout = QGridLayout()
        metric_layout.setHorizontalSpacing(12)
        metric_layout.setVerticalSpacing(12)

        for column, metric in enumerate((
            self.request_metric,
            self.head_metric,
            self.movement_metric,
            self.algorithm_metric,
        )):
            metric_layout.addWidget(metric, 0, column)
            metric_layout.setColumnStretch(column, 1)

        layout.addLayout(metric_layout)

        # Algorithm overview
        algorithms_card = make_card()
        algorithms_layout = QVBoxLayout(algorithms_card)
        algorithms_layout.setContentsMargins(20, 17, 20, 18)
        algorithms_layout.setSpacing(13)
        algorithms_layout.addWidget(
            section_header("Scheduling Arsenal", "6 AVAILABLE POLICIES")
        )

        algorithm_grid = QGridLayout()
        algorithm_grid.setSpacing(10)

        algorithm_info = (
            ("FCFS", "First Come First Served"),
            ("SSTF", "Shortest Seek Time First"),
            ("SCAN", "Elevator Algorithm"),
            ("C-SCAN", "Circular SCAN"),
            ("LOOK", "Optimized SCAN"),
            ("C-LOOK", "Circular LOOK"),
        )

        for index, (name, detail) in enumerate(algorithm_info):
            tile = make_card(inset=True)
            tile_layout = QVBoxLayout(tile)
            tile_layout.setContentsMargins(13, 12, 13, 12)
            tile_layout.setSpacing(5)

            name_label = QLabel(name)
            name_label.setStyleSheet(
                f"color: {COLORS['accent']}; "
                "font-size: 15px; font-weight: 800;"
            )

            detail_label = QLabel(detail)
            detail_label.setObjectName("Muted")
            detail_label.setWordWrap(True)
            detail_label.setStyleSheet("font-size: 10px;")

            tile_layout.addWidget(name_label)
            tile_layout.addWidget(detail_label)

            algorithm_grid.addWidget(tile, index // 3, index % 3)

        algorithms_layout.addLayout(algorithm_grid)
        layout.addWidget(algorithms_card)

        # Latest simulation insights
        overview = make_card()
        overview_layout = QVBoxLayout(overview)
        overview_layout.setContentsMargins(20, 17, 20, 18)
        overview_layout.setSpacing(10)

        overview_layout.addWidget(
            section_header("Simulation Intelligence", "LIVE SUMMARY")
        )

        self.overview_label = QLabel(
            "Your simulation insights will appear here after running "
            "an algorithm."
        )
        self.overview_label.setObjectName("Muted")
        self.overview_label.setWordWrap(True)
        self.overview_label.setMinimumHeight(38)
        overview_layout.addWidget(self.overview_label)

        sample_title = QLabel("DEFAULT TEST WORKLOAD")
        sample_title.setObjectName("Accent")
        sample_title.setStyleSheet(
            "font-size: 10px; font-weight: 800; letter-spacing: 1px;"
        )
        overview_layout.addWidget(sample_title)

        sample = QLabel(DEFAULT_QUEUE)
        sample.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        sample.setStyleSheet(
            f"background-color: {COLORS['input']}; "
            f"color: {COLORS['secondary_text']}; "
            f"border: 1px solid {COLORS['border']}; "
            "border-radius: 9px; padding: 12px; "
            "font-family: Consolas; font-size: 12px;"
        )
        overview_layout.addWidget(sample)
        layout.addWidget(overview)

        # Workflow
        workflow = make_card()
        workflow_layout = QVBoxLayout(workflow)
        workflow_layout.setContentsMargins(20, 16, 20, 17)
        workflow_layout.setSpacing(10)
        workflow_layout.addWidget(section_header("Quick Start Guide"))

        steps = (
            ("01", "CONFIGURE", "Enter requests, head position and disk size."),
            ("02", "SIMULATE", "Run an algorithm and watch head movement."),
            ("03", "COMPARE", "Analyze all six policies and their results."),
        )

        steps_layout = QGridLayout()
        steps_layout.setHorizontalSpacing(15)
        steps_layout.setVerticalSpacing(10)

        for index, (number, heading, detail) in enumerate(steps):
            number_label = QLabel(number)
            number_label.setStyleSheet(
                f"color: {COLORS['accent']}; "
                "font-size: 17px; font-weight: 800;"
            )

            text_layout = QVBoxLayout()
            text_layout.setSpacing(3)

            heading_label = QLabel(heading)
            heading_label.setStyleSheet("font-size: 11px; font-weight: 800;")

            detail_label = QLabel(detail)
            detail_label.setObjectName("Muted")
            detail_label.setWordWrap(True)

            text_layout.addWidget(heading_label)
            text_layout.addWidget(detail_label)

            steps_layout.addWidget(number_label, index, 0)
            steps_layout.addLayout(text_layout, index, 1)

        workflow_layout.addLayout(steps_layout)
        layout.addWidget(workflow)
        layout.addStretch(1)

    def update_result(
        self,
        result: ScheduleResult,
        initial_head: int,
        comparison_totals: dict[str, int],
    ) -> None:
        self.request_metric.set_value(
            str(result.request_count), "Total I/O requests"
        )
        self.head_metric.set_value(
            str(initial_head), "Starting cylinder"
        )
        self.movement_metric.set_value(
            f"{result.total_head_movement:,}", "Total physical travel"
        )
        self.algorithm_metric.set_value(
            result.algorithm_name, "Selected scheduling policy"
        )

        best_total = min(comparison_totals.values())
        best = ", ".join(
            name
            for name, total in comparison_totals.items()
            if total == best_total
        )

        self.overview_label.setText(
            f"{result.algorithm_name} served {result.request_count} requests "
            f"with {result.total_head_movement:,} cylinders of physical travel. "
            f"{best} achieved the lowest movement at {best_total:,} cylinders "
            "for this workload."
        )

class ComparisonPage(QWidget):
    """All-algorithm movement chart and sortable comparison table."""

    def __init__(self, compare_callback: Callable[[], None]) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 35)
        layout.setSpacing(19)
        layout.addWidget(
            make_heading(
                "Algorithm comparison",
                (
                    "Run all six schedulers against the exact queue and disk "
                    "settings in the simulator."
                ),
            )
        )
        action_card = make_card()
        action_layout = QHBoxLayout(action_card)
        action_layout.setContentsMargins(18, 15, 18, 15)
        action_layout.addWidget(
            QLabel("Results always use the current simulator configuration.")
        )
        action_layout.addStretch(1)
        run_button = QPushButton("Run comparison")
        run_button.setObjectName("Primary")
        run_button.clicked.connect(lambda: compare_callback())
        action_layout.addWidget(run_button)
        layout.addWidget(action_card)

        self.winner_card = make_card()
        winner_layout = QVBoxLayout(self.winner_card)
        winner_layout.setContentsMargins(19, 17, 19, 17)
        winner_layout.setSpacing(6)
        winner_layout.addWidget(section_header("Best performer for this workload"))
        self.winner_label = QLabel("Run a comparison to see the most efficient policy.")
        self.winner_label.setObjectName("Muted")
        self.winner_label.setWordWrap(True)
        winner_layout.addWidget(self.winner_label)
        layout.addWidget(self.winner_card)

        chart_card = make_card()
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(19, 17, 19, 14)
        self.chart = ComparisonChart()
        chart_layout.addWidget(self.chart)
        layout.addWidget(chart_card)

        table_card = make_card()
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(19, 17, 19, 19)
        table_layout.setSpacing(11)
        table_layout.addWidget(section_header("Comparison details"))
        self.table = _make_table(
            ["Algorithm", "Requests serviced", "Total movement", "Average / request"]
        )
        self.table.setMinimumHeight(260)
        table_layout.addWidget(self.table)
        layout.addWidget(table_card)
        layout.addStretch(1)

    def show_comparison(
        self, results: dict[str, ScheduleResult], requests: list[int]
    ) -> None:
        totals = {name: result.total_head_movement for name, result in results.items()}
        best_total = min(totals.values())
        best_names = [name for name, value in totals.items() if value == best_total]
        self.winner_label.setText(
            f"{' and '.join(best_names)} lead with {best_total:,} cylinders of "
            f"movement across {len(requests)} requests. "
            "Equal totals are shown as a tie."
        )
        self.winner_label.setStyleSheet(f"color: {COLORS['success']};")
        self.chart.plot(totals)
        self.table.setRowCount(len(results))
        for row, (name, result) in enumerate(results.items()):
            values = [
                name,
                str(result.request_count),
                f"{result.total_head_movement:,}",
                f"{result.average_movement_per_request:.2f}",
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column > 0:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if name in best_names:
                    item.setForeground(QColor(COLORS["text"]))
                self.table.setItem(row, column, item)

    def clear(self) -> None:
        self.winner_label.setText("Run a comparison to see the most efficient policy.")
        self.winner_label.setStyleSheet("")
        self.table.setRowCount(0)
        self.chart.plot({name: 0 for name in ALGORITHMS})


class AlgorithmsPage(QWidget):
    """Short reference cards for each included scheduling strategy."""

    ALGORITHM_INFO = (
        (
            "FCFS",
            "First Come, First Served",
            (
                "Services requests in arrival order. Simple and fair, but the head "
                "may make long, avoidable seeks."
            ),
            "Arrival order",
        ),
        (
            "SSTF",
            "Shortest Seek Time First",
            (
                "Chooses the nearest pending cylinder each time. Often reduces "
                "travel, but distant requests can wait."
            ),
            "Nearest pending request",
        ),
        (
            "SCAN",
            "Elevator",
            (
                "Services requests in one direction, travels to that disk boundary, "
                "then reverses direction."
            ),
            "Disk boundary and reverse",
        ),
        (
            "C-SCAN",
            "Circular SCAN",
            (
                "Sweeps to the disk edge, counts the wrap to the opposite edge, "
                "and serves requests in one direction."
            ),
            "Boundary + circular travel",
        ),
        (
            "LOOK",
            "LOOK",
            (
                "Like SCAN, but reverses at the furthest pending request instead of "
                "traveling to the disk boundary."
            ),
            "Furthest pending request",
        ),
        (
            "C-LOOK",
            "Circular LOOK",
            (
                "Like C-SCAN, but wraps between the last and first pending requests "
                "without visiting disk edges."
            ),
            "Last-to-first request jump",
        ),
    )

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 25, 30, 35)
        layout.setSpacing(19)
        layout.addWidget(
            make_heading(
                "Algorithm reference",
                (
                    "A quick guide to the service policies and physical travel "
                    "modeled in this lab."
                ),
            )
        )
        grid = QGridLayout()
        grid.setHorizontalSpacing(13)
        grid.setVerticalSpacing(13)
        for index, (name, full_name, description, behavior) in enumerate(
            self.ALGORITHM_INFO
        ):
            card = make_card()
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 17, 18, 18)
            card_layout.setSpacing(9)
            title_row = QHBoxLayout()
            algorithm = QLabel(name)
            algorithm.setObjectName("Accent")
            algorithm.setStyleSheet("font-size: 16px; font-weight: 700;")
            full = QLabel(full_name)
            full.setObjectName("Muted")
            title_row.addWidget(algorithm)
            title_row.addStretch(1)
            title_row.addWidget(full)
            card_layout.addLayout(title_row)
            text = QLabel(description)
            text.setWordWrap(True)
            text.setMinimumHeight(61)
            card_layout.addWidget(text)
            card_layout.addWidget(
                _section_label(f"TRAVEL MODEL  |  {behavior.upper()}")
            )
            grid.addWidget(card, index // 2, index % 2)
        layout.addLayout(grid)
        note = make_card()
        note_layout = QVBoxLayout(note)
        note_layout.setContentsMargins(18, 16, 18, 16)
        note_layout.addWidget(
            QLabel(
                "Accounting note: the seek sequence contains only serviced requests. "
                "Physical movement steps separately include SCAN boundary travel and "
                "C-SCAN/C-LOOK circular jumps; every such distance contributes "
                "to the total."
            )
        )
        note_layout.itemAt(0).widget().setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch(1)


class MainWindow(QMainWindow):
    """Top-level window, sidebar navigation, and simulation coordination."""

    SIMULATION_PAGE_INDEX = 4

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Disk Scheduling Studio")
        self.setMinimumSize(1080, 720)
        self.resize(1420, 930)
        self.setStyleSheet(APP_STYLESHEET)
        self._active_result: ScheduleResult | None = None

        central = QWidget()
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.setCentralWidget(central)

        # Premium Gaming Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(218)

        sidebar.setStyleSheet(
            f"QFrame#Sidebar {{ background-color: {COLORS['sidebar']}; "
            f"border-right: 1px solid {COLORS['border']}; }}"
        )

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 22, 14, 16)
        sidebar_layout.setSpacing(9)

        # Brand
        brand_mark = QLabel("DS")
        brand_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_mark.setFixedSize(42, 42)
        brand_mark.setStyleSheet(
            f"background-color: {COLORS['accent']}; "
            f"color: {COLORS['button_primary_text']}; "
            "border-radius: 12px; font-size: 15px; font-weight: 900;"
        )

        brand_title = QLabel("DISK STUDIO")
        brand_title.setStyleSheet(
            f"color: {COLORS['text']}; "
            "font-size: 14px; font-weight: 900; letter-spacing: 1px;"
        )

        brand_subtitle = QLabel("PERFORMANCE LAB")
        brand_subtitle.setStyleSheet(
            f"color: {COLORS['muted']}; "
            "font-size: 9px; font-weight: 700; letter-spacing: 1px;"
        )

        brand_text = QVBoxLayout()
        brand_text.setSpacing(3)
        brand_text.addWidget(brand_title)
        brand_text.addWidget(brand_subtitle)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        brand.addWidget(brand_mark)
        brand.addLayout(brand_text)
        brand.addStretch(1)
        sidebar_layout.addLayout(brand)

        sidebar_layout.addSpacing(28)

        workspace = QLabel("WORKSPACE")
        workspace.setStyleSheet(
            f"color: {COLORS['muted']}; "
            "font-size: 10px; font-weight: 800; letter-spacing: 2px;"
        )
        sidebar_layout.addWidget(workspace)
        sidebar_layout.addSpacing(5)

        # Page stack - original order preserved
        self.pages = QStackedWidget()
        self.home_page = DashboardHome(lambda: self.navigate(1))
        self.simulator_page = SimulatorPage(
            self.run_simulation, self.reset_simulation
        )
        self.simulation_page = SimulationPage(
            self.simulator_page.playback,
            lambda: self.navigate(1),
            self.run_simulation_from_page,
            self.reset_simulation,
        )
        self.comparison_page = ComparisonPage(self.run_comparison)
        self.algorithms_page = AlgorithmsPage()

        page_widgets = [
            self.home_page,
            self.simulator_page,
            self.comparison_page,
            self.algorithms_page,
        ]
        page_names = ["Dashboard", "Simulator", "Compare", "Algorithms"]
        page_numbers = ["01", "02", "03", "04"]

        self.nav_buttons: list[QPushButton] = []

        for index, (name, number) in enumerate(
            zip(page_names, page_numbers)
        ):
            button = QPushButton(f"   {number}      {name}")
            button.setObjectName("Nav")
            button.setCheckable(True)
            button.setMinimumHeight(43)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(
                f"""
                QPushButton#Nav {{
                    background-color: transparent;
                    color: {COLORS['secondary_text']};
                    border: 1px solid transparent;
                    border-radius: 9px;
                    text-align: left;
                    padding-left: 5px;
                    font-size: 12px;
                    font-weight: 650;
                }}
                QPushButton#Nav:hover {{
                    background-color: {COLORS['raised']};
                    color: {COLORS['text']};
                    border: 1px solid {COLORS['border']};
                }}
                QPushButton#Nav:checked {{
                    background-color: {COLORS['raised']};
                    color: {COLORS['accent']};
                    border: 1px solid {COLORS['accent']};
                    font-weight: 800;
                }}
                """
            )
            button.clicked.connect(
                _navigation_handler(self.navigate, index)
            )
            sidebar_layout.addWidget(button)
            self.nav_buttons.append(button)
            self.pages.addWidget(_scroll_page(page_widgets[index]))

        self.pages.addWidget(self.simulation_page)

        sidebar_layout.addStretch(1)

        # Footer card
        footer = QFrame()
        footer.setStyleSheet(
            f"QFrame {{ background-color: {COLORS['surface']}; "
            f"border: 1px solid {COLORS['border']}; "
            "border-radius: 10px; }}"
        )

        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(11, 10, 11, 10)
        footer_layout.setSpacing(5)

        footer_title = QLabel("SCHEDULING LAB")
        footer_title.setStyleSheet(
            f"color: {COLORS['accent']}; "
            "font-size: 10px; font-weight: 900;"
        )

        footer_text = QLabel(
            "Six classic disk scheduling policies"
        )
        footer_text.setWordWrap(True)
        footer_text.setStyleSheet(
            f"color: {COLORS['muted']}; font-size: 10px; "
            "border: none;"
        )

        footer_layout.addWidget(footer_title)
        footer_layout.addWidget(footer_text)
        sidebar_layout.addWidget(footer)

        # Keep original content geometry: no additional top header.
        root.addWidget(sidebar)
        root.addWidget(self.pages, 1)
        self.navigate(1)

    def navigate(self, page_index: int) -> None:
        if (
            self.pages.currentWidget() is self.simulation_page
            and page_index != self.SIMULATION_PAGE_INDEX
        ):
            self.simulation_page.pause_if_playing()
            self.simulation_page.copy_configuration_to(self.simulator_page)
        self.pages.setCurrentIndex(page_index)
        selected_navigation_index = (
            1 if page_index == self.SIMULATION_PAGE_INDEX else page_index
        )
        for index, button in enumerate(self.nav_buttons):
            button.setChecked(index == selected_navigation_index)

    def _read_and_run(
        self,
    ) -> tuple[list[int], int, int, str, dict[str, ScheduleResult]]:
        requests, head, cylinders, direction, selected_name = (
            self.simulator_page.read_configuration()
        )
        all_results = {
            name: algorithm(requests, head, cylinders, direction)
            for name, algorithm in ALGORITHMS.items()
        }
        return requests, head, cylinders, selected_name, all_results

    def run_simulation(self) -> None:
        try:
            requests, head, cylinders, selected_name, results = self._read_and_run()
        except ValueError as error:
            self.simulator_page.show_error(str(error))
            self.simulation_page.show_error(str(error))
            return
        self._active_result = results[selected_name]
        self.simulator_page.clear_error()
        self.simulation_page.clear_error()
        self.simulation_page.show_result(
            self._active_result,
            requests,
            cylinders,
            self.simulator_page.direction_input.currentData(),
        )
        self.home_page.update_result(
            self._active_result,
            head,
            {name: result.total_head_movement for name, result in results.items()},
        )
        self.comparison_page.show_comparison(results, requests)
        self.navigate(self.SIMULATION_PAGE_INDEX)

    def run_simulation_from_page(self) -> None:
        """Validate staged command-center settings through the existing form."""
        self.simulation_page.pause_if_playing()
        self.simulation_page.copy_configuration_to(self.simulator_page)
        self.run_simulation()

    def run_comparison(self) -> None:
        try:
            requests, _, _, _, results = self._read_and_run()
        except ValueError as error:
            self.simulator_page.show_error(str(error))
            self.navigate(1)
            return
        self.simulator_page.clear_error()
        self.comparison_page.show_comparison(results, requests)

    def reset_simulation(self) -> None:
        self._active_result = None
        self.simulator_page.reset()
        self.simulation_page.clear()
        requests, head, cylinders, direction, selected_name = (
            self.simulator_page.read_configuration()
        )
        self.simulation_page.set_configuration(
            requests, head, cylinders, direction, selected_name
        )
        self.comparison_page.clear()
        self.home_page.request_metric.set_value("-", "Most recent workload")
        self.home_page.head_metric.set_value("-", "Starting cylinder")
        self.home_page.movement_metric.set_value("-", "Total travel")
        self.home_page.algorithm_metric.set_value("-", "Selected policy")
        self.home_page.overview_label.setText(
            "Load a request queue in the simulator to generate a service trace "
            "and movement analysis."
        )

