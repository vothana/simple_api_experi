"""Login tab widget."""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QProgressBar,
    QTextEdit,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QListWidget,
    QListWidgetItem,
    QCheckBox,
    QDialog,
    QSplitter,
)
from PyQt6.QtCore import pyqtSignal, QThread, Qt

import sys
import random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import AppSettings
from models.user import User
from core.user_manager import UserManager
from core.result_handler import ResultHandler
from core.stop_signal import StopSignal
from gui.dialogs.resource_warning import ResourceWarningDialog
from gui.widgets.headers_editor import HeadersEditor
from utils.resource_monitor import ResourceMonitor
from utils.config_manager import ConfigManager


class LoginWorker(QThread):
    """Worker thread for login."""

    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(list)

    def __init__(self, user_manager: UserManager, users: list[User], max_workers: int):
        """Initialize worker."""
        super().__init__()
        self.user_manager = user_manager
        self.users = users
        self.max_workers = max_workers

    def run(self):
        """Run login."""
        results = self.user_manager.login_users_concurrent(
            self.users,
            max_workers=self.max_workers,
            progress_callback=self.progress.emit,
        )
        self.finished.emit(results)


class LoginTab(QWidget):
    """Login tab."""

    users_logged_in = pyqtSignal(list)

    def __init__(self, settings: AppSettings, parent=None):
        """Initialize login tab."""
        super().__init__(parent)
        self.settings = settings
        self.user_manager = None
        self.result_handler = ResultHandler(settings.results_directory)
        self.resource_monitor = ResourceMonitor()
        self.config_manager = ConfigManager()
        self.users = []
        self.last_loaded_file_path = None
        self.main_window = None
        self.init_ui()
        self.load_config()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Create vertical splitter for top and bottom sections
        main_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Top section widget (all configuration and buttons)
        top_section = QWidget()
        top_layout = QVBoxLayout()
        top_section.setLayout(top_layout)

        # Manual login group
        manual_login_group = QGroupBox("Manual Login")
        manual_login_layout = QVBoxLayout()

        # Phone field
        phone_layout = QHBoxLayout()
        phone_layout.addWidget(QLabel("Phone:"))
        self.manual_phone_edit = QLineEdit()
        self.manual_phone_edit.setPlaceholderText("Enter phone number")
        phone_layout.addWidget(self.manual_phone_edit)
        manual_login_layout.addLayout(phone_layout)

        # Password field
        password_layout = QHBoxLayout()
        password_layout.addWidget(QLabel("Password:"))
        self.manual_password_edit = QLineEdit()
        self.manual_password_edit.setPlaceholderText("Enter password")
        self.manual_password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        password_layout.addWidget(self.manual_password_edit)
        manual_login_layout.addLayout(password_layout)

        # Add button
        add_button_layout = QHBoxLayout()
        self.add_user_btn = QPushButton("Add User")
        self.add_user_btn.clicked.connect(self.add_manual_user)
        add_button_layout.addWidget(self.add_user_btn)
        add_button_layout.addStretch()
        manual_login_layout.addLayout(add_button_layout)

        manual_login_group.setLayout(manual_login_layout)
        top_layout.addWidget(manual_login_group)

        # Load users group
        load_group = QGroupBox("Load Users")
        load_layout = QVBoxLayout()

        button_layout = QHBoxLayout()
        self.load_btn = QPushButton("Load Users from JSON")
        self.load_btn.clicked.connect(self.load_users)
        button_layout.addWidget(self.load_btn)
        button_layout.addStretch()
        load_layout.addLayout(button_layout)

        load_group.setLayout(load_layout)
        top_layout.addWidget(load_group)

        # Login endpoint
        endpoint_group = QGroupBox("Login Configuration")
        endpoint_layout = QVBoxLayout()
        
        endpoint_row = QHBoxLayout()
        endpoint_row.addWidget(QLabel("Login Endpoint:"))
        self.login_endpoint_edit = QLineEdit(self.settings.login_endpoint)
        self.login_endpoint_edit.setPlaceholderText("/user/login")
        endpoint_row.addWidget(self.login_endpoint_edit)
        endpoint_layout.addLayout(endpoint_row)
        
        endpoint_group.setLayout(endpoint_layout)
        top_layout.addWidget(endpoint_group)

        # Headers configuration
        headers_group = QGroupBox("Request Headers")
        headers_layout = QVBoxLayout()
        self.headers_editor = HeadersEditor()
        self.headers_editor.setMaximumHeight(250)
        headers_layout.addWidget(self.headers_editor)
        headers_group.setLayout(headers_layout)
        top_layout.addWidget(headers_group)

        # User selection
        selection_group = QGroupBox("Select Users to Login")
        selection_layout = QVBoxLayout()

        select_all_layout = QHBoxLayout()
        self.select_all_checkbox = QCheckBox("Select All")
        self.select_all_checkbox.stateChanged.connect(self.on_select_all_changed)
        select_all_layout.addWidget(self.select_all_checkbox)
        select_all_layout.addStretch()
        selection_layout.addLayout(select_all_layout)

        self.user_list = QListWidget()
        selection_layout.addWidget(self.user_list)

        selection_group.setLayout(selection_layout)
        top_layout.addWidget(selection_group)

        # Buttons
        button_layout = QHBoxLayout()
        self.login_btn = QPushButton("Login Selected Users")
        self.login_btn.clicked.connect(self.login_users)
        self.login_btn.setEnabled(False)
        self.export_btn = QPushButton("Export Login Results")
        self.export_btn.clicked.connect(self.export_results)
        self.export_btn.setEnabled(False)
        button_layout.addWidget(self.login_btn)
        button_layout.addWidget(self.export_btn)
        top_layout.addLayout(button_layout)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        top_layout.addWidget(self.progress_bar)
        
        # Add top section to splitter
        main_splitter.addWidget(top_section)
        
        # Bottom section widget (Status)
        bottom_section = QWidget()
        bottom_layout = QVBoxLayout()
        bottom_section.setLayout(bottom_layout)
        
        # Status log
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout()
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        status_layout.addWidget(self.status_text)
        status_group.setLayout(status_layout)
        bottom_layout.addWidget(status_group)
        
        # Add bottom section to splitter
        main_splitter.addWidget(bottom_section)
        
        # Set stretch factors (top section gets 3x, bottom gets 1x)
        main_splitter.setStretchFactor(0, 3)
        main_splitter.setStretchFactor(1, 1)
        
        # Add main splitter to main layout
        layout.addWidget(main_splitter)

    def load_users(self):
        """Load users from JSON file."""
        # Use last loaded path if available
        initial_dir = ""
        if self.last_loaded_file_path:
            from pathlib import Path
            initial_dir = str(Path(self.last_loaded_file_path).parent)
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Users", initial_dir, "JSON Files (*.json)"
        )

        if file_path:
            self.load_users_from_file(file_path)

    def add_users(self, users: list[User]):
        """Add users to the list."""
        self.users.extend(users)
        self.update_user_list()

    def add_manual_user(self):
        """Add user manually from input fields."""
        # Get phone and password
        phone_text = self.manual_phone_edit.text().strip()
        password_text = self.manual_password_edit.text().strip()

        # Validate phone
        if not phone_text:
            QMessageBox.warning(self, "Validation Error", "Phone number is required.")
            return

        try:
            phone = int(phone_text)
        except ValueError:
            QMessageBox.warning(self, "Validation Error", "Phone number must be numeric.")
            return

        # Validate password
        if not password_text:
            QMessageBox.warning(self, "Validation Error", "Password is required.")
            return

        # Sample names for random generation (same as user_creation_tab)
        first_names = ["Dara", "Sok", "Srey", "Chan", "Pisey", "Ratha", "Sopheap", "Sokha", "Sokun", "Sokheng"]
        last_names = ["Sok", "Chan", "Srey", "Dara", "Pisey", "Ratha", "Sopheap", "Sokha", "Sokun", "Sokheng"]

        # Create new user
        user = User()
        user.phone = phone
        user.password = password_text

        # Auto-generate other fields
        user.first_name = random.choice(first_names)
        user.last_name = random.choice(last_names)
        user.device_id = "SWAGGER001"
        user.device_name = "SWAGGER"
        user.device_os = "SWAGGER"
        user.player_id = "TEST"
        user.app_version = "4.0.0"
        user.gender = random.choice(["M", "F"])

        # Insert at first index (index 0)
        self.users.insert(0, user)

        # Update user list
        self.update_user_list()

        # Clear input fields
        self.manual_phone_edit.clear()
        self.manual_password_edit.clear()

        # Show status message
        self.status_text.append(f"✅ Added user manually - Phone: {phone} | Name: {user.first_name} {user.last_name}")

        # Enable login button if it was disabled
        self.login_btn.setEnabled(len(self.users) > 0)

    def update_user_list(self):
        """Update user list widget."""
        self.user_list.clear()
        for user in self.users:
            phone = user.phone or "N/A"
            name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
            logged_in = "✓" if user.is_logged_in() else "✗"
            item_text = f"{logged_in} Phone: {phone} | Name: {name}"
            
            # Create checkable item
            item = QListWidgetItem(item_text)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            self.user_list.addItem(item)

        self.login_btn.setEnabled(len(self.users) > 0)

    def on_select_all_changed(self, state):
        """Handle select all checkbox."""
        # Convert int state to Qt.CheckState enum
        check_state = Qt.CheckState.Checked if state == Qt.CheckState.Checked.value else Qt.CheckState.Unchecked
        for i in range(self.user_list.count()):
            item = self.user_list.item(i)
            item.setCheckState(check_state)

    def get_selected_users(self) -> list[User]:
        """Get selected users."""
        selected = []
        for i in range(self.user_list.count()):
            item = self.user_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                selected.append(self.users[i])
        return selected

    def login_users(self):
        """Login selected users."""
        selected_users = self.get_selected_users()
        if not selected_users:
            QMessageBox.warning(self, "No Selection", "Please select users to login.")
            return

        # Check resources
        thread_pool_size = self.settings.default_thread_pool_size
        is_safe, warning = self.resource_monitor.check_thread_pool_size(thread_pool_size)

        if warning and warning.level == "critical":
            dialog = ResourceWarningDialog([warning], self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

        # Get headers from editor
        headers = self.headers_editor.get_headers()
        
        # Merge with global headers from config panel
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            global_headers = self.main_window.config_panel.get_global_headers()
            headers = {**global_headers, **headers}  # Global headers first, then tab-specific
        
        # Save config before login
        self.save_config()

        # Get login endpoint from UI
        login_endpoint = self.login_endpoint_edit.text().strip() or self.settings.login_endpoint

        # Initialize user manager
        self.user_manager = UserManager(
            self.settings.base_url,
            self.settings.register_endpoint,  # Register endpoint not used in login
            login_endpoint,
            headers=headers,
        )
        
        # Validate existing tokens and filter users
        users_to_login = []
        users_with_valid_token = []
        users_cannot_login = []
        
        # Store these for use in on_finished
        self._users_with_valid_token = []
        self._users_cannot_login = []
        
        self.status_text.append(f"\n🔍 Validating existing tokens...")
        self.status_text.append(f"{'='*60}")
        
        for user in selected_users:
            token = user.get_token()
            if token:
                # User has token, validate it
                is_valid, error_msg, error_code = self.user_manager.validate_token(user)
                
                phone = user.phone or "N/A"
                name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
                
                if is_valid:
                    # Token is valid, no need to login
                    users_with_valid_token.append(user)
                    self._users_with_valid_token.append(user)
                    self.status_text.append(f"✅ Token valid - Phone: {phone} | Name: {name} (skipping login)")
                elif error_code == 4005:
                    # Session expired, remove token so user can login again
                    user.clear_token()
                    users_to_login.append(user)
                    self.status_text.append(f"⚠️ Session expired (4005) - Phone: {phone} | Name: {name} (token removed, will login)")
                elif error_code == 4004:
                    # Cannot login, needs admin
                    users_cannot_login.append(user)
                    self._users_cannot_login.append(user)
                    self.status_text.append(f"❌ Cannot login (4004) - Phone: {phone} | Name: {name} (needs admin)")
                elif error_code in [4108, 4109]:
                    # Invalid token
                    user.clear_token()
                    users_to_login.append(user)
                    self.status_text.append(f"⚠️ Invalid token ({error_code}) - Phone: {phone} | Name: {name} (token removed, will login)")
                else:
                    # Other error, try to login anyway
                    user.clear_token()
                    users_to_login.append(user)
                    self.status_text.append(f"⚠️ Token validation failed ({error_code or 'unknown'}) - Phone: {phone} | Name: {name} (will try login)")
            else:
                # No token, need to login
                users_to_login.append(user)
        
        self.status_text.append(f"{'='*60}")
        self.status_text.append(f"📊 Summary:")
        self.status_text.append(f"  ✅ Valid tokens (skipped): {len(users_with_valid_token)}")
        self.status_text.append(f"  🔄 Need login: {len(users_to_login)}")
        self.status_text.append(f"  ❌ Cannot login (4004): {len(users_cannot_login)}")
        
        if users_cannot_login:
            self.status_text.append(f"\n⚠️ Users that cannot login (need admin):")
            for user in users_cannot_login:
                phone = user.phone or "N/A"
                name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
                self.status_text.append(f"  • Phone: {phone} | Name: {name}")
        
        # If no users need login, just update the list and emit signal
        if not users_to_login:
            if users_with_valid_token:
                self.status_text.append(f"\n✅ All selected users have valid tokens. No login needed.")
            self.update_user_list()
            # Emit signal with users that have valid tokens
            if users_with_valid_token:
                self.users_logged_in.emit(users_with_valid_token)
                self.status_text.append(f"✅ Sent {len(users_with_valid_token)} users with valid tokens to API Testing tab")
            return
        
        # Login users that need it
        self.status_text.append(f"\n🔄 Logging in {len(users_to_login)} users...")

        # Start worker thread (only for users that need login)
        self.worker = LoginWorker(self.user_manager, users_to_login, thread_pool_size)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)

        self.login_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(len(users_to_login))
        self.progress_bar.setValue(0)
        self.status_text.clear()

        self.worker.start()

    def on_progress(self, completed: int, total: int, message: str):
        """Handle progress update."""
        self.progress_bar.setValue(completed)
        self.status_text.append(message)

    def on_finished(self, results: list):
        """Handle completion."""
        self.login_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        # Check if stopped
        stop_signal = StopSignal()
        if stop_signal.is_stopped():
            self.status_text.append(f"\n⚠️ Operation stopped by user")
            stop_signal.reset()
            # Reset stop button in config panel
            if self.main_window and hasattr(self.main_window, 'config_panel'):
                self.main_window.config_panel.reset_stop_button()

        # Get users_with_valid_token from the login_users method context
        # We need to access the variables from the login_users method
        # For now, we'll process the results and combine with any users that had valid tokens
        
        # Process results with detailed logging
        successful_users = []
        failed_users = []
        
        self.status_text.append(f"\n{'='*60}")
        self.status_text.append("📊 LOGIN RESULTS:")
        self.status_text.append(f"{'='*60}")
        
        # Update users with login results
        for user, success, error in results:
            phone = user.phone or "N/A"
            name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
            
            if success:
                # Find and update user in list
                for i, u in enumerate(self.users):
                    if u.phone == user.phone:
                        self.users[i] = user
                        break
                successful_users.append(user)
                user_id = user._id or "N/A"
                token = user.get_token()
                token_status = "✓" if token else "✗"
                self.status_text.append(
                    f"✅ SUCCESS - Phone: {phone} | Name: {name} | ID: {user_id} | Token: {token_status}"
                )
            else:
                failed_users.append((user, error))
                error_msg = error or "Unknown error"
                self.status_text.append(
                    f"❌ FAILED - Phone: {phone} | Name: {name} | Error: {error_msg}"
                )
        
        self.status_text.append(f"{'='*60}")
        self.status_text.append(f"📈 SUMMARY:")
        self.status_text.append(f"  ✅ Successful: {len(successful_users)}/{len(results)}")
        self.status_text.append(f"  ❌ Failed: {len(failed_users)}/{len(results)}")
        
        if failed_users:
            self.status_text.append(f"\n❌ FAILED USERS DETAILS:")
            for user, error in failed_users:
                phone = user.phone or "N/A"
                name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
                error_msg = error or "Unknown error"
                self.status_text.append(f"  • Phone: {phone} | Name: {name}")
                self.status_text.append(f"    Error: {error_msg}")

        self.update_user_list()
        self.export_btn.setEnabled(len(successful_users) > 0)

        if self.user_manager:
            self.user_manager.close()

        # Combine users with valid tokens and successfully logged in users
        all_logged_in_users = getattr(self, '_users_with_valid_token', []) + successful_users
        
        # Emit signal with all logged-in users
        if all_logged_in_users:
            self.users_logged_in.emit(all_logged_in_users)
            self.status_text.append(f"✅ Sent {len(all_logged_in_users)} logged-in users to API Testing tab")
        
        # Clear temporary storage
        if hasattr(self, '_users_with_valid_token'):
            delattr(self, '_users_with_valid_token')
        if hasattr(self, '_users_cannot_login'):
            delattr(self, '_users_cannot_login')
        
        # Save config after successful login
        self.save_config()

    def load_users_from_file(self, file_path: str):
        """Load users from a specific file path."""
        from pathlib import Path
        
        # Check if file exists
        if not Path(file_path).exists():
            QMessageBox.warning(self, "File Not Found", f"The file does not exist:\n{file_path}")
            # Clear the saved path if file doesn't exist
            self.last_loaded_file_path = None
            self.save_config()
            return
        
        self.last_loaded_file_path = file_path
        self.save_config()  # Save config with new file path
        try:
            user_dicts = self.result_handler.load_users(file_path)
            self.users = [User.from_dict(u) for u in user_dicts]
            self.update_user_list()
            self.status_text.append(f"✅ Loaded {len(self.users)} users from {file_path}")
            
            # Emit signal with logged-in users (those with valid tokens)
            logged_in_users = [u for u in self.users if u.is_logged_in()]
            if logged_in_users:
                self.users_logged_in.emit(logged_in_users)
                self.status_text.append(f"✅ Found {len(logged_in_users)} users with valid tokens - sent to API Testing tab")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load users: {str(e)}")
            # Clear the saved path if loading failed
            self.last_loaded_file_path = None
            self.save_config()

    def auto_load_last_file(self):
        """Automatically load the last selected file if it exists."""
        if not self.last_loaded_file_path:
            return
        
        from pathlib import Path
        
        # Check if file exists
        if Path(self.last_loaded_file_path).exists():
            try:
                # Load users without showing dialog
                user_dicts = self.result_handler.load_users(self.last_loaded_file_path)
                self.users = [User.from_dict(u) for u in user_dicts]
                self.update_user_list()
                self.status_text.append(f"✅ Auto-loaded {len(self.users)} users from {self.last_loaded_file_path}")
                
                # Emit signal with logged-in users (those with valid tokens)
                logged_in_users = [u for u in self.users if u.is_logged_in()]
                if logged_in_users:
                    self.users_logged_in.emit(logged_in_users)
                    self.status_text.append(f"✅ Found {len(logged_in_users)} users with valid tokens - sent to API Testing tab")
            except Exception as e:
                # Silently fail on auto-load (file might be corrupted)
                # Clear the saved path
                self.last_loaded_file_path = None
                self.save_config()
        else:
            # File doesn't exist, clear the saved path
            self.last_loaded_file_path = None
            self.save_config()

    def export_results(self):
        """Export login results to JSON."""
        logged_in_users = [u for u in self.users if u.is_logged_in()]
        if not logged_in_users:
            QMessageBox.warning(self, "No Users", "No logged-in users to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Login Results", "login_results.json", "JSON Files (*.json)"
        )

        if file_path:
            user_dicts = [user.to_dict() for user in logged_in_users]
            self.result_handler.save_users(user_dicts, file_path)
            QMessageBox.information(
                self, "Export Complete", f"Exported {len(logged_in_users)} logged-in users to {file_path}"
            )

    def save_config(self):
        """Save login configuration."""
        config = {
            "login_endpoint": self.login_endpoint_edit.text(),
            "headers": self.headers_editor.get_headers(),
            "last_loaded_file_path": self.last_loaded_file_path,
        }
        self.config_manager.save_login_config(config)

    def load_config(self):
        """Load login configuration."""
        config = self.config_manager.load_login_config()
        if config:
            if "login_endpoint" in config:
                self.login_endpoint_edit.setText(config["login_endpoint"])
            if "headers" in config:
                self.headers_editor.set_headers(config["headers"])
            if "last_loaded_file_path" in config:
                self.last_loaded_file_path = config["last_loaded_file_path"]
                # Auto-load the file if it still exists
                self.auto_load_last_file()

    def update_settings(self, settings: AppSettings):
        """Update settings."""
        self.settings = settings
        # Update endpoint field if it's empty or matches the old default
        current_text = self.login_endpoint_edit.text()
        if not current_text or current_text == "/user/login":
            self.login_endpoint_edit.setText(settings.login_endpoint)
        if self.user_manager:
            self.user_manager.close()
        self.user_manager = None

