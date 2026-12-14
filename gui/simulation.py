"""Three-column command center for an active disk scheduling simulation."""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import Qt
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from algorithms.models import Direction, ScheduleResult
from gui.components import MetricCard, make_card, section_header
from gui.playback import PlaybackController, explain_movement
from gui.visualization import MovementChart


ALGORITHM_SUMMARIES = {
    "FCFS": "Services requests in their original arrival order.",
    "SSTF": "Selects the closest pending request at each step.",
    "SCAN": "Sweeps to a disk boundary, then reverses direction.",
    "C-SCAN": "Sweeps in one direction and wraps at the disk boundaries.",
    "LOOK": "Reverses at the furthest pending request, not the disk edge.",
    "C-LOOK": "Wraps between pending-request extremes without visiting edges.",
}


def _stat_card(title: str, compact: bool = False) -> MetricCard:
    card = MetricCard(title, "-")
    card.hint.hide()
    card.setMinimumWidth(0)
    card.setSizePolicy(
        QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
    )
    card.label.setMinimumWidth(0)
    card.label.setWordWrap(True)
    card.value.setMinimumWidth(0)
    card.value.setWordWrap(True)
    card.layout().setContentsMargins(10, 7, 10, 7)
    card.layout().setSpacing(2)
    card.value.setStyleSheet(
        "font-size: 15px; font-weight: 700;"
        if compact
        else "font-size: 20px; font-weight: 700;"
    )
    card.setMinimumHeight(43 if compact else 64)
    return card


def _summary_field(title: str) -> tuple[QWidget, QLabel]:
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(1)
    caption = QLabel(title.upper())
    caption.setObjectName("Muted")
    caption.setStyleSheet("font-size: 9px; font-weight: 700;")
    value = QLabel("-")
    value.setObjectName("SectionTitle")
    value.setStyleSheet("font-size: 13px;")
    layout.addWidget(caption)
    layout.addWidget(value)
    return container, value


def _field(label_text: str, control: QWidget) -> QWidget:
    field = QWidget()
    layout = QVBoxLayout(field)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(3)
    label = QLabel(label_text.upper())
    label.setObjectName("Muted")
    label.setStyleSheet("font-size: 9px; font-weight: 700;")
    layout.addWidget(label)
    layout.addWidget(control)
    return field


def _scroll_area(content: QWidget, minimum_width: int) -> QScrollArea:
    scroll = QScrollArea()
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidgetResizable(True)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setMinimumWidth(minimum_width)
    scroll.setWidget(content)
    return scroll


