"""Shared, GUI-independent models for disk scheduling results."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Direction = Literal["left", "right"]
MovementKind = Literal["service", "boundary", "circular"]


@dataclass(frozen=True)
class MovementStep:
    """One physical movement of the disk head."""

    start: int
    end: int
    distance: int
    kind: MovementKind

    @property
    def description(self) -> str:
        if self.kind == "service":
            return f"Service cylinder {self.end}"
        if self.kind == "boundary":
            return f"Travel to disk boundary {self.end}"
        return f"Circular jump to cylinder {self.end}"


@dataclass(frozen=True)
class ScheduleResult:
    """Service order and physical travel produced by one algorithm."""

    algorithm_name: str
    initial_head: int
    seek_sequence: tuple[int, ...]
    movements: tuple[MovementStep, ...]
    total_head_movement: int
    request_count: int

    @property
    def individual_movements(self) -> tuple[int, ...]:
        """Return the distance of each physical movement step."""
        return tuple(step.distance for step in self.movements)

    @property
    def physical_path(self) -> tuple[int, ...]:
        """Return physical stops, including boundaries and circular jumps."""
        return (self.initial_head,) + tuple(step.end for step in self.movements)

    @property
    def average_movement_per_request(self) -> float:
        """Return average movement per request, or zero for an empty queue."""
        if not self.request_count:
            return 0.0
        return self.total_head_movement / self.request_count
