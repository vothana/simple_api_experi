"""API endpoint model."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from enum import Enum


class RequestType(Enum):
    """Request content type."""

    JSON = "json"
    FORM_DATA = "form-data"
    MULTIPART = "multipart"
    RAW = "raw"
    URL_ENCODED = "urlencoded"


class HttpMethod(Enum):
    """HTTP methods."""

    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


@dataclass
class Endpoint:
    """API endpoint configuration."""

    method: HttpMethod = HttpMethod.GET
    path: str = ""
    base_url: str = ""
    headers: Dict[str, str] = field(default_factory=dict)
    query_params: Dict[str, Any] = field(default_factory=dict)
    path_params: Dict[str, Any] = field(default_factory=dict)
    body: Optional[Any] = None
    body_type: RequestType = RequestType.JSON
    body_type_str: Optional[str] = None  # Original body type string (e.g., "graphql", "form-data")
    files: List[Dict[str, Any]] = field(default_factory=list)
    timeout: int = 30
    name: str = ""
    description: str = ""

    def get_url(self) -> str:
        """Get full URL with path parameters replaced."""
        url = f"{self.base_url.rstrip('/')}/{self.path.lstrip('/')}"
        # Replace path parameters
        for key, value in self.path_params.items():
            url = url.replace(f"{{{key}}}", str(value))
        return url

    def get_query_string(self) -> str:
        """Get query string from query_params."""
        if not self.query_params:
            return ""
        parts = []
        for key, value in self.query_params.items():
            if value is not None:
                parts.append(f"{key}={value}")
        return "&".join(parts)

    def get_full_url(self) -> str:
        """Get full URL with query string."""
        url = self.get_url()
        query = self.get_query_string()
        if query:
            url = f"{url}?{query}"
        return url

    def to_dict(self) -> dict:
        """Convert endpoint to dictionary."""
        return {
            "method": self.method.value,
            "path": self.path,
            "base_url": self.base_url,
            "headers": self.headers,
            "query_params": self.query_params,
            "path_params": self.path_params,
            "body": self.body,
            "body_type": self.body_type.value,
            "body_type_str": self.body_type_str,
            "files": self.files,
            "timeout": self.timeout,
            "name": self.name,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Endpoint":
        """Create endpoint from dictionary."""
        endpoint = cls()
        if "method" in data:
            endpoint.method = HttpMethod(data["method"])
        if "path" in data:
            endpoint.path = data["path"]
        if "base_url" in data:
            endpoint.base_url = data["base_url"]
        if "headers" in data:
            endpoint.headers = data["headers"]
        if "query_params" in data:
            endpoint.query_params = data["query_params"]
        if "path_params" in data:
            endpoint.path_params = data["path_params"]
        if "body" in data:
            endpoint.body = data["body"]
        if "body_type" in data:
            endpoint.body_type = RequestType(data["body_type"])
        if "body_type_str" in data:
            endpoint.body_type_str = data["body_type_str"]
        if "files" in data:
            endpoint.files = data["files"]
        if "timeout" in data:
            endpoint.timeout = data["timeout"]
        if "name" in data:
            endpoint.name = data["name"]
        if "description" in data:
            endpoint.description = data["description"]
        return endpoint

