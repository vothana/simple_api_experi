"""Test result model."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime


@dataclass
class TestResult:
    """API test result."""

    user_id: str
    endpoint: str
    method: str
    request: Dict[str, Any] = field(default_factory=dict)
    response: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    success: bool = False
    error: Optional[str] = None
    response_time_ms: float = 0.0

    def to_dict(self) -> dict:
        """Convert result to dictionary."""
        return {
            "user_id": self.user_id,
            "endpoint": self.endpoint,
            "method": self.method,
            "request": self.request,
            "response": self.response,
            "timestamp": self.timestamp,
            "success": self.success,
            "error": self.error,
            "response_time_ms": self.response_time_ms,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TestResult":
        """Create result from dictionary."""
        result = cls(
            user_id=data.get("user_id", ""),
            endpoint=data.get("endpoint", ""),
            method=data.get("method", "GET"),
        )
        if "request" in data:
            result.request = data["request"]
        if "response" in data:
            result.response = data["response"]
        if "timestamp" in data:
            result.timestamp = data["timestamp"]
        if "success" in data:
            result.success = data["success"]
        if "error" in data:
            result.error = data["error"]
        if "response_time_ms" in data:
            result.response_time_ms = data["response_time_ms"]
        return result

