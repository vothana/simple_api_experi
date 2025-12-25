"""User data model."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class User:
    """User model for API testing."""

    _id: Optional[str] = None
    phone: Optional[int] = None
    token: Optional[str] = None
    x_token: Optional[str] = None  # Alternative token field name
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[str] = None
    group_type: Optional[str] = None
    is_login: Optional[int] = None
    photo: Optional[str] = None
    accepted_post_policy: Optional[int] = None
    password: Optional[str] = None
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    device_os: Optional[str] = None
    player_id: Optional[str] = None
    app_version: Optional[str] = None
    extra_data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert user to dictionary."""
        data = {
            "_id": self._id,
            "phone": self.phone,
            "token": self.token,
            "x_token": self.x_token,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "gender": self.gender,
            "group_type": self.group_type,
            "is_login": self.is_login,
            "photo": self.photo,
            "accepted_post_policy": self.accepted_post_policy,
            "device_id": self.device_id,
            "device_name": self.device_name,
            "device_os": self.device_os,
            "player_id": self.player_id,
            "app_version": self.app_version,
        }
        # Add extra data (fields from API response that aren't in the model)
        data.update(self.extra_data)
        # Remove None values
        return {k: v for k, v in data.items() if v is not None}

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        """Create user from dictionary."""
        user = cls()
        for key, value in data.items():
            if hasattr(user, key):
                setattr(user, key, value)
            else:
                user.extra_data[key] = value
        return user

    def get_login_payload(self) -> dict:
        """Get payload for login request."""
        payload = {
            "phone": self.phone,
            "password": self.password,
        }
        if self.device_id:
            payload["device_id"] = self.device_id
        if self.device_name:
            payload["device_name"] = self.device_name
        if self.device_os:
            payload["device_os"] = self.device_os
        if self.player_id:
            payload["player_id"] = self.player_id
        if self.app_version:
            payload["app_version"] = self.app_version
        if self.accepted_post_policy is not None:
            payload["accepted_post_policy"] = self.accepted_post_policy
        return payload

    def get_register_payload(self) -> dict:
        """Get payload for registration request."""
        payload = {
            "first_name": self.first_name,
            "last_name": self.last_name,
            "phone": self.phone,
            "password": self.password,
            "confirm_password": self.password,
        }
        if self.gender:
            payload["gender"] = self.gender
        if self.device_id:
            payload["device_id"] = self.device_id
        if self.device_name:
            payload["device_name"] = self.device_name
        if self.device_os:
            payload["device_os"] = self.device_os
        if self.player_id:
            payload["player_id"] = self.player_id
        if self.app_version:
            payload["app_version"] = self.app_version
        return payload

    def is_logged_in(self) -> bool:
        """Check if user has a valid token."""
        return (self.token is not None and len(self.token) > 0) or (self.x_token is not None and len(self.x_token) > 0)

    def get_token(self) -> Optional[str]:
        """Get token (prefer x_token over token)."""
        return self.x_token if self.x_token else self.token

    def clear_token(self):
        """Clear both token and x_token."""
        self.token = None
        self.x_token = None

