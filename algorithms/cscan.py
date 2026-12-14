"""Circular SCAN disk scheduling."""

from collections.abc import Iterable

from ._common import ResultBuilder, partition_requests, validate_inputs
from .models import ScheduleResult


def schedule(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str = "right",
) -> ScheduleResult:
    """Sweep to an edge, jump to the opposite edge, then continue the sweep."""
    request_list, head, disk_size, normalized_direction = validate_inputs(
        requests, initial_head, cylinders, direction
    )
    result = ResultBuilder("C-SCAN", head, len(request_list))
    if not request_list:
        return result.finish()

    first, second = partition_requests(
        request_list, head, normalized_direction
    )
    for request in first:
        result.service(request)

    end_boundary = disk_size - 1 if normalized_direction == "right" else 0
    result.move_to(end_boundary, "boundary")
    if second:
        start_boundary = 0 if normalized_direction == "right" else disk_size - 1
        result.move_to(start_boundary, "circular")
        circular_order = sorted(
            second, reverse=normalized_direction == "left"
        )
        for request in circular_order:
            result.service(request)
    return result.finish()
