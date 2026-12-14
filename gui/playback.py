"""Timer-driven playback of a disk scheduling movement trace."""

from __future__ import annotations

from PySide6.QtCore import QElapsedTimer, QObject, QTimer, Signal

from algorithms.models import Direction, ScheduleResult


class PlaybackController(QObject):
    """Control an animated trace with a single reusable Qt timer."""

    updated = Signal()
    SPEEDS = (0.5, 1.0, 2.0, 4.0)
    TIMER_INTERVAL_MS = 16

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._timer = QTimer(self)
        self._timer.setInterval(self.TIMER_INTERVAL_MS)
        self._timer.timeout.connect(self._on_timer)
        self._clock = QElapsedTimer()
        self.result: ScheduleResult | None = None
        self.completed_steps = 0
        self.progress = 0.0
        self.speed = 1.0
        self.state = "idle"

    @property
    def timer(self) -> QTimer:
        """Return the sole timer used by this playback session."""
        return self._timer

    @property
    def timer_active(self) -> bool:
        return self._timer.isActive()

    @property
    def current_step_index(self) -> int | None:
        if self.result is None or not self.result.movements:
            return None
        if self.completed_steps >= len(self.result.movements):
            return len(self.result.movements) - 1
        return self.completed_steps

    @property
    def current_head(self) -> float:
        if self.result is None:
            return 0.0
        if self.completed_steps == 0:
            position = float(self.result.initial_head)
        else:
            position = float(self.result.movements[self.completed_steps - 1].end)
        if self.progress and self.completed_steps < len(self.result.movements):
            step = self.result.movements[self.completed_steps]
            position = step.start + (step.end - step.start) * self.progress
        return position

    @property
    def total_movement_so_far(self) -> float:
        if self.result is None:
            return 0.0
        total = sum(
            step.distance
            for step in self.result.movements[: self.completed_steps]
        )
        if self.progress and self.completed_steps < len(self.result.movements):
            total += (
                self.result.movements[self.completed_steps].distance * self.progress
            )
        return total

    def load_result(self, result: ScheduleResult) -> None:
        self._timer.stop()
        self.result = result
        self.completed_steps = 0
        self.progress = 0.0
        self.state = "ready"
        self.updated.emit()

    def clear(self) -> None:
        self._timer.stop()
        self.result = None
        self.completed_steps = 0
        self.progress = 0.0
        self.state = "idle"
        self.updated.emit()

    def set_speed(self, speed: float) -> None:
        if isinstance(speed, bool) or speed not in self.SPEEDS:
            raise ValueError(f"Playback speed must be one of {self.SPEEDS}.")
        self.speed = float(speed)
        self.updated.emit()

    def play(self) -> None:
        if self.result is None or not self.result.movements:
            return
        if self.state == "playing":
            return
        if self.state == "paused":
            return
        if self.completed_steps >= len(self.result.movements):
            self.completed_steps = 0
            self.progress = 0.0
        self._start_timer()

    def pause(self) -> None:
        if self.state != "playing":
            return
        self._timer.stop()
        self.state = "paused"
        self.updated.emit()

    def resume(self) -> None:
        if self.state != "paused":
            return
        self._start_timer()

    def next_step(self) -> None:
        if self.result is None or self.completed_steps >= len(self.result.movements):
            return
        self._timer.stop()
        self.completed_steps += 1
        self.progress = 0.0
        self.state = (
            "complete"
            if self.completed_steps == len(self.result.movements)
            else "paused"
        )
        self.updated.emit()

    def previous_step(self) -> None:
        if self.result is None:
            return
        self._timer.stop()
        if self.progress:
            self.progress = 0.0
        elif self.completed_steps:
            self.completed_steps -= 1
        self.state = "paused" if self.completed_steps else "ready"
        self.updated.emit()

    def reset(self) -> None:
        self._timer.stop()
        self.completed_steps = 0
        self.progress = 0.0
        self.state = "ready" if self.result is not None else "idle"
        self.updated.emit()

    def _start_timer(self) -> None:
        if self._timer.isActive():
            return
        self.state = "playing"
        self._clock.start()
        self._timer.start()
        self.updated.emit()

    def _on_timer(self) -> None:
        elapsed_ms = self._clock.restart()
        self._advance_by(elapsed_ms)

    def _advance_by(self, elapsed_ms: int) -> None:
        if self.result is None or self.state != "playing":
            return
        remaining_ms = float(elapsed_ms)
        movements = self.result.movements
        while self.completed_steps < len(movements):
            step = movements[self.completed_steps]
            duration_ms = max(280.0, min(1400.0, step.distance * 8.0))
            needed_ms = (1.0 - self.progress) * duration_ms / self.speed
            if remaining_ms < needed_ms:
                self.progress += remaining_ms * self.speed / duration_ms
                break
            remaining_ms -= needed_ms
            self.completed_steps += 1
            self.progress = 0.0
            if remaining_ms <= 0:
                break
        if self.completed_steps >= len(movements):
            self._timer.stop()
            self.progress = 0.0
            self.state = "complete"
        self.updated.emit()


def explain_movement(
    result: ScheduleResult, step_index: int, direction: Direction
) -> str:
    """Explain why a movement is part of the selected algorithm's trace."""
    step = result.movements[step_index]
    name = result.algorithm_name
    if step.kind == "boundary":
        return (
            f"{name} travels to cylinder {step.end}, the disk boundary, "
            "before the next sweep."
        )
    if step.kind == "circular":
        return (
            f"{name} wraps from cylinder {step.start} to {step.end}; "
            f"this physical jump adds {step.distance} cylinders of movement."
        )
    if name == "FCFS":
        return "FCFS services the next request in its original arrival order."
    if name == "SSTF":
        return (
            f"SSTF selected the closest pending request: "
            f"|{step.end} − {step.start}| = {step.distance} cylinders."
        )
    if name == "SCAN":
        reversed_sweep = any(
            previous.kind == "boundary"
            for previous in result.movements[:step_index]
        )
        sweep = direction
        if reversed_sweep:
            sweep = "left" if direction == "right" else "right"
        return (
            f"SCAN services the next request in its {sweep}-moving sweep; "
            "it reverses direction after reaching the disk boundary."
        )
    if name == "C-SCAN":
        return (
            f"C-SCAN services the next request in its {direction}-moving sweep; "
            "the sweep direction stays the same after wrapping."
        )
    if name == "LOOK":
        reversed_sweep = (
            (direction == "right" and step.end < result.initial_head)
            or (direction == "left" and step.end > result.initial_head)
        )
        if reversed_sweep:
            return (
                "LOOK has exhausted requests in its initial direction, so it "
                "reverses at the furthest pending request."
            )
        return (
            f"LOOK continues toward the furthest pending request in the "
            f"{direction}-moving sweep."
        )
    if name == "C-LOOK":
        return (
            f"C-LOOK services requests in {direction} order; after a circular "
            "jump it continues the same sweep direction."
        )
    return step.description
