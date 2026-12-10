"""
Core CPU-scheduling logic (no UI code here).

Implements three classic algorithms:
  * FCFS  - First Come First Serve   (non-preemptive)
  * SJN   - Shortest Job Next        (non-preemptive)
  * RR    - Round Robin              (preemptive, fixed time quantum)

Every algorithm returns a Gantt-chart style list of `Segment`s. All the
metrics (waiting, turnaround, response ...) are derived from those segments,
so every algorithm is measured in exactly the same way.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Callable, Sequence


# --------------------------------------------------------------------------- #
# Data models
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int


@dataclass(frozen=True)
class Segment:
    """A contiguous slice of CPU time given to one process."""
    pid: str
    start: int
    end: int


@dataclass(frozen=True)
class ProcessStats:
    pid: str
    arrival: int
    burst: int
    first_start: int
    completion: int
    turnaround: int   # completion - arrival
    waiting: int      # turnaround - burst
    response: int     # first_start - arrival


@dataclass(frozen=True)
class ScheduleResult:
    algorithm: str
    segments: list[Segment]
    stats: list[ProcessStats]

    # ---- aggregate metrics ------------------------------------------------ #
    @property
    def avg_waiting(self) -> float:
        return sum(s.waiting for s in self.stats) / len(self.stats)

    @property
    def avg_turnaround(self) -> float:
        return sum(s.turnaround for s in self.stats) / len(self.stats)

    @property
    def avg_response(self) -> float:
        return sum(s.response for s in self.stats) / len(self.stats)

    @property
    def makespan(self) -> int:
        return max(seg.end for seg in self.segments)

    @property
    def cpu_utilization(self) -> float:
        """Busy time / elapsed time (from first arrival to last completion), in %."""
        busy = sum(seg.end - seg.start for seg in self.segments)
        first_arrival = min(s.arrival for s in self.stats)
        span = self.makespan - first_arrival
        return 100.0 * busy / span if span else 100.0

    @property
    def throughput(self) -> float:
        """Processes completed per time unit."""
        first_arrival = min(s.arrival for s in self.stats)
        span = self.makespan - first_arrival
        return len(self.stats) / span if span else float(len(self.stats))

    @property
    def context_switches(self) -> int:
        return sum(
            1 for a, b in zip(self.segments, self.segments[1:]) if a.pid != b.pid
        )


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def validate(processes: Sequence[Process]) -> None:
    if not processes:
        raise ValueError("Please add at least one process.")
    seen: set[str] = set()
    for p in processes:
        if p.pid in seen:
            raise ValueError(f"Duplicate process name: {p.pid!r}")
        seen.add(p.pid)
        if p.arrival < 0:
            raise ValueError(f"{p.pid}: arrival time cannot be negative.")
        if p.burst <= 0:
            raise ValueError(f"{p.pid}: burst time must be at least 1.")


def _append(segments: list[Segment], pid: str, start: int, end: int) -> None:
    """Add a segment, merging it with the previous one if it simply continues it."""
    if segments and segments[-1].pid == pid and segments[-1].end == start:
        segments[-1] = Segment(pid, segments[-1].start, end)
    else:
        segments.append(Segment(pid, start, end))


def _build_result(
    name: str, processes: Sequence[Process], segments: list[Segment]
) -> ScheduleResult:
    stats: list[ProcessStats] = []
    for p in processes:
        own = [s for s in segments if s.pid == p.pid]
        ran = sum(s.end - s.start for s in own)
        assert ran == p.burst, f"{name}: {p.pid} ran {ran}, expected {p.burst}"
        first_start = own[0].start
        completion = own[-1].end
        turnaround = completion - p.arrival
        stats.append(
            ProcessStats(
                pid=p.pid,
                arrival=p.arrival,
                burst=p.burst,
                first_start=first_start,
                completion=completion,
                turnaround=turnaround,
                waiting=turnaround - p.burst,
                response=first_start - p.arrival,
            )
        )
    return ScheduleResult(name, segments, stats)


# --------------------------------------------------------------------------- #
# Algorithms
# --------------------------------------------------------------------------- #
def fcfs(processes: Sequence[Process]) -> ScheduleResult:
    """First Come First Serve: run processes in order of arrival."""
    validate(processes)
    order = sorted(enumerate(processes), key=lambda t: (t[1].arrival, t[0]))
    segments: list[Segment] = []
    time = 0
    for _, p in order:
        time = max(time, p.arrival)          # CPU idles if nothing has arrived
        _append(segments, p.pid, time, time + p.burst)
        time += p.burst
    return _build_result("FCFS", processes, segments)


def sjn(processes: Sequence[Process]) -> ScheduleResult:
    """Shortest Job Next (non-preemptive): pick the shortest ready job."""
    validate(processes)
    pending = list(enumerate(processes))
    segments: list[Segment] = []
    time = 0
    while pending:
        ready = [t for t in pending if t[1].arrival <= time]
        if not ready:                         # CPU idle until next arrival
            time = min(t[1].arrival for t in pending)
            continue
        # shortest burst; ties -> earlier arrival -> original order
        idx, p = min(ready, key=lambda t: (t[1].burst, t[1].arrival, t[0]))
        _append(segments, p.pid, time, time + p.burst)
        time += p.burst
        pending.remove((idx, p))
    return _build_result("SJN", processes, segments)


def round_robin(processes: Sequence[Process], quantum: int = 3) -> ScheduleResult:
    """Round Robin: each process gets at most `quantum` units, then goes to the back."""
    validate(processes)
    if quantum < 1:
        raise ValueError("Time quantum must be at least 1.")
    order = sorted(enumerate(processes), key=lambda t: (t[1].arrival, t[0]))
    incoming = [p for _, p in order]
    remaining = {p.pid: p.burst for p in processes}
    queue: deque[Process] = deque()
    segments: list[Segment] = []
    time, nxt, finished = 0, 0, 0

    while finished < len(processes):
        # admit everything that has arrived
        while nxt < len(incoming) and incoming[nxt].arrival <= time:
            queue.append(incoming[nxt])
            nxt += 1
        if not queue:                         # CPU idle until next arrival
            time = incoming[nxt].arrival
            continue

        p = queue.popleft()
        run = min(quantum, remaining[p.pid])
        _append(segments, p.pid, time, time + run)
        time += run
        remaining[p.pid] -= run

        # new arrivals during this slice enter BEFORE the preempted process
        while nxt < len(incoming) and incoming[nxt].arrival <= time:
            queue.append(incoming[nxt])
            nxt += 1
        if remaining[p.pid] > 0:
            queue.append(p)
        else:
            finished += 1

    return _build_result(f"Round Robin (q={quantum})", processes, segments)


# --------------------------------------------------------------------------- #
# Convenience
# --------------------------------------------------------------------------- #
def run_all(processes: Sequence[Process], quantum: int = 3) -> dict[str, ScheduleResult]:
    """Run all three algorithms on the same workload."""
    algos: dict[str, Callable[[], ScheduleResult]] = {
        "FCFS": lambda: fcfs(processes),
        "SJN": lambda: sjn(processes),
        "Round Robin": lambda: round_robin(processes, quantum),
    }
    return {key: fn() for key, fn in algos.items()}
