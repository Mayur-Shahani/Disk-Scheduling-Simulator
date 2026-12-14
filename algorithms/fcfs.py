"""First Come First Serve disk scheduling."""

from collections.abc import Iterable

from ._common import ResultBuilder, validate_inputs
from .models import ScheduleResult


def schedule(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str = "right",
) -> ScheduleResult:
    """Service requests in their input order; direction does not affect FCFS."""
    request_list, head, _, _ = validate_inputs(
        requests, initial_head, cylinders, direction
    )
    result = ResultBuilder("FCFS", head, len(request_list))
    for request in request_list:
        result.service(request)
    return result.finish()
