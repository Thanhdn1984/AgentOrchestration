"""Task Scheduler — Priority-based task queuing and dispatch."""

import asyncio
import heapq
import time
from typing import Any, Dict, Optional
from uuid import uuid4

class PriorityQueue:
    def __init__(self):
        self._queue = []
        self._counter = 0

    def push(self, item: Any, priority: int = 0) -> None:
        heapq.heappush(self._queue, (-priority, self._counter, item))
        self._counter += 1

    def pop(self) -> Optional[Any]:
        if self._queue:
            return heapq.heappop(self._queue)[2]
        return None

    def peek(self) -> Optional[Any]:
        if self._queue:
            return self._queue[0][2]
        return None

    def __len__(self) -> int:
        return len(self._queue)

class TaskScheduler:
    def __init__(self):
        self._queues: Dict[str, PriorityQueue] = {}
        self._scheduled: Dict[str, Dict] = {}
        self._in_flight: Dict[str, Dict] = {}
        self._max_retries = 3
        self._audit_records = []

    @staticmethod
    def _now() -> float:
        return time.monotonic()

    def _audit(self, decision: str, reason: str, task_id: Optional[str] = None) -> None:
        self._audit_records.append({
            "decision": decision,
            "reason": reason,
            "task_id": task_id,
            "timestamp": self._now(),
        })

    @property
    def audit_records(self):
        return list(self._audit_records)

    def enqueue(self, task: Dict, queue: str = "default", priority: int = 0) -> str:
        task_id = task.get("id") or str(uuid4())
        task["id"] = task_id
        task["enqueued_at"] = self._now()
        task.setdefault("retries", 0)
        task["priority"] = priority

        if queue not in self._queues:
            self._queues[queue] = PriorityQueue()
        self._queues[queue].push(task, priority)
        return task_id

    def schedule(self, task: Dict, delay: float, queue: str = "default", priority: int = 0) -> str:
        task_id = str(uuid4())
        task["id"] = task_id
        task["retries"] = 0
        task["priority"] = priority
        self._scheduled[task_id] = {
            "task": task,
            "ready_at": self._now() + max(0, delay),
            "queue": queue,
            "priority": priority,
        }
        return task_id

    async def dequeue(self, queue: str = "default", timeout: float = 1.0) -> Optional[Dict]:
        now = self._now()
        expired = [tid for tid, item in self._scheduled.items() if item["ready_at"] <= now]
        for tid in expired:
            item = self._scheduled.pop(tid)
            if item["queue"] != queue:
                self._scheduled[tid] = item
                self._audit("defer", "scheduled task belongs to another queue", tid)
                continue
            self.enqueue(item["task"], item["queue"], item["priority"])
            self._audit("enqueue", "monotonic schedule elapsed", tid)

        if queue in self._queues and len(self._queues[queue]) > 0:
            task = self._queues[queue].pop()
            if task:
                self._in_flight[task["id"]] = task
                return task
        return None

    def complete(self, task_id: str) -> bool:
        return self._in_flight.pop(task_id, None) is not None

    def fail(self, task_id: str, queue: str = "default") -> bool:
        task = self._in_flight.pop(task_id, None)
        if task:
            task["retries"] += 1
            if task["retries"] < self._max_retries:
                self.enqueue(task, queue, priority=task.get("priority", 0))
                return True
        return False
