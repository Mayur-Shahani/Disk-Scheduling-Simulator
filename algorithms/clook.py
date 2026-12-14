"""C-LOOK disk scheduling."""

from collections.abc import Iterable

from ._common import ResultBuilder, partition_requests, validate_inputs
from .models import ScheduleResult


def schedule(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str = "right",
) -> ScheduleResult:
    """Sweep to the last request, jump to the first, and continue the sweep."""
    request_list, head, _, normalized_direction = validate_inputs(
        requests, initial_head, cylinders, direction
    )
    result = ResultBuilder("C-LOOK", head, len(request_list))
    first, second = partition_requests(
        request_list, head, normalized_direction
    )
    for request in first:
        result.service(request)
    circular_order = sorted(second, reverse=normalized_direction == "left")
    if circular_order:
        result.move_to(circular_order[0], "circular")
    for request in circular_order:
        result.service(request)
    return result.finish()
