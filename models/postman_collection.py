"""Postman collection models."""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from enum import Enum


class PostmanAuthType(Enum):
    """Postman authentication types."""
    NOAUTH = "noauth"
    BASIC = "basic"
    BEARER = "bearer"
    APIKEY = "apikey"
    DIGEST = "digest"
    OAUTH1 = "oauth1"
    OAUTH2 = "oauth2"
    HAWK = "hawk"
    AWSV4 = "awsv4"
    NTLM = "ntlm"
    EDGEGRID = "edgegrid"


@dataclass
class PostmanHeader:
    """Postman header."""
    key: str
    value: str
    type: str = "text"
    disabled: bool = False
    description: Optional[str] = None


@dataclass
class PostmanUrl:
    """Postman URL."""
    raw: str = ""
    protocol: Optional[str] = None
    host: List[str] = field(default_factory=list)
    path: List[str] = field(default_factory=list)
    query: List[Dict[str, Any]] = field(default_factory=list)
    variable: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class PostmanBody:
    """Postman request body."""
    mode: str = "raw"  # raw, urlencoded, formdata, file, graphql
    raw: Optional[str] = None
    urlencoded: List[Dict[str, Any]] = field(default_factory=list)
    formdata: List[Dict[str, Any]] = field(default_factory=list)
    file: Optional[Dict[str, Any]] = None
    graphql: Optional[Dict[str, Any]] = None
    options: Optional[Dict[str, Any]] = None


@dataclass
class PostmanRequest:
    """Postman request."""
    method: str = "GET"
    header: List[PostmanHeader] = field(default_factory=list)
    body: Optional[PostmanBody] = None
    url: Optional[PostmanUrl] = None
    description: Optional[str] = None
    auth: Optional[Dict[str, Any]] = None


@dataclass
class PostmanEvent:
    """Postman event (pre-request or test script)."""
    listen: str  # "prerequest" or "test"
    script: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PostmanItem:
    """Postman item (can be a request or folder)."""
    name: str
    request: Optional[PostmanRequest] = None
    item: List["PostmanItem"] = field(default_factory=list)  # For folders
    response: List[Dict[str, Any]] = field(default_factory=list)
    event: List[PostmanEvent] = field(default_factory=list)
    auth: Optional[Dict[str, Any]] = None
    variable: List[Dict[str, Any]] = field(default_factory=list)
    description: Optional[str] = None
    
    def is_folder(self) -> bool:
        """Check if this is a folder (has items but no request)."""
        return self.request is None and len(self.item) > 0
    
    def is_request(self) -> bool:
        """Check if this is a request."""
        return self.request is not None
    
    def get_all_requests(self) -> List["PostmanItem"]:
        """Get all requests recursively (flatten folders)."""
        requests = []
        if self.is_request():
            requests.append(self)
        else:
            for item in self.item:
                requests.extend(item.get_all_requests())
        return requests


@dataclass
class PostmanCollection:
    """Postman collection."""
    info: Dict[str, Any] = field(default_factory=dict)
    item: List[PostmanItem] = field(default_factory=list)
    variable: List[Dict[str, Any]] = field(default_factory=list)
    auth: Optional[Dict[str, Any]] = None
    event: List[PostmanEvent] = field(default_factory=list)
    
    def get_all_requests(self) -> List[PostmanItem]:
        """Get all requests in the collection."""
        requests = []
        for item in self.item:
            requests.extend(item.get_all_requests())
        return requests

