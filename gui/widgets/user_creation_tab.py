"""User creation tab widget."""

import json
import random
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QComboBox,
    QPushButton,
    QProgressBar,
    QTextEdit,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QDialog,
    QCheckBox,
    QSplitter,
)
from PyQt6.QtCore import pyqtSignal, QThread, Qt

import sys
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


class UserCreationWorker(QThread):
    """Worker thread for user creation."""

    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(list)

    def __init__(self, user_manager: UserManager, users: list[User], max_workers: int):
        """Initialize worker."""
        super().__init__()
        self.user_manager = user_manager
        self.users = users
        self.max_workers = max_workers

    def run(self):
        """Run user creation."""
        results = self.user_manager.create_users_concurrent(
            self.users,
            max_workers=self.max_workers,
            progress_callback=self.progress.emit,
        )
        self.finished.emit(results)


class UserCreationTab(QWidget):
    """User creation tab."""

    users_created = pyqtSignal(list)

    def __init__(self, settings: AppSettings, parent=None):
        """Initialize user creation tab."""
        super().__init__(parent)
        self.settings = settings
        self.user_manager = None
        self.result_handler = ResultHandler(settings.results_directory)
        self.resource_monitor = ResourceMonitor()
        self.config_manager = ConfigManager()
        self.created_users = []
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

        # Configuration group
        config_group = QGroupBox("User Creation Configuration")
        config_layout = QVBoxLayout()

        # Register endpoint
        endpoint_layout = QHBoxLayout()
        endpoint_layout.addWidget(QLabel("Register Endpoint:"))
        self.register_endpoint_edit = QLineEdit(self.settings.register_endpoint)
        self.register_endpoint_edit.setPlaceholderText("/user/register")
        endpoint_layout.addWidget(self.register_endpoint_edit)
        config_layout.addLayout(endpoint_layout)

        # Number of users
        num_layout = QHBoxLayout()
        num_layout.addWidget(QLabel("Number of Users:"))
        self.num_users_spin = QSpinBox()
        self.num_users_spin.setMinimum(1)
        self.num_users_spin.setMaximum(10000)
        self.num_users_spin.setValue(10)
        num_layout.addWidget(self.num_users_spin)
        num_layout.addStretch()
        config_layout.addLayout(num_layout)

        # Base phone number
        phone_layout = QVBoxLayout()
        phone_row = QHBoxLayout()
        phone_row.addWidget(QLabel("Phone Prefix:"))
        self.base_phone_edit = QLineEdit("14123")
        self.base_phone_edit.setPlaceholderText("e.g., 14123 (prefix)")
        phone_row.addWidget(self.base_phone_edit)
        config_layout.addLayout(phone_row)
        
        phone_options = QHBoxLayout()
        self.phone_random_check = QCheckBox("Random last digits")
        self.phone_random_check.setChecked(True)
        self.phone_sequential_check = QCheckBox("Sequential increment")
        self.phone_random_check.toggled.connect(lambda checked: self.phone_sequential_check.setChecked(not checked) if checked else None)
        self.phone_sequential_check.toggled.connect(lambda checked: self.phone_random_check.setChecked(not checked) if checked else None)
        phone_options.addWidget(self.phone_random_check)
        phone_options.addWidget(self.phone_sequential_check)
        phone_options.addStretch()
        config_layout.addLayout(phone_options)

        # Password pattern
        password_layout = QHBoxLayout()
        password_layout.addWidget(QLabel("Password Pattern:"))
        self.password_edit = QLineEdit("password123")
        password_layout.addWidget(self.password_edit)
        config_layout.addLayout(password_layout)

        # First name pattern
        first_name_layout = QVBoxLayout()
        first_name_row = QHBoxLayout()
        first_name_row.addWidget(QLabel("First Name Pattern:"))
        self.first_name_edit = QLineEdit("Dara")
        self.first_name_edit.setPlaceholderText("e.g., Dara (will append number)")
        first_name_row.addWidget(self.first_name_edit)
        first_name_layout.addLayout(first_name_row)
        
        first_name_options = QHBoxLayout()
        self.first_name_random_check = QCheckBox("Use random names")
        first_name_options.addWidget(self.first_name_random_check)
        first_name_options.addStretch()
        first_name_layout.addLayout(first_name_options)
        config_layout.addLayout(first_name_layout)

        # Last name pattern
        last_name_layout = QVBoxLayout()
        last_name_row = QHBoxLayout()
        last_name_row.addWidget(QLabel("Last Name Pattern:"))
        self.last_name_edit = QLineEdit("Sok")
        self.last_name_edit.setPlaceholderText("e.g., Sok (will append number)")
        last_name_row.addWidget(self.last_name_edit)
        last_name_layout.addLayout(last_name_row)
        
        last_name_options = QHBoxLayout()
        self.last_name_random_check = QCheckBox("Use random names")
        last_name_options.addWidget(self.last_name_random_check)
        last_name_options.addStretch()
        last_name_layout.addLayout(last_name_options)
        config_layout.addLayout(last_name_layout)

        # Gender
        gender_layout = QHBoxLayout()
        gender_layout.addWidget(QLabel("Gender:"))
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["M", "F"])
        gender_layout.addWidget(self.gender_combo)
        config_layout.addLayout(gender_layout)

        # Device info
        device_layout = QHBoxLayout()
        device_layout.addWidget(QLabel("Device ID:"))
        self.device_id_edit = QLineEdit("SWAGGER001")
        device_layout.addWidget(self.device_id_edit)
        config_layout.addLayout(device_layout)

        device_name_layout = QHBoxLayout()
        device_name_layout.addWidget(QLabel("Device Name:"))
        self.device_name_edit = QLineEdit("SWAGGER")
        device_name_layout.addWidget(self.device_name_edit)
        config_layout.addLayout(device_name_layout)

        device_os_layout = QHBoxLayout()
        device_os_layout.addWidget(QLabel("Device OS:"))
        self.device_os_edit = QLineEdit("SWAGGER")
        device_os_layout.addWidget(self.device_os_edit)
        config_layout.addLayout(device_os_layout)

        # Headers editor
        headers_label = QLabel("Request Headers:")
        config_layout.addWidget(headers_label)
        self.headers_editor = HeadersEditor()
        self.headers_editor.setMaximumHeight(250)
        config_layout.addWidget(self.headers_editor)

        config_group.setLayout(config_layout)
        top_layout.addWidget(config_group)

        # Buttons
        button_layout = QHBoxLayout()
        self.create_btn = QPushButton("Create Users")
        self.create_btn.clicked.connect(self.create_users)
        self.export_btn = QPushButton("Export Users")
        self.export_btn.clicked.connect(self.export_users)
        self.export_btn.setEnabled(False)
        button_layout.addWidget(self.create_btn)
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

    def create_users(self):
        """Create users."""
        # Check resources
        thread_pool_size = self.settings.default_thread_pool_size
        is_safe, warning = self.resource_monitor.check_thread_pool_size(thread_pool_size)

        if warning and warning.level == "critical":
            dialog = ResourceWarningDialog([warning], self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

        # Generate users
        num_users = self.num_users_spin.value()
        phone_prefix = self.base_phone_edit.text().strip() or "14123"
        
        # Sample names for random generation
        first_names = ["Dara", "Sok", "Srey", "Chan", "Pisey", "Ratha", "Sopheap", "Sokha", "Sokun", "Sokheng"]
        last_names = ["Sok", "Chan", "Srey", "Dara", "Pisey", "Ratha", "Sopheap", "Sokha", "Sokun", "Sokheng"]

        users = []
        used_phones = set()  # Track used phone numbers for random generation
        
        for i in range(num_users):
            user = User()
            
            # Generate phone number
            if self.phone_random_check.isChecked():
                # Random last digits (3-4 digits)
                max_attempts = 100
                for _ in range(max_attempts):
                    random_suffix = random.randint(100, 9999)
                    phone = int(f"{phone_prefix}{random_suffix}")
                    if phone not in used_phones:
                        used_phones.add(phone)
                        user.phone = phone
                        break
                else:
                    # Fallback to sequential if all random attempts fail
                    user.phone = int(f"{phone_prefix}{1000 + i}")
            else:
                # Sequential increment
                user.phone = int(f"{phone_prefix}{1000 + i}")
            
            user.password = self.password_edit.text()
            
            # Generate first name
            if self.first_name_random_check.isChecked():
                user.first_name = random.choice(first_names)
            else:
                user.first_name = f"{self.first_name_edit.text()}{i+1}"
            
            # Generate last name
            if self.last_name_random_check.isChecked():
                user.last_name = random.choice(last_names)
            else:
                user.last_name = f"{self.last_name_edit.text()}{i+1}"
            
            user.gender = self.gender_combo.currentText()
            user.device_id = f"{self.device_id_edit.text()}{i+1}"
            user.device_name = self.device_name_edit.text()
            user.device_os = self.device_os_edit.text()
            user.player_id = "TEST"
            user.app_version = "4.0.0"
            users.append(user)

        # Get headers from editor
        headers = self.headers_editor.get_headers()
        
        # Merge with global headers from config panel
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            global_headers = self.main_window.config_panel.get_global_headers()
            headers = {**global_headers, **headers}  # Global headers first, then tab-specific
        
        # Save config before creating users
        self.save_config()

        # Get register endpoint from UI
        register_endpoint = self.register_endpoint_edit.text().strip() or self.settings.register_endpoint

        # Initialize user manager
        self.user_manager = UserManager(
            self.settings.base_url,
            register_endpoint,
            self.settings.login_endpoint,  # Login endpoint not used in user creation
            headers=headers,
        )

        # Start worker thread
        self.worker = UserCreationWorker(self.user_manager, users, thread_pool_size)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)

        self.create_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setMaximum(num_users)
        self.progress_bar.setValue(0)
        self.status_text.clear()

        self.worker.start()

    def on_progress(self, completed: int, total: int, message: str):
        """Handle progress update."""
        self.progress_bar.setValue(completed)
        self.status_text.append(message)

    def on_finished(self, results: list):
        """Handle completion."""
        self.create_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        # Check if stopped
        stop_signal = StopSignal()
        if stop_signal.is_stopped():
            self.status_text.append(f"\n⚠️ Operation stopped by user")
            stop_signal.reset()
            # Reset stop button in config panel
            if self.main_window and hasattr(self.main_window, 'config_panel'):
                self.main_window.config_panel.reset_stop_button()

        # Process results with detailed logging
        successful_users = []
        failed_users = []
        
        self.status_text.append(f"\n{'='*60}")
        self.status_text.append("📊 DETAILED RESULTS:")
        self.status_text.append(f"{'='*60}")
        
        for user, success, error in results:
            phone = user.phone or "N/A"
            name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
            user_id = user._id or "N/A"
            
            if success:
                successful_users.append(user)
                self.status_text.append(
                    f"✅ SUCCESS - Phone: {phone} | Name: {name} | ID: {user_id}"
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

        self.created_users = successful_users
        self.export_btn.setEnabled(len(successful_users) > 0)

        if self.user_manager:
            self.user_manager.close()

        # Emit signal
        self.users_created.emit(successful_users)

    def export_users(self):
        """Export created users to JSON."""
        if not self.created_users:
            QMessageBox.warning(self, "No Users", "No users to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Export Users", "users.json", "JSON Files (*.json)"
        )

        if file_path:
            user_dicts = [user.to_dict() for user in self.created_users]
            self.result_handler.save_users(user_dicts, file_path)
            QMessageBox.information(self, "Export Complete", f"Exported {len(self.created_users)} users to {file_path}")

    def save_config(self):
        """Save user creation configuration."""
        config = {
            "register_endpoint": self.register_endpoint_edit.text(),
            "num_users": self.num_users_spin.value(),
            "phone_prefix": self.base_phone_edit.text(),
            "phone_random": self.phone_random_check.isChecked(),
            "phone_sequential": self.phone_sequential_check.isChecked(),
            "password_pattern": self.password_edit.text(),
            "first_name_pattern": self.first_name_edit.text(),
            "first_name_random": self.first_name_random_check.isChecked(),
            "last_name_pattern": self.last_name_edit.text(),
            "last_name_random": self.last_name_random_check.isChecked(),
            "gender": self.gender_combo.currentText(),
            "device_id": self.device_id_edit.text(),
            "device_name": self.device_name_edit.text(),
            "device_os": self.device_os_edit.text(),
            "headers": self.headers_editor.get_headers(),
        }
        self.config_manager.save_user_creation_config(config)

    def load_config(self):
        """Load user creation configuration."""
        config = self.config_manager.load_user_creation_config()
        if config:
            if "register_endpoint" in config:
                self.register_endpoint_edit.setText(config["register_endpoint"])
            if "num_users" in config:
                self.num_users_spin.setValue(config["num_users"])
            if "phone_prefix" in config:
                self.base_phone_edit.setText(config["phone_prefix"])
            if "phone_random" in config:
                self.phone_random_check.setChecked(config["phone_random"])
            if "phone_sequential" in config:
                self.phone_sequential_check.setChecked(config["phone_sequential"])
            if "password_pattern" in config:
                self.password_edit.setText(config["password_pattern"])
            if "first_name_pattern" in config:
                self.first_name_edit.setText(config["first_name_pattern"])
            if "first_name_random" in config:
                self.first_name_random_check.setChecked(config["first_name_random"])
            if "last_name_pattern" in config:
                self.last_name_edit.setText(config["last_name_pattern"])
            if "last_name_random" in config:
                self.last_name_random_check.setChecked(config["last_name_random"])
            if "gender" in config:
                index = self.gender_combo.findText(config["gender"])
                if index >= 0:
                    self.gender_combo.setCurrentIndex(index)
            if "device_id" in config:
                self.device_id_edit.setText(config["device_id"])
            if "device_name" in config:
                self.device_name_edit.setText(config["device_name"])
            if "device_os" in config:
                self.device_os_edit.setText(config["device_os"])
            if "headers" in config:
                self.headers_editor.set_headers(config["headers"])

    def update_settings(self, settings: AppSettings):
        """Update settings."""
        self.settings = settings
        # Update endpoint field if it's empty or matches the old default
        current_text = self.register_endpoint_edit.text()
        if not current_text or current_text == "/user/register":
            self.register_endpoint_edit.setText(settings.register_endpoint)
        if self.user_manager:
            self.user_manager.close()
        self.user_manager = None

