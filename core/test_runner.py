"""Test runner for concurrent API testing."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Callable, Optional
from datetime import datetime

from models.user import User
from models.endpoint import Endpoint, HttpMethod, RequestType
from models.result import TestResult
from core.api_client import ApiClient
from core.stop_signal import StopSignal
from utils.variable_resolver import VariableResolver


class TestRunner:
    """Run API tests concurrently."""

    def __init__(self, env_variables: dict = None):
        """Initialize test runner."""
        self.api_client = ApiClient()
        self.env_variables = env_variables or {}

    def run_test(
        self,
        endpoint: Endpoint,
        user: User,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> TestResult:
        """
        Run a single API test for a user.

        Returns:
            TestResult object
        """
        # Resolve variables in endpoint data
        # First, resolve path params (URL params) - these may contain variables
        path_params = VariableResolver.resolve_dict(
            endpoint.path_params.copy(), self.env_variables, user
        )
        
        # Then resolve path (may contain variables)
        resolved_path = VariableResolver.resolve_string(
            endpoint.path, self.env_variables, user
        )
        
        # Replace URL parameters in path AFTER variable resolution
        # This allows variables in URL param values to be resolved first
        for key, value in path_params.items():
            resolved_path = resolved_path.replace(f"{{{key}}}", str(value))
        
        # Resolve headers
        headers = VariableResolver.resolve_dict(
            endpoint.headers.copy(), self.env_variables, user
        )
        
        # Resolve query params
        query_params = VariableResolver.resolve_dict(
            endpoint.query_params.copy(), self.env_variables, user
        )
        
        # Resolve body
        resolved_body = VariableResolver.resolve_any(
            endpoint.body, self.env_variables, user
        ) if endpoint.body is not None else None
        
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
        if resolved_body is not None and endpoint.method in [
            HttpMethod.POST,
            HttpMethod.PUT,
            HttpMethod.PATCH,
        ]:
            if endpoint.body_type == RequestType.JSON and "Content-Type" not in headers:
                headers["Content-Type"] = "application/json"

        # Create a temporary endpoint with resolved values for the request
        resolved_endpoint = Endpoint(
            method=endpoint.method,
            path=resolved_path,
            base_url=endpoint.base_url,
            headers=headers,
            query_params=query_params,
            path_params=path_params,
            body=resolved_body,
            body_type=endpoint.body_type,
            body_type_str=endpoint.body_type_str,
            files=endpoint.files,
            timeout=endpoint.timeout,
        )

        # Prepare request info with complete headers
        request_info = {
            "url": resolved_endpoint.get_full_url(),
            "method": endpoint.method.value,
            "headers": headers,
            "query_params": query_params,
            "path_params": path_params,
        }

        # Make request with resolved endpoint
        # Note: user_token parameter removed - authentication headers should be set manually in headers
        response = self.api_client.make_request(resolved_endpoint, body_type_str=endpoint.body_type_str)

        # Build request info with body
        if resolved_body is not None:
            request_info["body"] = resolved_body

        # Create result
        result = TestResult(
            user_id=user._id or str(user.phone) if user.phone else "unknown",
            endpoint=endpoint.path,
            method=endpoint.method.value,
            request=request_info,
            response={
                "status_code": response["status_code"],
                "headers": response["headers"],
                "body": response["body"],
            },
            timestamp=datetime.now().isoformat(),
            success=response["success"],
            error=response.get("error"),
            response_time_ms=response["response_time_ms"],
        )

        return result

    def run_tests_concurrent(
        self,
        endpoint: Endpoint,
        users: List[User],
        max_workers: int = 10,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> List[TestResult]:
        """
        Run API tests concurrently for multiple users.

        Returns:
            List of TestResult objects
        """
        results = []
        total = len(users)
        stop_signal = StopSignal()

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_user = {
                executor.submit(self.run_test, endpoint, user, progress_callback): user
                for user in users
            }

            completed = 0
            for future in as_completed(future_to_user):
                # Check stop signal
                if stop_signal.is_stopped():
                    if progress_callback:
                        progress_callback(completed, total, "⚠️ Operation stopped by user")
                    # Cancel remaining futures
                    for f in future_to_user:
                        f.cancel()
                    break

                completed += 1
                user = future_to_user[future]
                try:
                    result = future.result()
                    results.append(result)
                    if progress_callback:
                        user_id = user._id or str(user.phone) if user.phone else "unknown"
                        status = "✓" if result.success else "✗"
                        progress_callback(
                            completed,
                            total,
                            f"{status} User {user_id}: {result.response.get('status_code', 'N/A')} ({result.response_time_ms:.0f}ms)",
                        )
                except Exception as e:
                    # Create error result
                    error_result = TestResult(
                        user_id=user._id or str(user.phone) if user.phone else "unknown",
                        endpoint=endpoint.path,
                        method=endpoint.method.value,
                        request={
                            "url": endpoint.get_full_url(),
                            "method": endpoint.method.value,
                        },
                        response={},
                        timestamp=datetime.now().isoformat(),
                        success=False,
                        error=f"Exception: {str(e)}",
                        response_time_ms=0.0,
                    )
                    results.append(error_result)
                    if progress_callback:
                        user_id = user._id or str(user.phone) if user.phone else "unknown"
                        progress_callback(
                            completed,
                            total,
                            f"✗ User {user_id}: Error - {str(e)}",
                        )

        return results

    def close(self):
        """Close API client."""
        self.api_client.close()

