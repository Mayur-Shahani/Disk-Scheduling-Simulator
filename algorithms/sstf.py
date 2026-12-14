"""Shortest Seek Time First disk scheduling."""

from collections.abc import Iterable

from ._common import ResultBuilder, validate_inputs
from .models import ScheduleResult


def schedule(
    requests: Iterable[int],
    initial_head: int,
    cylinders: int,
    direction: str = "right",
) -> ScheduleResult:
    """Service the closest pending request, preserving queue order for ties."""
    request_list, head, _, _ = validate_inputs(
        requests, initial_head, cylinders, direction
    )
    result = ResultBuilder("SSTF", head, len(request_list))
    pending = list(enumerate(request_list))
    while pending:
        selected_index = min(
            range(len(pending)),
            key=lambda index: (
                abs(pending[index][1] - result.current_head),
                pending[index][0],
            ),
        )
        _, request = pending.pop(selected_index)
        result.service(request)
    return result.finish()
