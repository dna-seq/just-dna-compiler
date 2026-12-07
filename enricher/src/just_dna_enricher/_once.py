"""Share the outcome of one synchronous computation among concurrent callers."""

import threading
from collections.abc import Callable
from concurrent.futures import Future


class Once[T]:
    """Keep a returned value, including None. A raised exception reaches waiters and permits a later retry."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._future: Future[T] | None = None

    def result(self, compute: Callable[[], T]) -> T:
        """Return the shared result, computing it if this caller is first or a previous attempt raised."""
        with self._lock:
            future = self._future
            if future is None:
                future = self._future = Future()
                owner = True
            else:
                owner = False

        if owner:
            try:
                value = compute()
            except BaseException as exc:
                with self._lock:
                    self._future = None
                future.set_exception(exc)
                raise
            future.set_result(value)
        return future.result()
