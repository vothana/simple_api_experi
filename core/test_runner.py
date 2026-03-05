"""Test runner for concurrent API testing."""

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Callable, Optional, Dict, Any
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
        body_override: Optional[Any] = None,
        body_type_override: Optional[str] = None,
        body_index: Optional[int] = None,
        call_index: Optional[int] = None,
        variation_name: Optional[str] = None,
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
        print(f"[TestRunner] Resolved headers for user {user.phone if user else 'None'}: {list(headers.keys())}")
        # Debug: Check for auth headers and their values
        auth_keys = [k for k in headers.keys() if k.lower() in ['authorization', 'xtoken', 'token', 'x-auth-token']]
        if auth_keys:
            print(f"[TestRunner] Found auth headers: {auth_keys}")
            for key in auth_keys:
                value = headers.get(key, '')
                if value:
                    # Check for common issues
                    if value.strip() != value:
                        print(f"[TestRunner] ⚠ WARNING: Header '{key}' has leading/trailing whitespace!")
                    if not value:
                        print(f"[TestRunner] ⚠ WARNING: Header '{key}' is empty!")
                    if '{' in value or '}' in value:
                        print(f"[TestRunner] ⚠ WARNING: Header '{key}' contains unresolved variables: {value}")
                    print(f"[TestRunner] Header '{key}' value length: {len(value)}, preview: {value[:30]}...")
        else:
            print(f"[TestRunner] ⚠ WARNING: No authentication headers found in resolved headers!")
            print(f"[TestRunner] Available headers: {list(headers.keys())}")
        
        # Resolve query params
        query_params = VariableResolver.resolve_dict(
            endpoint.query_params.copy(), self.env_variables, user
        )
        
        # Use body type override if provided
        effective_body_type = endpoint.body_type
        effective_body_type_str = endpoint.body_type_str
        if body_type_override:
            # Map body type string to RequestType
            body_type_map = {
                "none": RequestType.JSON,
                "form-data": RequestType.MULTIPART,
                "x-www-form-urlencoded": RequestType.URL_ENCODED,
                "raw": RequestType.RAW,
                "binary": RequestType.MULTIPART,
                "graphql": RequestType.JSON,
            }
            effective_body_type = body_type_map.get(body_type_override, RequestType.JSON)
            effective_body_type_str = body_type_override
        
        # Resolve body (use override if provided)
        # Handle form-data special structure
        body_to_resolve = body_override if body_override is not None else endpoint.body
        resolved_body = None
        
        if body_to_resolve is not None:
            # Determine which body type to use for resolution
            current_body_type = body_type_override if body_type_override else endpoint.body_type_str
            
            if current_body_type == "form-data" and isinstance(body_to_resolve, dict):
                # Form-data has structure: {"data": {...}, "files": [...]}
                # Resolve the data part
                data_part = body_to_resolve.get("data", {})
                if data_part:
                    resolved_data = VariableResolver.resolve_any(
                        data_part, self.env_variables, user
                    )
                    # Keep the form-data structure with resolved data
                    resolved_body = {"data": resolved_data, "files": body_to_resolve.get("files", [])}
                else:
                    resolved_body = body_to_resolve  # Keep original if no data part
            elif current_body_type == "binary" and isinstance(body_to_resolve, dict):
                # Binary: {"file_path": "..."}
                # File path might contain variables
                file_path = body_to_resolve.get("file_path", "")
                if file_path:
                    resolved_file_path = VariableResolver.resolve_string(
                        file_path, self.env_variables, user
                    )
                    resolved_body = {"file_path": resolved_file_path}
                else:
                    resolved_body = body_to_resolve
            else:
                # Regular body (JSON, raw, urlencoded, etc.)
                resolved_body = VariableResolver.resolve_any(
                    body_to_resolve, self.env_variables, user
                )
        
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
            if effective_body_type == RequestType.JSON and "Content-Type" not in headers:
                headers["Content-Type"] = "application/json"

        # Create a temporary endpoint with resolved values for the request
        # Handle files for form-data and binary types
        files = endpoint.files.copy() if endpoint.files else []
        current_body_type = body_type_override if body_type_override else endpoint.body_type_str
        final_body = resolved_body
        
        if current_body_type == "form-data" and isinstance(resolved_body, dict):
            # Form-data structure: {"data": {...}, "files": [...]}
            # Extract data part for body, files part for files list
            if "data" in resolved_body:
                final_body = resolved_body["data"]  # Use data part as body
            if "files" in resolved_body:
                files = resolved_body["files"]  # Use files list
        elif current_body_type == "binary" and isinstance(resolved_body, dict):
            # Binary: {"file_path": "..."}
            # Extract file path for binary type
            file_path = resolved_body.get("file_path")
            if file_path:
                files = [{"key": "file", "path": file_path}]
            final_body = None  # Binary doesn't use body, only files
        
        resolved_endpoint = Endpoint(
            method=endpoint.method,
            path=resolved_path,
            base_url=endpoint.base_url,
            headers=headers,
            query_params=query_params,
            path_params=path_params,
            body=final_body,
            body_type=effective_body_type,
            body_type_str=effective_body_type_str,
            files=files,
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
        response = self.api_client.make_request(resolved_endpoint, body_type_str=effective_body_type_str)

        # Build request info with body
        if final_body is not None:
            request_info["body"] = final_body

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
            body_index=body_index,
            call_index=call_index,
            variation_name=variation_name,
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

    def run_advanced_tests_concurrent(
        self,
        endpoint: Endpoint,
        users: List[User],
        body_variations: List[Dict[str, Any]],
        call_count: int,
        call_mode: str,  # "simultaneous" or "sequential"
        delay_between_bodies_ms: int,
        delay_between_calls_ms: int,
        max_workers: int = 10,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        distribution_mode: str = "all_per_user",  # "all_per_user", "one_per_user", "custom_amount"
        custom_body_amount: int = 1,
        randomize_bodies: bool = False,
    ) -> List[TestResult]:
        """
        Run advanced API tests with multiple body variations and multiple calls.

        Execution flow depends on distribution_mode:
        - "all_per_user": Each user gets all body variations (default)
        - "one_per_user": Each user gets one body variation (by order, cycling if needed)
        - "custom_amount": Each user gets a custom number of body variations

        Returns:
            List of TestResult objects
        """
        import random
        import copy
        
        # Prepare body variations list with original indices preserved
        # Store tuples of (body_variation, original_index) to track original position
        available_bodies_with_idx = [(copy.deepcopy(bv), idx) for idx, bv in enumerate(body_variations)]
        
        # Determine which bodies each user gets based on distribution mode
        user_body_assignments = []
        
        if distribution_mode == "one_per_user":
            # One body per user
            if randomize_bodies:
                # Randomly pick one body for each user
                for user in users:
                    if available_bodies_with_idx:
                        # Randomly select one body for this user (deep copy to ensure independence)
                        selected_body, original_idx = random.choice(available_bodies_with_idx)
                        # Store original index in the body variation dict for later reference
                        body_copy = copy.deepcopy(selected_body)
                        body_copy["_original_index"] = original_idx
                        user_body_assignments.append([body_copy])
                    else:
                        user_body_assignments.append([])
            else:
                # By order, cycling if needed
                for user_idx, user in enumerate(users):
                    body_idx = user_idx % len(available_bodies_with_idx) if available_bodies_with_idx else 0
                    if available_bodies_with_idx:
                        # Deep copy to ensure independence
                        selected_body, original_idx = available_bodies_with_idx[body_idx]
                        body_copy = copy.deepcopy(selected_body)
                        body_copy["_original_index"] = original_idx
                        user_body_assignments.append([body_copy])
                    else:
                        user_body_assignments.append([])
        
        elif distribution_mode == "custom_amount":
            # Custom amount per user
            # Validate amount
            actual_amount = min(custom_body_amount, len(available_bodies_with_idx)) if available_bodies_with_idx else 0
            
            if randomize_bodies:
                # Randomly select N bodies for each user
                for user in users:
                    if available_bodies_with_idx and actual_amount > 0:
                        # Randomly select without replacement, then deep copy
                        selected = random.sample(available_bodies_with_idx, min(actual_amount, len(available_bodies_with_idx)))
                        body_copies = []
                        for bv, orig_idx in selected:
                            body_copy = copy.deepcopy(bv)
                            body_copy["_original_index"] = orig_idx
                            body_copies.append(body_copy)
                        user_body_assignments.append(body_copies)
                    else:
                        user_body_assignments.append([])
            else:
                # Select first N bodies in order (cycling if needed)
                for user_idx, user in enumerate(users):
                    if available_bodies_with_idx and actual_amount > 0:
                        selected = []
                        for i in range(actual_amount):
                            body_idx = (user_idx * actual_amount + i) % len(available_bodies_with_idx)
                            selected_body, original_idx = available_bodies_with_idx[body_idx]
                            body_copy = copy.deepcopy(selected_body)
                            body_copy["_original_index"] = original_idx
                            selected.append(body_copy)
                        user_body_assignments.append(selected)
                    else:
                        user_body_assignments.append([])
        
        else:  # "all_per_user" (default)
            # All bodies per user
            if randomize_bodies:
                # When randomization is enabled, each user gets ONE random body
                # (This makes more sense than all bodies in random order)
                for user in users:
                    if available_bodies_with_idx:
                        # Randomly select one body for this user
                        selected_body, original_idx = random.choice(available_bodies_with_idx)
                        body_copy = copy.deepcopy(selected_body)
                        body_copy["_original_index"] = original_idx
                        user_body_assignments.append([body_copy])
                    else:
                        user_body_assignments.append([])
            else:
                # Each user gets all bodies in original order
                body_copies = []
                for bv, orig_idx in available_bodies_with_idx:
                    body_copy = copy.deepcopy(bv)
                    body_copy["_original_index"] = orig_idx
                    body_copies.append(body_copy)
                for user in users:
                    user_body_assignments.append(copy.deepcopy(body_copies))
        
        # Calculate total operations
        total_users = len(users)
        total_operations = sum(len(bodies) * call_count for bodies in user_body_assignments)
        
        results = []
        stop_signal = StopSignal()
        completed_operations = 0

        def run_user_tests(user: User, user_bodies: List[Dict[str, Any]], user_index: int) -> List[TestResult]:
            """Run all tests for a single user with assigned bodies."""
            user_results = []
            
            for local_body_idx, body_variation in enumerate(user_bodies):
                # Get original index from stored metadata, or use local index as fallback
                original_body_idx = body_variation.get("_original_index", local_body_idx)
                # Check stop signal
                if stop_signal.is_stopped():
                    break
                
                body_data = body_variation.get("body_data")
                body_type = body_variation.get("body_type", "none")
                variation_name = body_variation.get("name", f"Body Variation {original_body_idx + 1}")
                
                if call_mode == "simultaneous":
                    # Submit all calls at once
                    call_results = []
                    with ThreadPoolExecutor(max_workers=call_count) as call_executor:
                        futures = []
                        for call_idx in range(call_count):
                            future = call_executor.submit(
                                self.run_test,
                                endpoint,
                                user,
                                None,  # No progress callback for individual calls
                                body_data,  # Pass original body_data, not processed
                                body_type,
                                original_body_idx,
                                call_idx,
                                variation_name,
                            )
                            futures.append((future, call_idx))
                        
                        for future, call_idx in futures:
                            try:
                                result = future.result()
                                call_results.append(result)
                                user_results.append(result)
                            except Exception as e:
                                # Create error result
                                error_result = TestResult(
                                    user_id=user._id or str(user.phone) if user.phone else "unknown",
                                    endpoint=endpoint.path,
                                    method=endpoint.method.value,
                                    request={"url": endpoint.get_full_url(), "method": endpoint.method.value},
                                    response={},
                                    timestamp=datetime.now().isoformat(),
                                    success=False,
                                    error=f"Exception: {str(e)}",
                                    response_time_ms=0.0,
                                    body_index=original_body_idx,
                                    call_index=call_idx,
                                    variation_name=variation_name,
                                )
                                user_results.append(error_result)
                else:
                    # Sequential mode: execute calls one by one with delay
                    for call_idx in range(call_count):
                        if stop_signal.is_stopped():
                            break
                        
                        try:
                            result = self.run_test(
                                endpoint,
                                user,
                                None,
                                body_data,  # Pass original body_data
                                body_type,
                                original_body_idx,
                                call_idx,
                                variation_name,
                            )
                            user_results.append(result)
                        except Exception as e:
                            # Create error result
                            error_result = TestResult(
                                user_id=user._id or str(user.phone) if user.phone else "unknown",
                                endpoint=endpoint.path,
                                method=endpoint.method.value,
                                request={"url": endpoint.get_full_url(), "method": endpoint.method.value},
                                response={},
                                timestamp=datetime.now().isoformat(),
                                success=False,
                                error=f"Exception: {str(e)}",
                                response_time_ms=0.0,
                                body_index=original_body_idx,
                                call_index=call_idx,
                                variation_name=variation_name,
                            )
                            user_results.append(error_result)
                        
                        # Wait between calls (except after last call)
                        if call_idx < call_count - 1 and delay_between_calls_ms > 0:
                            time.sleep(delay_between_calls_ms / 1000.0)
                
                # Wait between bodies (except after last body)
                if local_body_idx < len(user_bodies) - 1 and delay_between_bodies_ms > 0:
                    time.sleep(delay_between_bodies_ms / 1000.0)
            
            return user_results

        # Execute tests for all users concurrently
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_user = {
                executor.submit(run_user_tests, user, user_body_assignments[user_idx], user_idx): user
                for user_idx, user in enumerate(users)
            }

            for future in as_completed(future_to_user):
                # Check stop signal
                if stop_signal.is_stopped():
                    if progress_callback:
                        progress_callback(completed_operations, total_operations, "⚠️ Operation stopped by user")
                    # Cancel remaining futures
                    for f in future_to_user:
                        f.cancel()
                    break

                user = future_to_user[future]
                try:
                    user_results = future.result()
                    results.extend(user_results)
                    completed_operations += len(user_results)
                    
                    if progress_callback:
                        user_id = user._id or str(user.phone) if user.phone else "unknown"
                        success_count = sum(1 for r in user_results if r.success)
                        total_count = len(user_results)
                        progress_callback(
                            completed_operations,
                            total_operations,
                            f"✓ User {user_id}: {success_count}/{total_count} successful",
                        )
                except Exception as e:
                    if progress_callback:
                        user_id = user._id or str(user.phone) if user.phone else "unknown"
                        progress_callback(
                            completed_operations,
                            total_operations,
                            f"✗ User {user_id}: Error - {str(e)}",
                        )

        return results

    def close(self):
        """Close API client."""
        self.api_client.close()

