"""Postman collection parser."""

import json
from pathlib import Path
from typing import Dict, Any, Optional

from models.postman_collection import (
    PostmanCollection,
    PostmanItem,
    PostmanRequest,
    PostmanHeader,
    PostmanUrl,
    PostmanBody,
    PostmanEvent,
)


class PostmanParser:
    """Parse Postman collection JSON files."""
    
    @staticmethod
    def parse_file(file_path: str | Path) -> PostmanCollection:
        """Parse a Postman collection file."""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return PostmanParser.parse_dict(data)
    
    @staticmethod
    def parse_dict(data: Dict[str, Any]) -> PostmanCollection:
        """Parse a Postman collection dictionary."""
        collection = PostmanCollection()
        
        # Parse info
        if "info" in data:
            collection.info = data["info"]
        
        # Parse variables
        if "variable" in data:
            collection.variable = data["variable"]
        
        # Parse auth
        if "auth" in data:
            collection.auth = data["auth"]
        
        # Parse events
        if "event" in data:
            collection.event = [PostmanParser._parse_event(e) for e in data["event"]]
        
        # Parse items
        if "item" in data:
            collection.item = [PostmanParser._parse_item(item) for item in data["item"]]
        
        return collection
    
    @staticmethod
    def _parse_item(data: Dict[str, Any]) -> PostmanItem:
        """Parse a Postman item (request or folder)."""
        item = PostmanItem(name=data.get("name", ""))
        
        # Parse description
        if "description" in data:
            if isinstance(data["description"], str):
                item.description = data["description"]
            elif isinstance(data["description"], dict) and "content" in data["description"]:
                item.description = data["description"]["content"]
        
        # Parse request (if present)
        if "request" in data:
            item.request = PostmanParser._parse_request(data["request"])
        
        # Parse items (for folders)
        if "item" in data:
            item.item = [PostmanParser._parse_item(i) for i in data["item"]]
        
        # Parse responses
        if "response" in data:
            item.response = data["response"]
        
        # Parse events
        if "event" in data:
            item.event = [PostmanParser._parse_event(e) for e in data["event"]]
        
        # Parse auth
        if "auth" in data:
            item.auth = data["auth"]
        
        # Parse variables
        if "variable" in data:
            item.variable = data["variable"]
        
        return item
    
    @staticmethod
    def _parse_request(data: Dict[str, Any]) -> PostmanRequest:
        """Parse a Postman request."""
        request = PostmanRequest()
        
        # Parse method
        if "method" in data:
            request.method = data["method"]
        
        # Parse headers
        if "header" in data:
            request.header = [PostmanParser._parse_header(h) for h in data["header"]]
        
        # Parse body
        if "body" in data:
            request.body = PostmanParser._parse_body(data["body"])
        
        # Parse URL
        if "url" in data:
            request.url = PostmanParser._parse_url(data["url"])
        
        # Parse description
        if "description" in data:
            if isinstance(data["description"], str):
                request.description = data["description"]
            elif isinstance(data["description"], dict) and "content" in data["description"]:
                request.description = data["description"]["content"]
        
        # Parse auth
        if "auth" in data:
            request.auth = data["auth"]
        
        return request
    
    @staticmethod
    def _parse_header(data: Dict[str, Any]) -> PostmanHeader:
        """Parse a Postman header."""
        return PostmanHeader(
            key=data.get("key", ""),
            value=data.get("value", ""),
            type=data.get("type", "text"),
            disabled=data.get("disabled", False),
            description=data.get("description"),
        )
    
    @staticmethod
    def _parse_url(data: Any) -> PostmanUrl:
        """Parse a Postman URL."""
        url = PostmanUrl()
        
        if isinstance(data, str):
            url.raw = data
        elif isinstance(data, dict):
            url.raw = data.get("raw", "")
            url.protocol = data.get("protocol")
            url.host = data.get("host", [])
            url.path = data.get("path", [])
            url.query = data.get("query", [])
            url.variable = data.get("variable", [])
        
        return url
    
    @staticmethod
    def _parse_body(data: Dict[str, Any]) -> PostmanBody:
        """Parse a Postman request body."""
        body = PostmanBody()
        
        body.mode = data.get("mode", "raw")
        body.raw = data.get("raw")
        body.urlencoded = data.get("urlencoded", [])
        body.formdata = data.get("formdata", [])
        body.file = data.get("file")
        body.graphql = data.get("graphql")
        body.options = data.get("options")
        
        return body
    
    @staticmethod
    def _parse_event(data: Dict[str, Any]) -> PostmanEvent:
        """Parse a Postman event."""
        return PostmanEvent(
            listen=data.get("listen", ""),
            script=data.get("script", {}),
        )

