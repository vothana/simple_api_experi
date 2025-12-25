"""Global stop signal for cancelling operations."""

from threading import Lock


class StopSignal:
    """Thread-safe stop signal for cancelling operations."""

    _instance = None
    _lock = Lock()

    def __new__(cls):
        """Singleton pattern."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._stopped = False
                    cls._instance._lock = Lock()
        return cls._instance

    def stop(self):
        """Set stop signal."""
        with self._lock:
            self._stopped = True

    def reset(self):
        """Reset stop signal."""
        with self._lock:
            self._stopped = False

    def is_stopped(self) -> bool:
        """Check if stop signal is set."""
        with self._lock:
            return self._stopped

