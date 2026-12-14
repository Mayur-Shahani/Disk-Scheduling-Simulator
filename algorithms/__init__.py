"""Disk scheduling algorithms and their shared result types."""

from .clook import schedule as clook
from .cscan import schedule as cscan
from .fcfs import schedule as fcfs
from .look import schedule as look
from .models import Direction, MovementStep, ScheduleResult
from .scan import schedule as scan
from .sstf import schedule as sstf

ALGORITHMS = {
    "FCFS": fcfs,
    "SSTF": sstf,
    "SCAN": scan,
    "C-SCAN": cscan,
    "LOOK": look,
    "C-LOOK": clook,
}

__all__ = [
    "ALGORITHMS",
    "Direction",
    "MovementStep",
    "ScheduleResult",
    "clook",
    "cscan",
    "fcfs",
    "look",
    "scan",
    "sstf",
]
