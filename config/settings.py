"""Application settings and constants."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AppSettings:
    """Application settings."""

    base_url: str = "http://localhost:3001/api/v1"
    default_thread_pool_size: int = 10
    default_export_format: str = "preview"  # preview, separate, merged
    results_directory: str = "results"
    register_endpoint: str = "/user/register"
    login_endpoint: str = "/user/login"
    cpu_warning_threshold: float = 80.0
    memory_warning_threshold: float = 80.0
    memory_critical_threshold: float = 90.0

    def to_dict(self) -> dict:
        """Convert settings to dictionary."""
        return {
            "base_url": self.base_url,
            "default_thread_pool_size": self.default_thread_pool_size,
            "default_export_format": self.default_export_format,
            "results_directory": self.results_directory,
            "register_endpoint": self.register_endpoint,
            "login_endpoint": self.login_endpoint,
            "cpu_warning_threshold": self.cpu_warning_threshold,
            "memory_warning_threshold": self.memory_warning_threshold,
            "memory_critical_threshold": self.memory_critical_threshold,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "AppSettings":
        """Create settings from dictionary."""
        settings = cls()
        for key, value in data.items():
            if hasattr(settings, key):
                setattr(settings, key, value)
        return settings

