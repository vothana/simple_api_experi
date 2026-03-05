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

        # Normalize common auth header names to lowercase (some servers are case-sensitive)
        # This ensures xtoken, authorization, etc. are sent with correct case
        normalized_headers = {}
        header_name_mapping = {}  # Track original -> normalized mapping

        for key, value in headers.items():
            key_lower = key.lower()
            # Normalize known auth headers to lowercase
            # Some servers are case-sensitive, so we normalize common auth headers
            # Also fix common typos
            if key_lower == 'xtoken' or key_lower == 'x-token':
                normalized_key = 'xtoken'  # Always use lowercase (as expected by the API)
                if key != normalized_key:
                    print(f"[ApiClient] ⚠ Normalizing header '{key}' -> 'xtoken' (server expects lowercase)")
                    header_name_mapping[key] = normalized_key
            elif key_lower == 'authorization' or key_lower == 'authuntication':  # Fix typo: Authuntication -> Authorization
                normalized_key = 'authorization'
                if key_lower == 'authuntication':
                    print(f"[ApiClient] ⚠ Fixing typo: '{key}' -> 'authorization'")
                elif key != normalized_key:
                    print(f"[ApiClient] Normalizing header '{key}' -> 'authorization'")
                header_name_mapping[key] = normalized_key
            else:
                normalized_key = key

            # If we already have this normalized key, keep the original case
            # (in case user has both Xtoken and xtoken, prefer the one that's already there)
            if normalized_key not in normalized_headers:
                normalized_headers[normalized_key] = value
            else:
                # Keep existing value, but log the conflict
                print(f"[ApiClient] Header '{key}' conflicts with existing '{normalized_key}', keeping existing value")

        headers = normalized_headers

        print(f"[ApiClient] Request headers ({len(headers)}): {list(headers.keys())}")
        # Debug: Check for auth headers
        auth_keys = [k for k in headers.keys() if k.lower() in ['authorization', 'xtoken', 'token', 'x-auth-token']]
        if auth_keys:
            print(f"[ApiClient] Auth headers present: {auth_keys}")
            # Don't print actual token values for security
            for key in auth_keys:
                value = headers.get(key, '')
                if value:
                    print(f"[ApiClient] {key}: {value[:20]}..." if len(value) > 20 else f"[ApiClient] {key}: {value}")
        else:
            print(f"[ApiClient] WARNING: No authentication headers in request!")

        # Add default headers if not already set (Postman-like behavior)
        # Match Postman's default headers as closely as possible
        default_headers = {
            "Accept": "*/*",  # Postman sends exactly this
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "User-Agent": "API-Tester/1.0",  # Different from Postman but shouldn't matter
            "Cache-Control": "no-cache",  # Postman sends this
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

                # Fix: When no files but there is data, convert data fields to files tuples
                # This forces requests library to send as multipart/form-data instead of urlencoded
                if not files_list and data:
                    # Convert data dict to files tuples: (field_name, (None, field_value))
                    # Using (None, value) format tells requests to send as form field, not file
                    files_list = [(key, (None, str(value))) for key, value in data.items()]
                    data = {}  # Clear data since we're using files

                if files_list:
                    request_kwargs["files"] = files_list
                if data:
                    request_kwargs["data"] = data
            elif endpoint.body_type == RequestType.RAW:
                # For RAW body type, check if it's JSON
                # If body is a dict (parsed JSON), convert back to JSON string
                # If body is a string, send as-is
                if isinstance(endpoint.body, dict):
                    # It's parsed JSON - convert back to JSON string and send as JSON
                    request_kwargs["json"] = endpoint.body
                    # Ensure Content-Type is set
                    if "Content-Type" not in headers:
                        headers["Content-Type"] = "application/json"
                elif isinstance(endpoint.body, str):
                    # It's a raw string - send as data
                    request_kwargs["data"] = endpoint.body
                    # Check if it looks like JSON and set Content-Type accordingly
                    if endpoint.body.strip().startswith('{') or endpoint.body.strip().startswith('['):
                        if "Content-Type" not in headers:
                            headers["Content-Type"] = "application/json"
                else:
                    # Fallback: convert to string
                    request_kwargs["data"] = str(endpoint.body) if endpoint.body is not None else ""

        # Debug: Print final request details before sending
        print(f"[ApiClient] Making {method} request to: {url}")
        print(f"[ApiClient] Final headers being sent ({len(headers)}):")
        for key, value in headers.items():
            # Mask sensitive values
            if key.lower() in ['authorization', 'xtoken', 'token', 'x-auth-token', 'cookie']:
                display_value = f"{value[:10]}...{value[-5:]}" if len(value) > 15 else "***"
                print(f"  {key}: {display_value} (length: {len(value)})")
            else:
                print(f"  {key}: {value}")

        # Make request
        try:
            # Debug: Create a prepared request to see what will actually be sent
            from requests import Request
            req = Request(method=method, url=url, headers=headers)
            # Add body/data/json if present
            if 'json' in request_kwargs:
                req.json = request_kwargs['json']
            elif 'data' in request_kwargs:
                req.data = request_kwargs['data']
            elif 'files' in request_kwargs:
                req.files = request_kwargs['files']
                if 'data' in request_kwargs:
                    req.data = request_kwargs['data']

            prep = self.session.prepare_request(req)
            print(f"[ApiClient] Prepared request headers ({len(prep.headers)}):")
            for key, value in prep.headers.items():
                if key.lower() in ['authorization', 'xtoken', 'token', 'x-auth-token', 'cookie']:
                    display_value = f"{value[:10]}...{value[-5:]}" if len(value) > 15 else "***"
                    print(f"  {key}: {display_value} (length: {len(value)})")
                else:
                    print(f"  {key}: {value}")

            response = self.session.request(method, **request_kwargs)
            response_time_ms = (time.time() - start_time) * 1000

            # Debug: Log response status
            print(f"[ApiClient] Response status: {response.status_code}")
            if response.status_code == 401:
                print(f"[ApiClient] ⚠ 401 Unauthorized - Check if auth headers were sent correctly")
                print(f"[ApiClient] Response headers: {dict(response.headers)}")
                # Try to get error message from response
                try:
                    error_body = response.json() if response.content else {}
                    print(f"[ApiClient] Error response body: {error_body}")
                except:
                    print(f"[ApiClient] Error response text: {response.text[:200]}")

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

