"""SCAN (elevator) disk scheduling."""

from collections.abc import Iterable

from ._common import ResultBuilder, partition_requests, validate_inputs
from .models import ScheduleResult


def schedule(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str = "right",
) -> ScheduleResult:
    """Sweep to the disk boundary, reverse, and service remaining requests."""
    request_list, head, disk_size, normalized_direction = validate_inputs(
        requests, initial_head, cylinders, direction
    )
    result = ResultBuilder("SCAN", head, len(request_list))
    if not request_list:
        return result.finish()

    first, second = partition_requests(
        request_list, head, normalized_direction
    )
    for request in first:
        result.service(request)

    boundary = disk_size - 1 if normalized_direction == "right" else 0
    result.move_to(boundary, "boundary")
    for request in second:
        result.service(request)
    return result.finish()
