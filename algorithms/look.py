"""LOOK disk scheduling."""

from collections.abc import Iterable

from ._common import ResultBuilder, partition_requests, validate_inputs
from .models import ScheduleResult


def schedule(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str = "right",
) -> ScheduleResult:
    """Sweep only as far as the furthest pending request, then reverse."""
    request_list, head, _, normalized_direction = validate_inputs(
        requests, initial_head, cylinders, direction
    )
    result = ResultBuilder("LOOK", head, len(request_list))
    first, second = partition_requests(
        request_list, head, normalized_direction
    )
    for request in first + second:
        result.service(request)
    return result.finish()
