"""Convert Postman requests to Endpoint models."""

from typing import Dict, Any, Optional
import json

from models.postman_collection import PostmanItem, PostmanRequest
from models.endpoint import Endpoint, HttpMethod, RequestType


class PostmanConverter:
    """Convert Postman requests to Endpoint models."""
    
    @staticmethod
    def convert_request(
        postman_item: PostmanItem,
        base_url: str,
        collection_vars: Optional[Dict[str, Any]] = None,
    ) -> Endpoint:
        """
        Convert a Postman request item to an Endpoint.
        
        Args:
            postman_item: Postman item containing a request
            base_url: Base URL for the API
            collection_vars: Collection variables (for variable substitution)
        """
        if not postman_item.request:
            raise ValueError("Item does not contain a request")
        
        request = postman_item.request
        
        # Convert method
        try:
            method = HttpMethod[request.method.upper()]
        except KeyError:
            method = HttpMethod.GET
        
        # Convert URL
        path = PostmanConverter._extract_path(request.url, collection_vars)
        query_params = PostmanConverter._extract_query_params(request.url, collection_vars)
        path_params = PostmanConverter._extract_path_params(request.url, collection_vars)
        
        # Convert headers
        headers = PostmanConverter._extract_headers(request.header, collection_vars)
        
        # Convert body
        body, body_type, body_type_str, files = PostmanConverter._extract_body(
            request.body, collection_vars
        )
        
        # Create endpoint
        endpoint = Endpoint(
            method=method,
            path=path,
            base_url=base_url,
            headers=headers,
            query_params=query_params,
            path_params=path_params,
            body=body,
            body_type=body_type,
            body_type_str=body_type_str,
            files=files,
            name=postman_item.name,
            description=postman_item.description or request.description,
        )
        
        return endpoint
    
    @staticmethod
    def _extract_path(url: Optional[Any], collection_vars: Optional[Dict[str, Any]] = None) -> str:
        """Extract path from Postman URL."""
        if not url:
            return ""
        
        collection_vars = collection_vars or {}
        
        # If raw URL is provided, try to extract path from it
        if hasattr(url, 'raw') and url.raw:
            raw = url.raw
            # Replace collection variables
            for var in collection_vars:
                raw = raw.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
            # Extract path (remove protocol and host)
            if "://" in raw:
                parts = raw.split("://", 1)
                if len(parts) > 1:
                    path_part = parts[1].split("/", 1)
                    if len(path_part) > 1:
                        # Remove query string
                        path = path_part[1].split("?")[0]
                        return f"/{path}"
            # If no protocol, assume it's just a path
            path = raw.split("?")[0]
            return path if path.startswith("/") else f"/{path}"
        
        # Build path from path array
        if hasattr(url, 'path') and url.path:
            path_parts = [str(p) for p in url.path if p]
            path = "/" + "/".join(path_parts)
            # Replace collection variables
            for var in collection_vars:
                path = path.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
            return path
        
        return ""
    
    @staticmethod
    def _extract_query_params(url: Optional[Any], collection_vars: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Extract query parameters from Postman URL."""
        query_params = {}
        
        if not url:
            return query_params
        
        collection_vars = collection_vars or {}
        
        # Extract from query array
        if hasattr(url, 'query') and url.query:
            for q in url.query:
                if isinstance(q, dict):
                    key = q.get("key", "")
                    value = q.get("value", "")
                    disabled = q.get("disabled", False)
                    if key and not disabled:
                        # Replace collection variables
                        if isinstance(value, str):
                            for var in collection_vars:
                                value = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                        query_params[key] = value
        
        # Also extract from raw URL if present
        if hasattr(url, 'raw') and url.raw and "?" in url.raw:
            query_string = url.raw.split("?")[1].split("#")[0]
            for param in query_string.split("&"):
                if "=" in param:
                    key, value = param.split("=", 1)
                    # Replace collection variables
                    for var in collection_vars:
                        value = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                    query_params[key] = value
        
        return query_params
    
    @staticmethod
    def _extract_path_params(url: Optional[Any], collection_vars: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Extract path parameters from Postman URL."""
        path_params = {}
        
        if not url:
            return path_params
        
        collection_vars = collection_vars or {}
        
        # Extract from variable array
        if hasattr(url, 'variable') and url.variable:
            for v in url.variable:
                if isinstance(v, dict):
                    key = v.get("key", "")
                    value = v.get("value", "")
                    disabled = v.get("disabled", False)
                    if key and not disabled:
                        # Replace collection variables
                        if isinstance(value, str):
                            for var in collection_vars:
                                value = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                        path_params[key] = value
        
        return path_params
    
    @staticmethod
    def _extract_headers(headers: list, collection_vars: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """Extract headers from Postman header list."""
        headers_dict = {}
        
        if not headers:
            return headers_dict
        
        collection_vars = collection_vars or {}
        
        for h in headers:
            if hasattr(h, 'key') and hasattr(h, 'value'):
                key = h.key
                value = h.value
                disabled = getattr(h, 'disabled', False)
                
                if key and not disabled:
                    # Replace collection variables
                    if isinstance(value, str):
                        for var in collection_vars:
                            value = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                    headers_dict[key] = value
        
        return headers_dict
    
    @staticmethod
    def _extract_body(
        body: Optional[Any],
        collection_vars: Optional[Dict[str, Any]] = None,
    ) -> tuple[Optional[Any], RequestType, Optional[str], list]:
        """Extract body from Postman body."""
        if not body:
            return None, RequestType.JSON, None, []
        
        collection_vars = collection_vars or {}
        files = []
        body_data = None
        body_type_str = None
        
        mode = getattr(body, 'mode', 'raw') if hasattr(body, 'mode') else 'raw'
        body_type_str = mode
        
        if mode == "raw":
            raw = getattr(body, 'raw', None) if hasattr(body, 'raw') else None
            if raw:
                # Replace collection variables
                for var in collection_vars:
                    raw = raw.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                # Try to parse as JSON
                try:
                    body_data = json.loads(raw)
                    body_type = RequestType.JSON
                except json.JSONDecodeError:
                    body_data = raw
                    body_type = RequestType.RAW
            else:
                body_data = None
                body_type = RequestType.JSON
        
        elif mode == "urlencoded":
            urlencoded = getattr(body, 'urlencoded', []) if hasattr(body, 'urlencoded') else []
            body_data = {}
            for item in urlencoded:
                if isinstance(item, dict):
                    key = item.get("key", "")
                    value = item.get("value", "")
                    disabled = item.get("disabled", False)
                    if key and not disabled:
                        # Replace collection variables
                        if isinstance(value, str):
                            for var in collection_vars:
                                value = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                        body_data[key] = value
            body_type = RequestType.URL_ENCODED
        
        elif mode == "formdata":
            formdata = getattr(body, 'formdata', []) if hasattr(body, 'formdata') else []
            body_data = {"data": {}, "files": []}
            for item in formdata:
                if isinstance(item, dict):
                    key = item.get("key", "")
                    value = item.get("value", "")
                    item_type = item.get("type", "text")
                    disabled = item.get("disabled", False)
                    if key and not disabled:
                        if item_type == "file":
                            # File upload
                            src = item.get("src", "")
                            if src:
                                files.append({"key": key, "path": src})
                        else:
                            # Form field
                            # Replace collection variables
                            if isinstance(value, str):
                                for var in collection_vars:
                                    value = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
                            body_data["data"][key] = value
            body_type = RequestType.MULTIPART
        
        elif mode == "file":
            file_info = getattr(body, 'file', None) if hasattr(body, 'file') else None
            if file_info and isinstance(file_info, dict):
                src = file_info.get("src", "")
                if src:
                    files.append({"key": "file", "path": src})
            body_type = RequestType.MULTIPART
        
        elif mode == "graphql":
            graphql = getattr(body, 'graphql', None) if hasattr(body, 'graphql') else None
            if graphql and isinstance(graphql, dict):
                body_data = graphql
                # Replace collection variables
                if isinstance(body_data, dict):
                    for key, value in body_data.items():
                        if isinstance(value, str):
                            for var in collection_vars:
                                body_data[key] = value.replace(f"{{{{{var}}}}}", str(collection_vars[var]))
            body_type = RequestType.JSON
            body_type_str = "graphql"
        
        else:
            body_data = None
            body_type = RequestType.JSON
        
        return body_data, body_type, body_type_str, files

