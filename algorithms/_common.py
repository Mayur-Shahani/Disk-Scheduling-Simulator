"""Validation and result-building helpers shared by scheduling algorithms."""

from __future__ import annotations

from collections.abc import Iterable
from typing import cast

from .models import Direction, MovementKind, MovementStep, ScheduleResult


def validate_inputs(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str,
) -> tuple[list[int], int, int, Direction]:
    """Validate a request queue and normalize its direction."""
    if isinstance(requests, (str, bytes)):
        raise ValueError("Requests must be an iterable of cylinder numbers.")
    try:
        request_list = list(requests)
    except TypeError as error:
        raise ValueError("Requests must be an iterable of cylinder numbers.") from error

    if isinstance(cylinders, bool) or not isinstance(cylinders, int) or cylinders < 1:
        raise ValueError("Total cylinders must be a positive integer.")
    if isinstance(initial_head, bool) or not isinstance(initial_head, int):
        raise ValueError("Initial head position must be an integer.")
    if not 0 <= initial_head < cylinders:
        raise ValueError(
            f"Initial head position must be between 0 and {cylinders - 1}."
        )
    for request in request_list:
        if isinstance(request, bool) or not isinstance(request, int):
            raise ValueError("Every request must be an integer cylinder number.")
        if not 0 <= request < cylinders:
            raise ValueError(
                f"Request cylinders must be between 0 and {cylinders - 1}."
            )
    if not isinstance(direction, str) or direction.strip().lower() not in {
        "left",
        "right",
    }:
        raise ValueError("Direction must be either 'left' or 'right'.")

    normalized_direction = cast(Direction, direction.strip().lower())
    return request_list, initial_head, cylinders, normalized_direction


def partition_requests(
    requests: list[int], head: int, direction: Direction
) -> tuple[list[int], list[int]]:
    """Split requests into first-pass and opposite-side service order."""
    if direction == "right":
        first = sorted(request for request in requests if request >= head)
        second = sorted(
            (request for request in requests if request < head), reverse=True
        )
    else:
        first = sorted(
            (request for request in requests if request <= head), reverse=True
        )
        second = sorted(request for request in requests if request > head)
    return first, second


class ResultBuilder:
    """Accumulate physical movements separately from serviced requests."""

    def __init__(
        self, algorithm_name: str, initial_head: int, request_count: int
    ) -> None:
        self.algorithm_name = algorithm_name
        self.initial_head = initial_head
        self.request_count = request_count
        self.current_head = initial_head
        self.seek_sequence: list[int] = []
        self.movements: list[MovementStep] = []

    def move_to(self, cylinder: int, kind: MovementKind) -> None:
        distance = abs(self.current_head - cylinder)
        self.movements.append(
            MovementStep(self.current_head, cylinder, distance, kind)
        )
        self.current_head = cylinder

    def service(self, cylinder: int) -> None:
        self.move_to(cylinder, "service")
        self.seek_sequence.append(cylinder)

    def finish(self) -> ScheduleResult:
        if len(self.seek_sequence) != self.request_count:
            raise RuntimeError(
                "The scheduling algorithm did not service every request."
            )
        return ScheduleResult(
            algorithm_name=self.algorithm_name,
            initial_head=self.initial_head,
            seek_sequence=tuple(self.seek_sequence),
            movements=tuple(self.movements),
            total_head_movement=sum(step.distance for step in self.movements),
            request_count=self.request_count,
        )
