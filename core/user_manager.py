"""User management for creation and login operations."""

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Callable, Optional, Dict, Any
from models.user import User
from models.endpoint import Endpoint, HttpMethod, RequestType
from core.api_client import ApiClient
from core.stop_signal import StopSignal


class UserManager:
    """Manage user creation and login operations."""

    def __init__(self, base_url: str, register_endpoint: str = "/user/register", login_endpoint: str = "/user/login", headers: Dict[str, str] = None):
        """Initialize user manager."""
        self.base_url = base_url.rstrip("/")
        self.register_endpoint = register_endpoint
        self.login_endpoint = login_endpoint
        self.api_client = ApiClient()
        self.headers = headers or {}

    def validate_token(self, user: User) -> tuple[bool, Optional[str], Optional[int]]:
        """
        Validate user token by calling /me/notify endpoint.
        
        Returns:
            Tuple of (is_valid, error_message, error_code)
            - is_valid: True if token is valid, False otherwise
            - error_message: Error message if invalid
            - error_code: Error code from response (4005, 4004, 4108, 4109, etc.)
        """
        token = user.get_token()
        if not token:
            return False, "No token available", None
        
        endpoint = Endpoint(
            method=HttpMethod.GET,
            path="/me/notify",
            base_url=self.base_url,
            headers=self.headers.copy(),
            body_type=RequestType.JSON,
        )
        
        response = self.api_client.make_request(endpoint, user_token=token)
        
        if response["success"]:
            return True, None, None
        
        # Check error code in response
        error_code = None
        error_msg = response.get("error") or "Token validation failed"
        
        # Try to extract error code from response body
        response_body = response.get("body")
        if isinstance(response_body, dict):
            # Check for msg field (common in API responses)
            if "msg" in response_body:
                error_code = response_body["msg"]
            # Check for code field
            elif "code" in response_body:
                error_code = response_body["code"]
            # Check for error_code field
            elif "error_code" in response_body:
                error_code = response_body["error_code"]
        
        return False, error_msg, error_code

    def create_user(
        self,
        user: User,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> tuple[User, bool, Optional[str]]:
        """
        Create a single user.

        Returns:
            Tuple of (user, success, error_message)
        """
        endpoint = Endpoint(
            method=HttpMethod.POST,
            path=self.register_endpoint,
            base_url=self.base_url,
            headers=self.headers.copy(),
            body=user.get_register_payload(),
            body_type=RequestType.JSON,
        )

        response = self.api_client.make_request(endpoint)

        if response["success"] and response["body"]:
            try:
                # Extract user data from response
                response_data = response["body"]
                if isinstance(response_data, dict):
                    if "data" in response_data:
                        user_data = response_data["data"]
                    else:
                        user_data = response_data

                    # Copy ALL fields from response to user model
                    # This preserves all fields returned by the API
                    for key, value in user_data.items():
                        if hasattr(user, key):
                            # Set known attributes directly
                            setattr(user, key, value)
                        else:
                            # Store unknown fields in extra_data
                            user.extra_data[key] = value

                    return user, True, None
                else:
                    return user, False, f"Unexpected response format: {type(response_data)}"
            except Exception as e:
                return user, False, f"Error parsing response: {str(e)}"
        else:
            # More detailed error message
            status_code = response.get("status_code", "N/A")
            error_msg = response.get("error")
            response_body = response.get("body")
            
            if error_msg:
                error_detail = f"Status: {status_code}, Error: {error_msg}"
            elif response_body:
                if isinstance(response_body, dict):
                    error_detail = f"Status: {status_code}, Response: {response_body}"
                else:
                    error_detail = f"Status: {status_code}, Response: {str(response_body)[:200]}"
            else:
                error_detail = f"Status: {status_code}, No response body"
            
            return user, False, f"Registration failed: {error_detail}"

    def login_user(
        self,
        user: User,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> tuple[User, bool, Optional[str]]:
        """
        Login a single user.

        Returns:
            Tuple of (user, success, error_message)
        """
        endpoint = Endpoint(
            method=HttpMethod.POST,
            path=self.login_endpoint,
            base_url=self.base_url,
            headers=self.headers.copy(),
            body=user.get_login_payload(),
            body_type=RequestType.JSON,
        )

        response = self.api_client.make_request(endpoint)

        if response["success"] and response["body"]:
            try:
                # Extract user data from response
                response_data = response["body"]
                if isinstance(response_data, dict):
                    if "data" in response_data:
                        user_data = response_data["data"]
                    else:
                        user_data = response_data

                    # Copy ALL fields from response to user model
                    # This preserves all fields returned by the API
                    for key, value in user_data.items():
                        if hasattr(user, key):
                            # Set known attributes directly
                            setattr(user, key, value)
                        else:
                            # Store unknown fields in extra_data
                            user.extra_data[key] = value

                    return user, True, None
                else:
                    return user, False, f"Unexpected response format: {type(response_data)}"
            except Exception as e:
                return user, False, f"Error parsing response: {str(e)}"
        else:
            # More detailed error message
            status_code = response.get("status_code", "N/A")
            error_msg = response.get("error")
            response_body = response.get("body")
            
            if error_msg:
                error_detail = f"Status: {status_code}, Error: {error_msg}"
            elif response_body:
                if isinstance(response_body, dict):
                    error_detail = f"Status: {status_code}, Response: {response_body}"
                else:
                    error_detail = f"Status: {status_code}, Response: {str(response_body)[:200]}"
            else:
                error_detail = f"Status: {status_code}, No response body"
            
            return user, False, f"Login failed: {error_detail}"

    def create_users_concurrent(
        self,
        users: List[User],
        max_workers: int = 10,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> List[tuple[User, bool, Optional[str]]]:
        """
        Create multiple users concurrently.

        Returns:
            List of tuples (user, success, error_message)
        """
        results = []
        total = len(users)
        stop_signal = StopSignal()

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_user = {
                executor.submit(self.create_user, user, progress_callback): user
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
                    user, success, error = result
                    results.append(result)
                    if progress_callback:
                        phone = user.phone or "N/A"
                        name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
                        if success:
                            user_id = user._id or "N/A"
                            progress_callback(
                                completed, 
                                total, 
                                f"✅ Created user {phone} ({name}) - ID: {user_id}"
                            )
                        else:
                            error_short = (error or "Unknown error")[:100]
                            progress_callback(
                                completed, 
                                total, 
                                f"❌ Failed user {phone} ({name}): {error_short}"
                            )
                except Exception as e:
                    phone = user.phone or "N/A"
                    error_msg = f"Exception: {str(e)}"
                    results.append((user, False, error_msg))
                    if progress_callback:
                        progress_callback(
                            completed, 
                            total, 
                            f"❌ Exception for user {phone}: {str(e)}"
                        )

        return results

    def login_users_concurrent(
        self,
        users: List[User],
        max_workers: int = 10,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> List[tuple[User, bool, Optional[str]]]:
        """
        Login multiple users concurrently.

        Returns:
            List of tuples (user, success, error_message)
        """
        results = []
        total = len(users)
        stop_signal = StopSignal()

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_user = {
                executor.submit(self.login_user, user, progress_callback): user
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
                    user, success, error = result
                    results.append(result)
                    if progress_callback:
                        phone = user.phone or "N/A"
                        name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
                        if success:
                            user_id = user._id or "N/A"
                            token_status = "✓" if user.token else "✗"
                            progress_callback(
                                completed, 
                                total, 
                                f"✅ Logged in user {phone} ({name}) - ID: {user_id} | Token: {token_status}"
                            )
                        else:
                            error_short = (error or "Unknown error")[:100]
                            progress_callback(
                                completed, 
                                total, 
                                f"❌ Failed login {phone} ({name}): {error_short}"
                            )
                except Exception as e:
                    phone = user.phone or "N/A"
                    error_msg = f"Exception: {str(e)}"
                    results.append((user, False, error_msg))
                    if progress_callback:
                        progress_callback(
                            completed, 
                            total, 
                            f"❌ Exception for user {phone}: {str(e)}"
                        )

        return results

    def load_users_from_json(self, file_path: str) -> List[User]:
        """Load users from JSON file."""
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        users = []
        if isinstance(data, list):
            for item in data:
                users.append(User.from_dict(item))
        elif isinstance(data, dict):
            users.append(User.from_dict(data))

        return users

    def save_users_to_json(self, users: List[User], file_path: str):
        """Save users to JSON file."""
        user_dicts = [user.to_dict() for user in users]
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(user_dicts, f, indent=2, ensure_ascii=False)

    def close(self):
        """Close API client."""
        self.api_client.close()

