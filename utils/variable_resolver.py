"""Variable resolver for Postman-like variable substitution."""

import re
from typing import Any, Dict, Optional
from models.user import User


class VariableResolver:
    """Resolve variables in strings (Postman-like)."""

    # Pattern to match variables: {env.var_name} or {user_auth.field_name}
    VARIABLE_PATTERN = re.compile(r'\{(\w+)\.([\w.]+)\}')

    @staticmethod
    def resolve_string(
        text: str,
        env_vars: Optional[Dict[str, Any]] = None,
        user: Optional[User] = None,
    ) -> str:
        """
        Resolve variables in a string.
        
        Args:
            text: String that may contain variables like {env.api_key} or {user_auth._id}
            env_vars: Dictionary of environment variables (from settings)
            user: User object for user_auth variables
            
        Returns:
            String with variables replaced
        """
        if not text or not isinstance(text, str):
            return text

        env_vars = env_vars or {}
        
        def replace_var(match):
            prefix = match.group(1)
            var_name = match.group(2)
            
            if prefix == "env":
                # Environment variable
                value = env_vars.get(var_name)
                if value is not None:
                    return str(value)
                # Variable not found - return original
                return match.group(0)
            
            elif prefix == "user_auth":
                # User authentication variable
                if user is None:
                    return match.group(0)  # No user available
                
                # Support nested access like user_auth._id, user_auth.phone, etc.
                value = VariableResolver._get_user_value(user, var_name)
                if value is not None:
                    return str(value)
                # Variable not found - return original
                return match.group(0)
            
            # Unknown prefix - return original
            return match.group(0)

        return VariableResolver.VARIABLE_PATTERN.sub(replace_var, text)

    @staticmethod
    def _get_user_value(user: User, var_name: str) -> Any:
        """
        Get value from user object, supporting nested access.
        
        Examples:
            _id -> user._id
            phone -> user.phone
            token -> user.get_token()
            x_token -> user.x_token
        """
        # Special handling for token
        if var_name == "token":
            return user.get_token()
        
        # Direct attribute access
        if hasattr(user, var_name):
            return getattr(user, var_name)
        
        # Check extra_data
        if hasattr(user, "extra_data") and var_name in user.extra_data:
            return user.extra_data[var_name]
        
        return None

    @staticmethod
    def resolve_dict(
        data: Dict[str, Any],
        env_vars: Optional[Dict[str, Any]] = None,
        user: Optional[User] = None,
    ) -> Dict[str, Any]:
        """
        Resolve variables in a dictionary (recursively).
        
        Args:
            data: Dictionary that may contain variables in values
            env_vars: Dictionary of environment variables
            user: User object for user_auth variables
            
        Returns:
            Dictionary with variables replaced
        """
        if not isinstance(data, dict):
            return data

        resolved = {}
        for key, value in data.items():
            # Resolve key (though typically keys don't have variables)
            resolved_key = VariableResolver.resolve_string(
                str(key), env_vars, user
            ) if isinstance(key, str) else key
            
            # Resolve value
            if isinstance(value, str):
                resolved_value = VariableResolver.resolve_string(value, env_vars, user)
            elif isinstance(value, dict):
                resolved_value = VariableResolver.resolve_dict(value, env_vars, user)
            elif isinstance(value, list):
                resolved_value = VariableResolver.resolve_list(value, env_vars, user)
            else:
                resolved_value = value
            
            resolved[resolved_key] = resolved_value

        return resolved

    @staticmethod
    def resolve_list(
        data: list,
        env_vars: Optional[Dict[str, Any]] = None,
        user: Optional[User] = None,
    ) -> list:
        """
        Resolve variables in a list (recursively).
        
        Args:
            data: List that may contain variables in items
            env_vars: Dictionary of environment variables
            user: User object for user_auth variables
            
        Returns:
            List with variables replaced
        """
        if not isinstance(data, list):
            return data

        resolved = []
        for item in data:
            if isinstance(item, str):
                resolved_item = VariableResolver.resolve_string(item, env_vars, user)
            elif isinstance(item, dict):
                resolved_item = VariableResolver.resolve_dict(item, env_vars, user)
            elif isinstance(item, list):
                resolved_item = VariableResolver.resolve_list(item, env_vars, user)
            else:
                resolved_item = item
            resolved.append(resolved_item)

        return resolved

    @staticmethod
    def resolve_any(
        data: Any,
        env_vars: Optional[Dict[str, Any]] = None,
        user: Optional[User] = None,
    ) -> Any:
        """
        Resolve variables in any data type.
        
        Args:
            data: Any data that may contain variables
            env_vars: Dictionary of environment variables
            user: User object for user_auth variables
            
        Returns:
            Data with variables replaced
        """
        if isinstance(data, str):
            return VariableResolver.resolve_string(data, env_vars, user)
        elif isinstance(data, dict):
            return VariableResolver.resolve_dict(data, env_vars, user)
        elif isinstance(data, list):
            return VariableResolver.resolve_list(data, env_vars, user)
        else:
            return data

