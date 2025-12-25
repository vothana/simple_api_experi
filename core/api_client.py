"""Generic HTTP client for API testing."""

import time
import json
from typing import Dict, Any, Optional, List
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from models.endpoint import Endpoint, RequestType, HttpMethod


class ApiClient:
    """Generic HTTP client supporting all request types."""

    def __init__(self, default_timeout: int = 30):
        """Initialize API client."""
        self.default_timeout = default_timeout
        self.session = requests.Session()
        # Configure retry strategy
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    def make_request(
        self,
        endpoint: Endpoint,
        user_token: Optional[str] = None,
        body_type_str: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Make HTTP request to endpoint.

        Returns:
            Dictionary with response data, status code, headers, and timing info
        """
        start_time = time.time()
        url = endpoint.get_full_url()
        method = endpoint.method.value
        
        # Use body_type_str from endpoint if not provided
        if body_type_str is None:
            body_type_str = endpoint.body_type_str

        # Prepare headers with defaults (Postman-like)
        headers = endpoint.headers.copy()
        
        # Add default headers if not already set (Postman-like behavior)
        default_headers = {
            "Accept": "*/*",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "User-Agent": "API-Tester/1.0",
        }
        
        # Only add defaults if not already specified
        for key, value in default_headers.items():
            if key not in headers:
                headers[key] = value
        
        # Note: Authorization and xtoken headers should be set manually in Settings (Global Headers) 
        # or in UI (tab-specific headers), not automatically by code.
        # Users can use variables like {user_auth.token} in headers if needed.
        
        # Set Content-Type for JSON requests if not already set
        if endpoint.body is not None and endpoint.method in [
            HttpMethod.POST,
            HttpMethod.PUT,
            HttpMethod.PATCH,
        ]:
            if endpoint.body_type == RequestType.JSON and "Content-Type" not in headers:
                headers["Content-Type"] = "application/json"

        # Prepare request kwargs
        request_kwargs = {
            "url": url,
            "headers": headers,
            "timeout": endpoint.timeout or self.default_timeout,
        }

        # Prepare body based on request type
        if endpoint.body is not None and endpoint.method in [
            HttpMethod.POST,
            HttpMethod.PUT,
            HttpMethod.PATCH,
        ]:
            if endpoint.body_type == RequestType.JSON:
                # Content-Type already set above if not present
                if body_type_str == "graphql" and isinstance(endpoint.body, dict):
                    # GraphQL request - send as JSON
                    request_kwargs["json"] = endpoint.body
                elif endpoint.body is not None:
                    request_kwargs["json"] = endpoint.body
            elif endpoint.body_type == RequestType.FORM_DATA:
                if "Content-Type" not in headers:
                    headers["Content-Type"] = "application/x-www-form-urlencoded"
                request_kwargs["data"] = endpoint.body
            elif endpoint.body_type == RequestType.URL_ENCODED:
                if "Content-Type" not in headers:
                    headers["Content-Type"] = "application/x-www-form-urlencoded"
                request_kwargs["data"] = endpoint.body
            elif endpoint.body_type == RequestType.MULTIPART:
                # Handle multipart/form-data with files
                files_list = []
                data = {}
                if isinstance(endpoint.body, dict):
                    for key, value in endpoint.body.items():
                        if isinstance(value, (list, tuple)) and len(value) == 2:
                            # File tuple: (filename, fileobj, content_type)
                            files_list.append((key, value))
                        else:
                            data[key] = value
                # Add explicit files from endpoint.files
                for file_info in endpoint.files:
                    file_key = file_info.get("key", "file")
                    file_path = file_info.get("path")
                    file_name = file_info.get("name", "file")
                    content_type = file_info.get("content_type")
                    if file_path:
                        try:
                            with open(file_path, "rb") as f:
                                file_content = f.read()
                                file_tuple = (file_name, file_content, content_type) if content_type else (file_name, file_content)
                                files_list.append((file_key, file_tuple))
                        except Exception as e:
                            # File read error - skip this file
                            pass
                if files_list:
                    request_kwargs["files"] = files_list
                if data:
                    request_kwargs["data"] = data
            elif endpoint.body_type == RequestType.RAW:
                request_kwargs["data"] = endpoint.body

        # Make request
        try:
            response = self.session.request(method, **request_kwargs)
            response_time_ms = (time.time() - start_time) * 1000

            # Parse response
            response_body = None
            try:
                if response.headers.get("Content-Type", "").startswith("application/json"):
                    response_body = response.json()
                else:
                    response_body = response.text
            except (ValueError, json.JSONDecodeError):
                response_body = response.text

            return {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "body": response_body,
                "response_time_ms": response_time_ms,
                "success": 200 <= response.status_code < 300,
                "error": None,
            }
        except requests.exceptions.Timeout as e:
            response_time_ms = (time.time() - start_time) * 1000
            return {
                "status_code": 0,
                "headers": {},
                "body": None,
                "response_time_ms": response_time_ms,
                "success": False,
                "error": f"Timeout: {str(e)}",
            }
        except requests.exceptions.RequestException as e:
            response_time_ms = (time.time() - start_time) * 1000
            return {
                "status_code": 0,
                "headers": {},
                "body": None,
                "response_time_ms": response_time_ms,
                "success": False,
                "error": f"Request error: {str(e)}",
            }
        except Exception as e:
            response_time_ms = (time.time() - start_time) * 1000
            return {
                "status_code": 0,
                "headers": {},
                "body": None,
                "response_time_ms": response_time_ms,
                "success": False,
                "error": f"Unexpected error: {str(e)}",
            }

    def close(self):
        """Close the session."""
        self.session.close()

