"""Matplotlib charts embedded in the PySide6 application."""

from matplotlib.collections import LineCollection
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch
from matplotlib.ticker import MaxNLocator
from PySide6.QtWidgets import QVBoxLayout, QWidget

from algorithms.models import ScheduleResult
from gui.styles import COLORS


class MovementChart(QWidget):
    """Render and progressively update the disk-head movement path."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.figure = Figure(figsize=(8, 3.5), dpi=100, facecolor=COLORS["surface"])
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.result: ScheduleResult | None = None
        self.cylinders = 1
        self._axis = self.figure.subplots()
        self._path: LineCollection | None = None
        self._active_path: LineCollection | None = None
        self._requested = None
        self._visited = None
        self._current_head = None
        self._current_cylinder = None
        self._final_head = None
        self._title = None
        self._last_completed_steps = -1
        self._direction_arrows: list[FancyArrowPatch] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def plot(self, result: ScheduleResult, cylinders: int) -> None:
        """Prepare the cylinder scale and show the initial head position."""
        self.result = result
        self.cylinders = cylinders
        axis = self._axis
        axis.clear()
        self._direction_arrows.clear()
        axis.set_facecolor(COLORS["surface"])
        axis.tick_params(colors=COLORS["secondary_text"], labelsize=9)
        axis.spines[:].set_color(COLORS["border"])
        axis.grid(
            axis="y",
            color=COLORS["border"],
            linewidth=0.7,
            alpha=0.7,
            zorder=0,
        )
        axis.set_xlabel(
            "Movement step", color=COLORS["secondary_text"], labelpad=9
        )
        axis.set_ylabel(
            "Cylinder (0 at top)",
            color=COLORS["secondary_text"],
            labelpad=9,
        )
        self._title = axis.set_title(
            f"{result.algorithm_name} · 0 / {result.total_head_movement} cylinders",
            color=COLORS["text"],
            loc="left",
            pad=14,
            fontsize=12,
            fontweight="bold",
        )
        axis.yaxis.set_major_locator(
            MaxNLocator(nbins=12, integer=True, min_n_ticks=3)
        )
        axis.xaxis.set_major_locator(MaxNLocator(nbins=9, integer=True))
        axis.set_ylim(cylinders - 0.5, -0.5)
        axis.set_xlim(-0.7, max(len(result.movements), 1) + 0.5)

        request_x = [
            -0.42 + (index % 5) * 0.035
            for index in range(len(result.seek_sequence))
        ]
        self._requested = axis.scatter(
            request_x,
            result.seek_sequence,
            color=COLORS["chart_request"],
            marker="|",
            s=75,
            linewidths=1.5,
            zorder=2,
            label="Pending request",
        )
        self._path = LineCollection(
            [],
            colors=[],
            linewidths=2.2,
            zorder=3,
        )
        axis.add_collection(self._path)
        self._active_path = LineCollection(
            [],
            colors=[COLORS["chart_active"]],
            linewidths=2.6,
            zorder=4,
        )
        axis.add_collection(self._active_path)
        self._visited = axis.scatter(
            [],
            [],
            color=COLORS["chart_visited"],
            marker="o",
            s=34,
            edgecolors=COLORS["surface"],
            linewidths=0.8,
            zorder=4,
            label="Request serviced",
        )
        self._current_cylinder = axis.axhline(
            result.initial_head,
            color=COLORS["focus"],
            linewidth=1.2,
            alpha=0.7,
            zorder=2,
        )
        self._current_head = axis.scatter(
            [0],
            [result.initial_head],
            color=COLORS["chart_current"],
            marker="o",
            s=125,
            edgecolors=COLORS["text"],
            linewidths=1.3,
            zorder=6,
            label="Current head",
        )
        self._final_head = axis.scatter(
            [],
            [],
            color=COLORS["chart_final"],
            marker="D",
            s=55,
            zorder=5,
            label="Final head",
        )
        self._last_completed_steps = -1
        axis.scatter(
            [0],
            [result.initial_head],
            color=COLORS["chart_initial"],
            marker="^",
            s=65,
            edgecolors=COLORS["surface"],
            linewidths=1,
            zorder=5,
            label="Initial head",
        )
        axis.legend(
            facecolor=COLORS["raised"],
            edgecolor=COLORS["border"],
            labelcolor=COLORS["text"],
            fontsize=8,
            loc="best",
        )
        self.figure.tight_layout(pad=1.5)
        self.update_animation(0, 0.0, float(result.initial_head), 0.0)

    def update_animation(
        self,
        completed_steps: int,
        progress: float,
        current_head: float,
        movement_so_far: float,
    ) -> None:
        """Update only the changing artists for the current playback frame."""
        if (
            self.result is None
            or self._path is None
            or self._active_path is None
            or self._requested is None
            or self._visited is None
            or self._current_head is None
            or self._current_cylinder is None
            or self._final_head is None
            or self._title is None
        ):
            return
        steps = self.result.movements
        completed_steps = min(completed_steps, len(steps))
        if completed_steps != self._last_completed_steps:
            for arrow in self._direction_arrows:
                arrow.remove()
            self._direction_arrows.clear()
            completed_segments = []
            completed_colors = []
            completed_linestyles = []
            for index, step in enumerate(steps[:completed_steps]):
                completed_segments.append(
                    ((index, step.start), (index + 1, step.end))
                )
                circular = step.kind == "circular"
                color = (
                    COLORS["chart_jump"]
                    if circular
                    else COLORS["chart_completed"]
                )
                completed_colors.append(
                    color
                )
                completed_linestyles.append("dashed" if circular else "solid")
                start_fraction = 0.58
                end_fraction = 0.86
                arrow = FancyArrowPatch(
                    (
                        index + start_fraction,
                        step.start
                        + (step.end - step.start) * start_fraction,
                    ),
                    (
                        index + end_fraction,
                        step.start + (step.end - step.start) * end_fraction,
                    ),
                    arrowstyle="-|>",
                    mutation_scale=9,
                    color=color,
                    linewidth=1.1,
                    linestyle="dashed" if circular else "solid",
                    zorder=5,
                )
                self._axis.add_patch(arrow)
                self._direction_arrows.append(arrow)
            self._path.set_segments(completed_segments)
            self._path.set_color(completed_colors)
            self._path.set_linestyle(completed_linestyles)
            completed_requests = sum(
                step.kind == "service" for step in steps[:completed_steps]
            )
            pending_sequence = self.result.seek_sequence[completed_requests:]
            pending_points = [
                (
                    -0.42 + ((completed_requests + offset) % 5) * 0.035,
                    cylinder,
                )
                for offset, cylinder in enumerate(pending_sequence)
            ]
            self._requested.set_offsets(
                pending_points
                if pending_points
                else [(float("nan"), float("nan"))]
            )
            visited_points = [
                (index + 1, step.end)
                for index, step in enumerate(steps[:completed_steps])
                if step.kind == "service"
            ]
            self._visited.set_offsets(
                visited_points
                if visited_points
                else [(float("nan"), float("nan"))]
            )
            self._last_completed_steps = completed_steps
        if completed_steps < len(steps) and progress:
            step = steps[completed_steps]
            partial_head = step.start + (step.end - step.start) * progress
            circular = step.kind == "circular"
            self._active_path.set_segments(
                [
                    (
                        (completed_steps, step.start),
                        (completed_steps + progress, partial_head),
                    )
                ]
            )
            self._active_path.set_color(
                [
                    COLORS["chart_jump"]
                    if circular
                    else COLORS["chart_active"]
                ]
            )
            self._active_path.set_linestyle(["dashed" if circular else "solid"])
        else:
            self._active_path.set_segments([])
        current_x = completed_steps + progress
        self._current_head.set_offsets([(current_x, current_head)])
        self._current_cylinder.set_ydata([current_head, current_head])
        is_complete = bool(steps) and completed_steps == len(steps)
        if is_complete:
            self._final_head.set_offsets([(current_x, current_head)])
        else:
            self._final_head.set_offsets([(float("nan"), float("nan"))])
        self._title.set_text(
            f"{self.result.algorithm_name} · {movement_so_far:.1f} / "
            f"{self.result.total_head_movement} cylinders"
        )
        self.canvas.draw_idle()


class ComparisonChart(QWidget):
    """Compare total movement across scheduling algorithms."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.figure = Figure(figsize=(8, 3.3), dpi=100, facecolor=COLORS["surface"])
        self.canvas = FigureCanvasQTAgg(self.figure)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.canvas)

    def plot(self, totals: dict[str, int]) -> None:
        self.figure.clear()
        axis = self.figure.subplots()
        axis.set_facecolor(COLORS["surface"])
        names = list(totals)
        values = [totals[name] for name in names]
        minimum = min(values) if values else 0
        colors = [
            COLORS["chart_best"] if value == minimum else COLORS["chart_series"]
            for value in values
        ]
        bars = axis.bar(names, values, color=colors, width=0.62, zorder=3)
        axis.set_ylabel(
            "Total head movement (cylinders)",
            color=COLORS["secondary_text"],
        )
        axis.set_title(
            "Movement by algorithm",
            color=COLORS["text"],
            loc="left",
            pad=14,
            fontsize=12,
            fontweight="bold",
        )
        axis.tick_params(colors=COLORS["secondary_text"])
        axis.spines[:].set_color(COLORS["border"])
        axis.grid(axis="y", color=COLORS["border"], linewidth=0.7, alpha=0.7, zorder=0)
        axis.bar_label(bars, padding=4, color=COLORS["text"], fontsize=9)
        axis.set_ylim(0, max(values, default=0) * 1.18 + 1)
        self.figure.tight_layout(pad=1.5)
        self.canvas.draw_idle()