class SimulationPage(QWidget):
    """Live command center with staged configuration and synchronized playback."""

    def __init__(
        self,
        playback: PlaybackController,
        back_callback: Callable[[], None],
        run_callback: Callable[[], None],
        reset_callback: Callable[[], None],
    ) -> None:
        super().__init__()
        self.playback = playback
        self.result: ScheduleResult | None = None
        self.direction: Direction = "right"
        self._selected_trace_index: int | None = None
        self._loading_configuration = False

        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(10, 8, 10, 9)
        page_layout.setSpacing(8)
        self._build_header(page_layout, back_callback)
        self._build_columns(page_layout, run_callback, reset_callback)

        self.movement_chart.plot(
            ScheduleResult("Ready", 0, (), (), 0, 0),
            1,
        )
        self.playback.updated.connect(self._refresh)
        self._refresh()

    def _build_header(
        self, page_layout: QVBoxLayout, back_callback: Callable[[], None]
    ) -> None:
        header = QHBoxLayout()
        header.setSpacing(10)
        self.back_button = QPushButton("Back to Configuration")
        self.back_button.clicked.connect(lambda: back_callback())
        header.addWidget(self.back_button)

        title_block = QVBoxLayout()
        title_block.setContentsMargins(0, 0, 0, 0)
        title_block.setSpacing(1)
        title = QLabel("Disk Scheduling Simulator")
        title.setObjectName("PageTitle")
        title.setStyleSheet("font-size: 20px;")
        title_block.addWidget(title)
        subtitle = QLabel("COMMAND CENTER  |  LIVE DISK-HEAD SIMULATION")
        subtitle.setObjectName("Muted")
        subtitle.setStyleSheet("font-size: 9px; font-weight: 700;")
        title_block.addWidget(subtitle)
        header.addLayout(title_block, 1)

        self.algorithm_badge = QLabel("-")
        self.algorithm_badge.setObjectName("AlgorithmBadge")
        header.addWidget(self.algorithm_badge)
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("PlaybackStatus")
        header.addWidget(self.status_label)
        self.header_head = QLabel("HEAD  -")
        self.header_head.setObjectName("Muted")
        header.addWidget(self.header_head)
        self.header_step = QLabel("STEP  -")
        self.header_step.setObjectName("Muted")
        header.addWidget(self.header_step)
        page_layout.addLayout(header)

    def _build_columns(
        self,
        page_layout: QVBoxLayout,
        run_callback: Callable[[], None],
        reset_callback: Callable[[], None],
    ) -> None:
        self.column_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.column_splitter.setChildrenCollapsible(False)
        self.column_splitter.setHandleWidth(6)

        # Keep the configuration controls available internally so existing
        # configuration-preservation methods continue working.
        configuration_content = self._build_configuration_panel(
            run_callback, reset_callback
        )
        self.left_scroll = _scroll_area(configuration_content, 244)
        self.left_scroll.setObjectName("ConfigurationPanel")
        self.left_scroll.setParent(self)
        self.left_scroll.hide()

        # Left column: live graph, movement details and playback.
        center = self._build_live_panel()
        center.setMinimumWidth(310)
        center.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        self.center_panel = center

        # Right column: metrics, seek sequence and movement trace.
        right_content = self._build_results_panel()
        self.right_scroll = _scroll_area(right_content, 300)
        self.right_scroll.setObjectName("ResultsPanel")

        self.column_splitter.addWidget(center)
        self.column_splitter.addWidget(self.right_scroll)
        self.column_splitter.setStretchFactor(0, 1)
        self.column_splitter.setStretchFactor(1, 1)
        self.column_splitter.setSizes([600, 600])

        self.column_splitter.splitterMoved.connect(
            lambda _position, _index: self._update_responsive_labels()
        )
        self._update_responsive_labels()
        page_layout.addWidget(self.column_splitter, 1)
    def _build_configuration_panel(
        self,
        run_callback: Callable[[], None],
        reset_callback: Callable[[], None],
    ) -> QWidget:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        settings_card = make_card()
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(9, 7, 9, 7)
        settings_layout.setSpacing(5)
        settings_layout.addWidget(section_header("Disk configuration"))

        self.head_input = QSpinBox()
        self.head_input.setRange(0, 1_000_000)
        self.head_input.setButtonSymbols(
            QAbstractSpinBox.ButtonSymbols.NoButtons
        )
        self.head_input.setFixedWidth(90)
        self.cylinders_input = QSpinBox()
        self.cylinders_input.setRange(1, 1_000_001)
        self.cylinders_input.setButtonSymbols(
            QAbstractSpinBox.ButtonSymbols.NoButtons
        )
        self.cylinders_input.setFixedWidth(90)
        settings_grid = QGridLayout()
        settings_grid.setHorizontalSpacing(5)
        settings_grid.setVerticalSpacing(3)
        settings_grid.addWidget(_field("Initial head", self.head_input), 0, 0)
        settings_grid.addWidget(
            _field("Total cylinders", self.cylinders_input), 0, 1
        )

        self.minimum_cylinder_value = QLabel("0")
        self.maximum_cylinder_value = QLabel("199")
        self.minimum_cylinder_value.setObjectName("SectionTitle")
        self.maximum_cylinder_value.setObjectName("SectionTitle")
        minimum_field = QWidget()
        minimum_layout = QVBoxLayout(minimum_field)
        minimum_layout.setContentsMargins(0, 0, 0, 0)
        minimum_layout.setSpacing(1)
        minimum_caption = QLabel("MINIMUM CYLINDER")
        minimum_caption.setObjectName("Muted")
        minimum_caption.setStyleSheet("font-size: 9px; font-weight: 700;")
        minimum_layout.addWidget(minimum_caption)
        minimum_layout.addWidget(self.minimum_cylinder_value)
        maximum_field = QWidget()
        maximum_layout = QVBoxLayout(maximum_field)
        maximum_layout.setContentsMargins(0, 0, 0, 0)
        maximum_layout.setSpacing(1)
        maximum_caption = QLabel("MAXIMUM CYLINDER")
        maximum_caption.setObjectName("Muted")
        maximum_caption.setStyleSheet("font-size: 9px; font-weight: 700;")
        maximum_layout.addWidget(maximum_caption)
        maximum_layout.addWidget(self.maximum_cylinder_value)
        settings_grid.addWidget(minimum_field, 1, 0)
        settings_grid.addWidget(maximum_field, 1, 1)
        settings_layout.addLayout(settings_grid)
        layout.addWidget(settings_card)

        queue_card = make_card()
        queue_layout = QVBoxLayout(queue_card)
        queue_layout.setContentsMargins(9, 7, 9, 7)
        queue_layout.setSpacing(4)
        queue_header = QHBoxLayout()
        queue_header.addWidget(section_header("Request queue"))
        queue_header.addStretch(1)
        self.request_count_label = QLabel("0 requests")
        self.request_count_label.setObjectName("Muted")
        queue_header.addWidget(self.request_count_label)
        queue_layout.addLayout(queue_header)

        self.request_list = QListWidget()
        self.request_list.setMinimumHeight(78)
        self.request_list.setMaximumHeight(105)
        self.request_list.setUniformItemSizes(True)
        self.request_list.currentRowChanged.connect(
            lambda _row: self.remove_request_button.setEnabled(
                self.request_list.currentRow() >= 0
            )
        )
        queue_layout.addWidget(self.request_list)

        add_row = QHBoxLayout()
        add_row.setSpacing(4)
        self.add_request_input = QSpinBox()
        self.add_request_input.setRange(0, 199)
        self.add_request_input.setButtonSymbols(
            QAbstractSpinBox.ButtonSymbols.NoButtons
        )
        self.add_request_input.setFixedWidth(90)
        self.add_request_input.setToolTip("Cylinder number to add to the queue")
        self.add_request_button = QPushButton("Add Request")
        self.add_request_button.setToolTip("Add Request to the pending queue")
        self.add_request_button.setAccessibleName("Add Request")
        self.add_request_button.clicked.connect(self._add_request)
        add_row.addWidget(self.add_request_input, 1)
        add_row.addWidget(self.add_request_button)
        queue_layout.addLayout(add_row)

        queue_actions = QHBoxLayout()
        self.remove_request_button = QPushButton("Remove selected")
        self.remove_request_button.setToolTip("Remove the selected request")
        self.remove_request_button.setAccessibleName("Remove selected request")
        self.remove_request_button.setEnabled(False)
        self.remove_request_button.clicked.connect(self._remove_selected_request)
        self.clear_requests_button = QPushButton("Clear")
        self.clear_requests_button.setToolTip("Clear all requests in the queue")
        self.clear_requests_button.clicked.connect(self._clear_requests)
        queue_actions.addWidget(self.remove_request_button, 1)
        queue_actions.addWidget(self.clear_requests_button, 1)
        queue_layout.addLayout(queue_actions)
        layout.addWidget(queue_card)

        options_card = make_card()
        options_layout = QVBoxLayout(options_card)
        options_layout.setContentsMargins(9, 7, 9, 7)
        options_layout.setSpacing(4)
        self.algorithm_input = QComboBox()
        self.algorithm_input.addItems(ALGORITHM_SUMMARIES)
        self.direction_input = QComboBox()
        self.direction_input.addItem("Right", "right")
        self.direction_input.addItem("Left", "left")
        options_layout.addWidget(_field("Scheduling algorithm", self.algorithm_input))
        self.direction_field = _field("Sweep direction", self.direction_input)
        options_layout.addWidget(self.direction_field)
        self.algorithm_input.currentTextChanged.connect(
            self._update_direction_visibility
        )
        self._update_direction_visibility(self.algorithm_input.currentText())
        layout.addWidget(options_card)

        self.error_label = QLabel()
        self.error_label.setObjectName("Error")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)
        self.draft_status_label = QLabel(
            "Changes apply only when you run the simulation."
        )
        self.draft_status_label.setObjectName("Muted")
        self.draft_status_label.setWordWrap(True)
        self.draft_status_label.setStyleSheet("font-size: 10px;")
        layout.addWidget(self.draft_status_label)

        actions = QHBoxLayout()
        actions.setSpacing(4)
        self.run_button = QPushButton("Run Simulation")
        self.run_button.setObjectName("Primary")
        self.run_button.clicked.connect(lambda: run_callback())
        self.config_reset_button = QPushButton("Reset")
        self.config_reset_button.setObjectName("Danger")
        self.config_reset_button.clicked.connect(lambda: reset_callback())
        actions.addWidget(self.run_button, 1)
        actions.addWidget(self.config_reset_button)
        layout.addLayout(actions)
        layout.addStretch(1)

        self.head_input.valueChanged.connect(self._mark_configuration_dirty)
        self.cylinders_input.valueChanged.connect(self._disk_size_changed)
        self.cylinders_input.valueChanged.connect(self._mark_configuration_dirty)
        self.algorithm_input.currentIndexChanged.connect(
            self._mark_configuration_dirty
        )
        self.direction_input.currentIndexChanged.connect(
            self._mark_configuration_dirty
        )
        self.algorithm_input.currentTextChanged.connect(
            self._update_algorithm_description
        )
        return content

    def _update_direction_visibility(self, algorithm: str) -> None:
        needs_direction = algorithm in {"SCAN", "C-SCAN", "LOOK", "C-LOOK"}
        self.direction_field.setVisible(needs_direction)
    def _build_live_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)

        graph_card = make_card()
        graph_layout = QVBoxLayout(graph_card)
        graph_layout.setContentsMargins(12, 9, 12, 10)
        graph_layout.setSpacing(4)
        graph_layout.addWidget(
            section_header("Disk-head movement")
        )
        self.movement_chart = MovementChart()
        self.movement_chart.setMinimumSize(280, 240)
        self.movement_chart.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        graph_layout.addWidget(self.movement_chart, 1)
        layout.addWidget(graph_card, 1)

        movement_card = make_card()
        movement_layout = QHBoxLayout(movement_card)
        movement_layout.setContentsMargins(10, 6, 10, 6)
        movement_layout.setSpacing(8)
        self.movement_values: dict[str, QLabel] = {}
        for key, title in (
            ("previous", "From"),
            ("distance", "Move"),
            ("next", "To"),
            ("total", "Total"),
        ):
            field, value = _summary_field(title)
            field.setToolTip(
                {
                    "previous": "Previous cylinder",
                    "distance": "Current movement distance",
                    "next": "Next cylinder",
                    "total": "Total head movement so far",
                }[key]
            )
            self.movement_values[key] = value
            movement_layout.addWidget(field, 1)
        layout.addWidget(movement_card)

        self.explanation_label = QLabel("Run a simulation to inspect its movement.")
        self.explanation_label.setObjectName("Muted")
        self.explanation_label.setWordWrap(True)
        self.explanation_label.setMaximumHeight(46)
        layout.addWidget(self.explanation_label)

        playback_card = make_card()
        playback_layout = QVBoxLayout(playback_card)
        playback_layout.setContentsMargins(10, 7, 10, 7)
        playback_layout.setSpacing(5)
        transport = QHBoxLayout()
        transport.setSpacing(5)
        self.play_button = QPushButton("Play")
        self.pause_button = QPushButton("Pause")
        self.resume_button = QPushButton("Resume")
        for button, callback in (
            (self.play_button, self.playback.play),
            (self.pause_button, self.playback.pause),
            (self.resume_button, self.playback.resume),
        ):
            button.clicked.connect(lambda _checked=False, action=callback: action())
            transport.addWidget(button)
        transport.addStretch(1)
        speed_label = QLabel("SPEED")
        speed_label.setObjectName("Muted")
        speed_label.setStyleSheet("font-size: 9px; font-weight: 700;")
        transport.addWidget(speed_label)
        self.speed_input = QComboBox()
        for speed in PlaybackController.SPEEDS:
            self.speed_input.addItem(f"{speed:g}x", speed)
        self.speed_input.setFixedWidth(82)
        self.speed_input.setCurrentIndex(1)
        self.speed_input.currentIndexChanged.connect(self._change_speed)
        transport.addWidget(self.speed_input)
        playback_layout.addLayout(transport)

        step_controls = QHBoxLayout()
        step_controls.setSpacing(5)
        self.previous_step_button = QPushButton("Previous Step")
        self.next_step_button = QPushButton("Next Step")
        self.reset_button = QPushButton("Reset Playback")
        self.previous_step_button.setToolTip("Go to the previous movement step")
        self.next_step_button.setToolTip("Advance by one movement step")
        self.reset_button.setToolTip("Return playback to the initial head position")
        self.previous_step_button.setAccessibleName("Previous Step")
        self.next_step_button.setAccessibleName("Next Step")
        self.reset_button.setAccessibleName("Reset Playback")
        self.previous_step_button.clicked.connect(
            lambda: self.playback.previous_step()
        )
        self.next_step_button.clicked.connect(lambda: self.playback.next_step())
        self.reset_button.clicked.connect(lambda: self.playback.reset())
        step_controls.addWidget(self.previous_step_button)
        step_controls.addWidget(self.next_step_button)
        step_controls.addStretch(1)
        step_controls.addWidget(self.reset_button)
        playback_layout.addLayout(step_controls)
        layout.addWidget(playback_card)
        return panel

    def _build_results_panel(self) -> QWidget:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)

        metrics_card = make_card()
        metrics_layout = QGridLayout(metrics_card)
        metrics_layout.setContentsMargins(10, 8, 10, 8)
        metrics_layout.setHorizontalSpacing(7)
        metrics_layout.setVerticalSpacing(7)
        self.stats = {
            "total_movement": _stat_card("Total movement"),
            "request_count": _stat_card("Number of requests"),
            "average_movement": _stat_card("Average / request"),
            "current_head": _stat_card("Current head"),
            "initial_head": _stat_card("Initial head", compact=True),
            "completed_requests": _stat_card("Completed", compact=True),
            "remaining_requests": _stat_card("Remaining", compact=True),
            "current_step": _stat_card("Current step", compact=True),
        }
        for index, key in enumerate(
            ("total_movement", "request_count", "average_movement", "current_head")
        ):
            metrics_layout.addWidget(self.stats[key], index // 2, index % 2)
        for key in (
            "initial_head",
            "completed_requests",
            "remaining_requests",
            "current_step",
        ):
            self.stats[key].setParent(metrics_card)
            self.stats[key].hide()
        self.live_status_summary = QLabel()
        self.live_status_summary.setObjectName("Muted")
        self.live_status_summary.setWordWrap(True)
        self.live_status_summary.setStyleSheet("font-size: 10px;")
        metrics_layout.addWidget(self.live_status_summary, 2, 0, 1, 2)
        layout.addWidget(metrics_card)

        sequence_card = make_card()
        sequence_layout = QVBoxLayout(sequence_card)
        sequence_layout.setContentsMargins(10, 8, 10, 8)
        sequence_layout.setSpacing(5)
        sequence_layout.addWidget(section_header("Seek sequence"))
        self.sequence_text = QPlainTextEdit()
        self.sequence_text.setReadOnly(True)
        self.sequence_text.setMaximumHeight(66)
        self.sequence_text.setPlaceholderText("Run a simulation to see service order.")
        self.sequence_text.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        sequence_layout.addWidget(self.sequence_text)
        self.algorithm_description = QLabel(ALGORITHM_SUMMARIES["FCFS"])
        self.algorithm_description.setObjectName("Muted")
        self.algorithm_description.setWordWrap(True)
        self.algorithm_description.setMaximumHeight(38)
        sequence_layout.addWidget(self.algorithm_description)
        layout.addWidget(sequence_card)

        trace_card = make_card()
        trace_layout = QVBoxLayout(trace_card)
        trace_layout.setContentsMargins(10, 8, 10, 9)
        trace_layout.setSpacing(5)
        trace_layout.addWidget(section_header("Movement trace"))
        self.trace_table = QTableWidget(0, 5)
        self.trace_table.setHorizontalHeaderLabels(
            ["Step", "Prev", "Head", "Move", "Why"]
        )
        for column, tooltip in enumerate(
            (
                "Movement step number",
                "Previous cylinder",
                "Current cylinder",
                "Movement distance",
                "Explanation of the movement",
            )
        ):
            self.trace_table.horizontalHeaderItem(column).setToolTip(tooltip)
        self.trace_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.trace_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.trace_table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )
        self.trace_table.setWordWrap(True)
        self.trace_table.setShowGrid(False)
        self.trace_table.verticalHeader().setVisible(False)
        self.trace_table.verticalHeader().setDefaultSectionSize(42)
        self.trace_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.trace_table.setColumnHidden(4, True)
        self.trace_table.setMinimumHeight(160)
        self.trace_table.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        trace_layout.addWidget(self.trace_table)
        layout.addWidget(trace_card, 1)

        summary_card = make_card()
        summary_layout = QVBoxLayout(summary_card)
        summary_layout.setContentsMargins(10, 8, 10, 9)
        summary_layout.setSpacing(5)
        summary_layout.addWidget(section_header("Configuration summary"))

        self.configuration_values: dict[str, QLabel] = {}
        summary_grid = QGridLayout()
        summary_grid.setHorizontalSpacing(8)
        summary_grid.setVerticalSpacing(5)
        for index, (key, title) in enumerate(
            (
                ("initial_head", "Initial head"),
                ("cylinders", "Total cylinders"),
                ("direction", "Direction"),
                ("algorithm", "Algorithm"),
            )
        ):
            field, value = _summary_field(title)
            self.configuration_values[key] = value
            summary_grid.addWidget(field, index // 2, index % 2)
        summary_layout.addLayout(summary_grid)
        layout.addWidget(summary_card)
        summary_card.setVisible(False)
        return content

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if not hasattr(self, "center_panel"):
            return
        self._update_responsive_labels()

    def _update_responsive_labels(self) -> None:
        if not hasattr(self, "center_panel"):
            return
        compact_center = self.center_panel.width() < 430
        self.previous_step_button.setText(
            "Previous" if compact_center else "Previous Step"
        )
        self.next_step_button.setText("Next" if compact_center else "Next Step")
        self.reset_button.setText("Reset" if compact_center else "Reset Playback")
        compact_left = self.left_scroll.viewport().width() < 255
        self.add_request_button.setText("Add" if compact_left else "Add Request")
        self.remove_request_button.setText(
            "Remove" if compact_left else "Remove selected"
        )

    def set_configuration(
        self,
        requests: Sequence[int],
        head: int,
        cylinders: int,
        direction: Direction,
        algorithm: str,
    ) -> None:
        """Load a configuration without changing the active scheduling result."""
        self._loading_configuration = True
        self.request_list.clear()
        for request in requests:
            self._append_request(int(request), mark_dirty=False)
        self.head_input.setValue(head)
        self.cylinders_input.setValue(cylinders)
        direction_index = self.direction_input.findData(direction)
        if direction_index >= 0:
            self.direction_input.setCurrentIndex(direction_index)
        algorithm_index = self.algorithm_input.findText(algorithm)
        if algorithm_index >= 0:
            self.algorithm_input.setCurrentIndex(algorithm_index)
        self._loading_configuration = False
        self._disk_size_changed(cylinders)
        self._update_configuration_summary()
        self.draft_status_label.setText(
            "Changes apply only when you run the simulation."
        )
        self.clear_error()
        self._update_algorithm_description(algorithm)

    def copy_configuration_to(self, configuration_page: QWidget) -> None:
        """Copy the staged controls to the existing validated form."""
        configuration_page.queue_input.setText(self._request_text())
        configuration_page.head_input.setValue(self.head_input.value())
        configuration_page.cylinders_input.setValue(self.cylinders_input.value())
        direction_index = configuration_page.direction_input.findData(
            self.direction_input.currentData()
        )
        if direction_index >= 0:
            configuration_page.direction_input.setCurrentIndex(direction_index)
        configuration_page.algorithm_input.setCurrentText(
            self.algorithm_input.currentText()
        )

    def show_result(
        self,
        result: ScheduleResult,
        requests: list[int],
        cylinders: int,
        direction: Direction,
    ) -> None:
        """Load a completed algorithm result into the live command center."""
        self.result = result
        self.direction = direction
        self._selected_trace_index = None
        self.set_configuration(
            requests,
            result.initial_head,
            cylinders,
            direction,
            result.algorithm_name,
        )
        self.algorithm_badge.setText(result.algorithm_name)
        self.sequence_text.setPlainText(
            "  ->  ".join(str(cylinder) for cylinder in result.seek_sequence)
            if result.seek_sequence
            else "No requests - the head remains at its initial position."
        )

        self.trace_table.setRowCount(0)
        self.movement_chart.plot(result, cylinders)
        self.playback.load_result(result)

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()

    def clear_error(self) -> None:
        self.error_label.clear()
        self.error_label.hide()

    def clear(self) -> None:
        """Clear the displayed result while leaving staged settings intact."""
        self.result = None
        self._selected_trace_index = None
        self.trace_table.setRowCount(0)
        self.sequence_text.clear()
        self.algorithm_badge.setText("-")
        self.movement_chart.plot(
            ScheduleResult("Ready", 0, (), (), 0, 0),
            max(self.cylinders_input.value(), 1),
        )
        self.clear_error()
        self.playback.clear()

    def pause_if_playing(self) -> None:
        """Stop hidden playback when the user leaves the command center."""
        if self.playback.state == "playing":
            self.playback.pause()

    def _add_request(self) -> None:
        self._append_request(self.add_request_input.value(), mark_dirty=True)

    def _append_request(self, request: int, mark_dirty: bool) -> None:
        item = QListWidgetItem()
        item.setData(Qt.ItemDataRole.UserRole, request)
        self.request_list.addItem(item)
        self._format_request_item(self.request_list.count() - 1)
        if mark_dirty:
            self._mark_configuration_dirty()

    def _format_request_item(self, row: int) -> None:
        item = self.request_list.item(row)
        if item is not None:
            cylinder = item.data(Qt.ItemDataRole.UserRole)
            item.setText(f"{row + 1:02d}    Cylinder {cylinder}")
            item.setToolTip(f"Request {row + 1}: cylinder {cylinder}")

    def _remove_selected_request(self) -> None:
        row = self.request_list.currentRow()
        if row < 0:
            return
        item = self.request_list.takeItem(row)
        del item
        for index in range(self.request_list.count()):
            self._format_request_item(index)
        self.remove_request_button.setEnabled(False)
        self._mark_configuration_dirty()

    def _clear_requests(self) -> None:
        if not self.request_list.count():
            return
        self.request_list.clear()
        self.remove_request_button.setEnabled(False)
        self._mark_configuration_dirty()

    def _request_values(self) -> list[int]:
        values = []
        for index in range(self.request_list.count()):
            item = self.request_list.item(index)
            values.append(int(item.data(Qt.ItemDataRole.UserRole)))
        return values

    def _request_text(self) -> str:
        return ", ".join(str(value) for value in self._request_values())

    @property
    def request_queue_text(self) -> str:
        """Return the editable request list as the existing CSV format."""
        return self._request_text()

    def _disk_size_changed(self, cylinders: int) -> None:
        self.maximum_cylinder_value.setText(str(cylinders - 1))
        self.add_request_input.setMaximum(max(cylinders - 1, 0))
        self._update_configuration_summary()

    def _update_configuration_summary(self) -> None:
        requests = self._request_values()
        self.request_count_label.setText(
            f"{len(requests)} request" + ("" if len(requests) == 1 else "s")
        )
        self.configuration_values["initial_head"].setText(
            str(self.head_input.value())
        )
        self.configuration_values["cylinders"].setText(
            str(self.cylinders_input.value())
        )
        self.configuration_values["direction"].setText(
            str(self.direction_input.currentText().split(" | ", 1)[0])
        )
        self.configuration_values["algorithm"].setText(
            self.algorithm_input.currentText()
        )

    def _mark_configuration_dirty(self, *_args: object) -> None:
        if self._loading_configuration:
            return
        self.draft_status_label.setText(
            "Configuration changed - run again to apply these settings."
        )
        self.clear_error()
        self._update_configuration_summary()

    def _update_algorithm_description(self, algorithm: str) -> None:
        self.algorithm_description.setText(
            ALGORITHM_SUMMARIES.get(algorithm, "")
        )

    def _change_speed(self, index: int) -> None:
        speed = self.speed_input.itemData(index)
        self.playback.set_speed(float(speed))

    def _refresh(self) -> None:
        state = self.playback.state
        if self.status_label.property("state") != state:
            self.status_label.setProperty("state", state)
            self.status_label.style().unpolish(self.status_label)
            self.status_label.style().polish(self.status_label)
        self.status_label.setText(state.title())

        result = self.result
        if result is None:
            self.header_head.setText("HEAD  -")
            self.header_step.setText("STEP  -")
            self.live_status_summary.setText(
                "Initial -  |  Completed -  |  Remaining -  |  Step -"
            )
            self.explanation_label.setText(
                "Run a simulation to inspect its movement."
            )
            for card in self.stats.values():
                card.set_value("-")
            for key in self.movement_values:
                self.movement_values[key].setText("-")
            self._set_controls_enabled(False)
            return

        self._sync_trace_table()
        completed_requests = sum(
            step.kind == "service"
            for step in result.movements[: self.playback.completed_steps]
        )
        current_head = self.playback.current_head
        self.header_head.setText(f"HEAD  {current_head:.1f}")
        trace_index = self._current_trace_index()
        current_step = (
            f"{trace_index + 1} / {len(result.movements)}"
            if trace_index is not None
            else "0 / 0"
        )
        self.header_step.setText(f"STEP  {current_step}")

        self.stats["total_movement"].set_value(
            f"{self.playback.total_movement_so_far:.1f}"
        )
        self.stats["request_count"].set_value(str(result.request_count))
        self.stats["average_movement"].set_value(
            f"{self.playback.total_movement_so_far / result.request_count:.1f}"
            if result.request_count
            else "0.0"
        )
        self.stats["current_head"].set_value(f"{current_head:.1f}")
        self.stats["initial_head"].set_value(str(result.initial_head))
        self.stats["completed_requests"].set_value(str(completed_requests))
        self.stats["remaining_requests"].set_value(
            str(result.request_count - completed_requests)
        )
        self.stats["current_step"].set_value(current_step)
        self.live_status_summary.setText(
            f"Initial {result.initial_head}  |  Completed {completed_requests}  |  "
            f"Remaining {result.request_count - completed_requests}  |  "
            f"Step {current_step}"
        )

        if trace_index is None:
            self.explanation_label.setText(
                "The request queue is empty; no movement is required."
            )
            for key in ("previous", "distance", "next"):
                self.movement_values[key].setText("-")
        else:
            step = result.movements[trace_index]
            self.explanation_label.setText(
                explain_movement(result, trace_index, self.direction)
            )
            self.movement_values["previous"].setText(str(step.start))
            self.movement_values["distance"].setText(
                f"{step.distance} cylinders"
            )
            self.movement_values["next"].setText(str(step.end))
            if (trace_index != self._selected_trace_index or self.trace_table.currentRow() != trace_index):
                self.trace_table.selectRow(trace_index)
                self.trace_table.scrollToItem(
                    self.trace_table.item(trace_index, 0),
                    QTableWidget.ScrollHint.PositionAtCenter,
                )
                self._selected_trace_index = trace_index
        self.movement_values["total"].setText(
            f"{self.playback.total_movement_so_far:.1f}"
        )

        has_trace = bool(result.movements)
        state = self.playback.state
        self.play_button.setEnabled(
            has_trace and state in {"ready", "complete"}
        )
        self.pause_button.setEnabled(has_trace and state == "playing")
        self.resume_button.setEnabled(has_trace and state == "paused")
        self.previous_step_button.setEnabled(
            has_trace
            and (
                self.playback.progress > 0
                or self.playback.completed_steps > 0
            )
        )
        self.next_step_button.setEnabled(
            has_trace and self.playback.completed_steps < len(result.movements)
        )
        self.reset_button.setEnabled(True)
        self.speed_input.setEnabled(has_trace)
        self.movement_chart.update_animation(
            self.playback.completed_steps,
            self.playback.progress,
            current_head,
            self.playback.total_movement_so_far,
        )

    def _sync_trace_table(self) -> None:
        if self.result is None:
            self.trace_table.setRowCount(0)
            return

        total_steps = len(self.result.movements)
        visible_steps = self.playback.completed_steps

        if self.playback.progress > 0:
            visible_steps += 1

        visible_steps = min(visible_steps, total_steps)
        current_rows = self.trace_table.rowCount()

        if visible_steps < current_rows:
            self.trace_table.setRowCount(visible_steps)
            return

        for row in range(current_rows, visible_steps):
            step = self.result.movements[row]
            explanation = explain_movement(self.result, row, self.direction)
            values = (
                str(row + 1),
                str(step.start),
                str(step.end),
                str(step.distance),
                explanation,
            )

            self.trace_table.insertRow(row)

            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)

                if column < 4:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                self.trace_table.setItem(row, column, item)
    def _set_controls_enabled(self, enabled: bool) -> None:
        for control in (
            self.play_button,
            self.pause_button,
            self.resume_button,
            self.previous_step_button,
            self.next_step_button,
            self.reset_button,
        ):
            control.setEnabled(enabled)
        self.speed_input.setEnabled(enabled)

    def _current_trace_index(self) -> int | None:
        if self.result is None or not self.result.movements:
            return None
        if self.playback.progress > 0:
            return self.playback.completed_steps
        if self.playback.completed_steps:
            return self.playback.completed_steps - 1
        return None