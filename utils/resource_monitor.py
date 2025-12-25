"""System resource monitoring and warnings."""

import psutil
from typing import Dict, Optional, Tuple, Any
from dataclasses import dataclass


@dataclass
class ResourceStatus:
    """Resource status information."""

    cpu_percent: float
    memory_percent: float
    memory_available_mb: float
    network_sent_mb: float
    network_recv_mb: float
    warnings: list


@dataclass
class ResourceWarning:
    """Resource warning information."""

    level: str  # "info", "warning", "critical"
    message: str
    suggestion: Optional[str] = None


class ResourceMonitor:
    """Monitor system resources and provide warnings."""

    def __init__(
        self,
        cpu_warning_threshold: float = 80.0,
        memory_warning_threshold: float = 80.0,
        memory_critical_threshold: float = 90.0,
    ):
        """Initialize resource monitor."""
        self.cpu_warning_threshold = cpu_warning_threshold
        self.memory_warning_threshold = memory_warning_threshold
        self.memory_critical_threshold = memory_critical_threshold

    def get_status(self) -> ResourceStatus:
        """Get current resource status."""
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        network = psutil.net_io_counters()

        warnings = self._check_resources(cpu_percent, memory)

        return ResourceStatus(
            cpu_percent=cpu_percent,
            memory_percent=memory.percent,
            memory_available_mb=memory.available / (1024 * 1024),
            network_sent_mb=network.bytes_sent / (1024 * 1024),
            network_recv_mb=network.bytes_recv / (1024 * 1024),
            warnings=warnings,
        )

    def _check_resources(
        self, cpu_percent: float, memory: Any
    ) -> list:
        """Check resources and generate warnings."""
        warnings = []

        # CPU warnings
        if cpu_percent > self.cpu_warning_threshold:
            level = "critical" if cpu_percent > 95 else "warning"
            warnings.append(
                ResourceWarning(
                    level=level,
                    message=f"High CPU usage: {cpu_percent:.1f}%",
                    suggestion="Consider reducing thread pool size or waiting for CPU to cool down.",
                )
            )

        # Memory warnings
        if memory.percent > self.memory_critical_threshold:
            warnings.append(
                ResourceWarning(
                    level="critical",
                    message=f"Critical memory usage: {memory.percent:.1f}%",
                    suggestion=f"Only {memory.available / (1024 * 1024):.0f} MB available. Consider reducing thread pool size.",
                )
            )
        elif memory.percent > self.memory_warning_threshold:
            warnings.append(
                ResourceWarning(
                    level="warning",
                    message=f"High memory usage: {memory.percent:.1f}%",
                    suggestion=f"{memory.available / (1024 * 1024):.0f} MB available. Monitor memory usage.",
                )
            )

        return warnings

    def check_thread_pool_size(
        self, thread_pool_size: int, estimated_memory_per_thread_mb: float = 10.0
    ) -> Tuple[bool, Optional[ResourceWarning]]:
        """
        Check if thread pool size is safe.

        Returns:
            Tuple of (is_safe, warning)
        """
        status = self.get_status()
        cpu_count = psutil.cpu_count()

        warnings = []

        # Check CPU cores
        if thread_pool_size > cpu_count * 4:
            warnings.append(
                ResourceWarning(
                    level="warning",
                    message=f"Thread pool size ({thread_pool_size}) is very high compared to CPU cores ({cpu_count})",
                    suggestion=f"Consider using {cpu_count * 2} threads for optimal performance.",
                )
            )

        # Check memory
        estimated_memory_mb = thread_pool_size * estimated_memory_per_thread_mb
        if status.memory_available_mb < estimated_memory_mb:
            warnings.append(
                ResourceWarning(
                    level="critical",
                    message=f"Insufficient memory for {thread_pool_size} threads",
                    suggestion=f"Estimated {estimated_memory_mb:.0f} MB needed, but only {status.memory_available_mb:.0f} MB available. Reduce thread pool size.",
                )
            )

        # Check current CPU usage
        if status.cpu_percent > self.cpu_warning_threshold:
            warnings.append(
                ResourceWarning(
                    level="warning",
                    message=f"CPU already at {status.cpu_percent:.1f}%",
                    suggestion="System is under high load. Consider waiting or reducing thread pool size.",
                )
            )

        if warnings:
            # Return the most critical warning
            critical = [w for w in warnings if w.level == "critical"]
            if critical:
                return False, critical[0]
            return False, warnings[0]

        return True, None

    def suggest_thread_pool_size(self) -> int:
        """Suggest optimal thread pool size based on system resources."""
        cpu_count = psutil.cpu_count()
        memory = psutil.virtual_memory()
        memory_available_gb = memory.available / (1024 * 1024 * 1024)

        # Base suggestion on CPU cores
        suggested = cpu_count * 2

        # Adjust based on available memory (assume 10MB per thread)
        max_by_memory = int((memory_available_gb * 1024) / 10)
        suggested = min(suggested, max_by_memory)

        # Minimum 1, maximum reasonable limit
        suggested = max(1, min(suggested, 100))

        return suggested

    def get_resource_summary(self) -> Dict[str, any]:
        """Get resource summary as dictionary."""
        status = self.get_status()
        return {
            "cpu_percent": status.cpu_percent,
            "memory_percent": status.memory_percent,
            "memory_available_mb": status.memory_available_mb,
            "network_sent_mb": status.network_sent_mb,
            "network_recv_mb": status.network_recv_mb,
            "warnings": [
                {
                    "level": w.level,
                    "message": w.message,
                    "suggestion": w.suggestion,
                }
                for w in status.warnings
            ],
        }

