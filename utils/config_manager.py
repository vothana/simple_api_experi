"""Configuration manager for saving/loading encrypted configs."""

import json
import base64
from pathlib import Path
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os


class ConfigManager:
    """Manages encrypted configuration storage."""

    def __init__(self, config_dir: str = "config_data"):
        """Initialize config manager."""
        self.config_dir = Path(config_dir)
        self.config_dir.mkdir(exist_ok=True)
        
        # Config file paths
        self.settings_config_path = self.config_dir / "settings.encrypted.json"
        self.user_creation_config_path = self.config_dir / "user_creation.encrypted.json"
        self.login_config_path = self.config_dir / "login.encrypted.json"
        self.runner_config_path = self.config_dir / "runner.encrypted.json"
        self.api_test_config_path = self.config_dir / "api_test.encrypted.json"
        self.advanced_testing_config_path = self.config_dir / "advanced_testing.encrypted.json"
        
        # Generate or load encryption key
        self.key = self._get_or_create_key()

    def _get_or_create_key(self) -> bytes:
        """Get or create encryption key."""
        key_file = self.config_dir / ".key"
        
        if key_file.exists():
            # Load existing key
            with open(key_file, "rb") as f:
                return f.read()
        else:
            # Generate new key
            key = Fernet.generate_key()
            with open(key_file, "wb") as f:
                f.write(key)
            # Set restrictive permissions (Unix only)
            try:
                os.chmod(key_file, 0o600)
            except:
                pass  # Windows doesn't support chmod
            return key

    def _derive_key_from_password(self, password: str, salt: bytes) -> bytes:
        """Derive encryption key from password."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key

    def _encrypt(self, data: Dict[str, Any]) -> str:
        """Encrypt data."""
        fernet = Fernet(self.key)
        json_str = json.dumps(data, indent=2)
        encrypted = fernet.encrypt(json_str.encode())
        return base64.b64encode(encrypted).decode()

    def _decrypt(self, encrypted_data: str) -> Dict[str, Any]:
        """Decrypt data."""
        try:
            fernet = Fernet(self.key)
            encrypted_bytes = base64.b64decode(encrypted_data.encode())
            decrypted = fernet.decrypt(encrypted_bytes)
            data = json.loads(decrypted.decode())
            print(f"[ConfigManager] Successfully decrypted data with keys: {list(data.keys()) if isinstance(data, dict) else 'not a dict'}")
            return data
        except Exception as e:
            print(f"[ConfigManager] Error decrypting data: {e}")
            print(f"[ConfigManager] Encrypted data length: {len(encrypted_data)}")
            raise

    def save_settings_config(self, config: Dict[str, Any]) -> bool:
        """Save settings panel configuration."""
        try:
            encrypted = self._encrypt(config)
            with open(self.settings_config_path, "w") as f:
                json.dump({"encrypted": encrypted}, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving settings config: {e}")
            return False

    def load_settings_config(self) -> Optional[Dict[str, Any]]:
        """Load settings panel configuration."""
        try:
            if not self.settings_config_path.exists():
                return None
            
            with open(self.settings_config_path, "r") as f:
                data = json.load(f)
            
            encrypted = data.get("encrypted")
            if encrypted:
                return self._decrypt(encrypted)
            return None
        except Exception as e:
            print(f"Error loading settings config: {e}")
            return None

    def save_user_creation_config(self, config: Dict[str, Any]) -> bool:
        """Save user creation tab configuration."""
        try:
            encrypted = self._encrypt(config)
            with open(self.user_creation_config_path, "w") as f:
                json.dump({"encrypted": encrypted}, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving user creation config: {e}")
            return False

    def load_user_creation_config(self) -> Optional[Dict[str, Any]]:
        """Load user creation tab configuration."""
        try:
            if not self.user_creation_config_path.exists():
                return None
            
            with open(self.user_creation_config_path, "r") as f:
                data = json.load(f)
            
            encrypted = data.get("encrypted")
            if encrypted:
                return self._decrypt(encrypted)
            return None
        except Exception as e:
            print(f"Error loading user creation config: {e}")
            return None

    def save_login_config(self, config: Dict[str, Any]) -> bool:
        """Save login tab configuration."""
        try:
            encrypted = self._encrypt(config)
            with open(self.login_config_path, "w") as f:
                json.dump({"encrypted": encrypted}, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving login config: {e}")
            return False

    def load_login_config(self) -> Optional[Dict[str, Any]]:
        """Load login tab configuration."""
        try:
            if not self.login_config_path.exists():
                return None
            
            with open(self.login_config_path, "r") as f:
                data = json.load(f)
            
            encrypted = data.get("encrypted")
            if encrypted:
                return self._decrypt(encrypted)
            return None
        except Exception as e:
            print(f"Error loading login config: {e}")
            return None

    def save_runner_config(self, config: Dict[str, Any]) -> bool:
        """Save runner tab configuration."""
        try:
            encrypted = self._encrypt(config)
            with open(self.runner_config_path, "w") as f:
                json.dump({"encrypted": encrypted}, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving runner config: {e}")
            return False

    def load_runner_config(self) -> Optional[Dict[str, Any]]:
        """Load runner tab configuration."""
        try:
            if not self.runner_config_path.exists():
                return None
            
            with open(self.runner_config_path, "r") as f:
                data = json.load(f)
            
            encrypted = data.get("encrypted")
            if encrypted:
                return self._decrypt(encrypted)
            return None
        except Exception as e:
            print(f"Error loading runner config: {e}")
            return None

    def save_api_test_config(self, config: Dict[str, Any]) -> bool:
        """Save API test tab configuration."""
        try:
            encrypted = self._encrypt(config)
            with open(self.api_test_config_path, "w") as f:
                json.dump({"encrypted": encrypted}, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving API test config: {e}")
            return False

    def load_api_test_config(self) -> Optional[Dict[str, Any]]:
        """Load API test tab configuration."""
        try:
            if not self.api_test_config_path.exists():
                return None
            
            with open(self.api_test_config_path, "r") as f:
                data = json.load(f)
            
            encrypted = data.get("encrypted")
            if encrypted:
                return self._decrypt(encrypted)
            return None
        except Exception as e:
            print(f"Error loading API test config: {e}")
            return None

    def save_advanced_testing_config(self, config: Dict[str, Any]) -> bool:
        """Save advanced testing configuration."""
        try:
            encrypted = self._encrypt(config)
            with open(self.advanced_testing_config_path, "w") as f:
                json.dump({"encrypted": encrypted}, f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving advanced testing config: {e}")
            return False

    def load_advanced_testing_config(self) -> Optional[Dict[str, Any]]:
        """Load advanced testing configuration."""
        try:
            if not self.advanced_testing_config_path.exists():
                return None
            
            with open(self.advanced_testing_config_path, "r") as f:
                data = json.load(f)
            
            encrypted = data.get("encrypted")
            if encrypted:
                return self._decrypt(encrypted)
            return None
        except Exception as e:
            print(f"Error loading advanced testing config: {e}")
            return None

