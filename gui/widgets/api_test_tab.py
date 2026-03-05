"""API testing tab widget."""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QProgressBar,
    QTextEdit,
    QGroupBox,
    QListWidget,
    QListWidgetItem,
    QCheckBox,
    QMessageBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QDialog,
    QSplitter,
)
from PyQt6.QtCore import pyqtSignal, QThread, Qt

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import AppSettings
from models.user import User
from models.endpoint import Endpoint, HttpMethod, RequestType
from core.test_runner import TestRunner
from core.result_handler import ResultHandler, ExportFormat
from core.stop_signal import StopSignal
from gui.dialogs.resource_warning import ResourceWarningDialog
from gui.widgets.headers_editor import HeadersEditor
from gui.widgets.params_editor import ParamsEditor
from gui.widgets.body_editor import BodyEditor, BodyType
from gui.widgets.console_logs import ConsoleLogs
from gui.widgets.user_selection_sidebar import UserSelectionSidebar
from gui.widgets.advanced_testing_window import AdvancedTestingWindow
from utils.resource_monitor import ResourceMonitor
from utils.config_manager import ConfigManager


class ApiTestWorker(QThread):
    """Worker thread for API testing."""

    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(list)

    def __init__(self, test_runner: TestRunner, endpoint: Endpoint, users: list[User], max_workers: int):
        """Initialize worker."""
        super().__init__()
        self.test_runner = test_runner
        self.endpoint = endpoint
        self.users = users
        self.max_workers = max_workers

    def run(self):
        """Run tests."""
        results = self.test_runner.run_tests_concurrent(
            self.endpoint,
            self.users,
            max_workers=self.max_workers,
            progress_callback=self.progress.emit,
        )
        self.finished.emit(results)


class ApiTestAdvancedWorker(QThread):
    """Worker thread for advanced API testing."""

    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(list)

    def __init__(
        self,
        test_runner: TestRunner,
        endpoint: Endpoint,
        users: list[User],
        body_variations: list,
        call_count: int,
        call_mode: str,
        delay_between_bodies_ms: int,
        delay_between_calls_ms: int,
        max_workers: int,
        distribution_mode: str = "all_per_user",
        custom_body_amount: int = 1,
        randomize_bodies: bool = False,
    ):
        """Initialize advanced worker."""
        super().__init__()
        self.test_runner = test_runner
        self.endpoint = endpoint
        self.users = users
        self.body_variations = body_variations
        self.call_count = call_count
        self.call_mode = call_mode
        self.delay_between_bodies_ms = delay_between_bodies_ms
        self.delay_between_calls_ms = delay_between_calls_ms
        self.max_workers = max_workers
        self.distribution_mode = distribution_mode
        self.custom_body_amount = custom_body_amount
        self.randomize_bodies = randomize_bodies

    def run(self):
        """Run advanced tests."""
        results = self.test_runner.run_advanced_tests_concurrent(
            self.endpoint,
            self.users,
            self.body_variations,
            self.call_count,
            self.call_mode,
            self.delay_between_bodies_ms,
            self.delay_between_calls_ms,
            max_workers=self.max_workers,
            progress_callback=self.progress.emit,
            distribution_mode=self.distribution_mode,
            custom_body_amount=self.custom_body_amount,
            randomize_bodies=self.randomize_bodies,
        )
        self.finished.emit(results)


class ApiTestTab(QWidget):
    """API testing tab."""

    tests_completed = pyqtSignal(list)

    def __init__(self, settings: AppSettings, parent=None):
        """Initialize API test tab."""
        super().__init__(parent)
        self.settings = settings
        self.test_runner = None  # Will be initialized with env vars when needed
        self.main_window = None
        self.result_handler = ResultHandler(settings.results_directory)
        self.resource_monitor = ResourceMonitor()
        self.config_manager = ConfigManager()
        self.users = []
        self.main_window = None
        self.is_dark_mode = self._detect_dark_mode()
        self.init_ui()
        self.load_config()
    
    def _detect_dark_mode(self) -> bool:
        """Detect if system is in dark mode."""
        try:
            from PyQt6.QtWidgets import QApplication
            from PyQt6.QtGui import QPalette
            app = QApplication.instance()
            if app:
                palette = app.palette()
                bg_color = palette.color(QPalette.ColorRole.Window)
                # Check if background is dark (brightness < 128)
                return bg_color.lightness() < 128
        except:
            pass
        return False

    def init_ui(self):
        """Initialize UI."""
        layout = QHBoxLayout()
        self.setLayout(layout)

        # Create main splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left sidebar - User selection
        self.user_sidebar = UserSelectionSidebar()
        # Set main window reference and refresh callback
        self.user_sidebar.set_refresh_callback(self.refresh_users_from_login)
        splitter.addWidget(self.user_sidebar)
        splitter.setStretchFactor(0, 1)
        
        # Right main area - use vertical splitter for resizable sections
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        main_widget.setLayout(main_layout)
        
        # Create vertical splitter for top and bottom sections
        main_splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Top section widget (Endpoint Configuration + Request Tabs + Button)
        top_section = QWidget()
        top_layout = QVBoxLayout()
        top_section.setLayout(top_layout)

        # Endpoint configuration
        endpoint_group = QGroupBox("Endpoint Configuration")
        endpoint_layout = QVBoxLayout()

        # Method and path
        method_path_layout = QHBoxLayout()
        method_path_layout.addWidget(QLabel("Method:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
        self.method_combo.currentTextChanged.connect(self.save_config)
        method_path_layout.addWidget(self.method_combo)

        method_path_layout.addWidget(QLabel("Path:"))
        self.path_edit = QLineEdit("/social")
        self.path_edit.textChanged.connect(self.update_preview_url)
        self.path_edit.textChanged.connect(self.auto_detect_path_params)
        self.path_edit.textChanged.connect(self.save_config)
        method_path_layout.addWidget(self.path_edit)
        endpoint_layout.addLayout(method_path_layout)

        # Preview URL rows (unresolved and final)
        preview_container = QVBoxLayout()
        
        # Unresolved URL (original)
        unresolved_layout = QHBoxLayout()
        unresolved_layout.addWidget(QLabel("Full URL (Unresolved):"))
        self.preview_url_edit = QLineEdit()
        self.preview_url_edit.setReadOnly(True)
        self.preview_url_edit.setPlaceholderText("Full URL will appear here...")
        if self.is_dark_mode:
            unresolved_style = """
                QLineEdit {
                    background-color: #2d2d30;
                    border: 1px solid #3c3c3c;
                    padding: 4px;
                    font-family: monospace;
                    color: #cccccc;
                }
            """
        else:
            unresolved_style = """
                QLineEdit {
                    background-color: #f5f5f5;
                    border: 1px solid #ddd;
                    padding: 4px;
                    font-family: monospace;
                }
            """
        self.preview_url_edit.setStyleSheet(unresolved_style)
        unresolved_layout.addWidget(self.preview_url_edit)
        preview_container.addLayout(unresolved_layout)
        
        # Final URL (resolved and validated)
        final_layout = QHBoxLayout()
        final_layout.addWidget(QLabel("Final URL (Resolved & Validated):"))
        self.final_url_edit = QLineEdit()
        self.final_url_edit.setReadOnly(True)
        self.final_url_edit.setPlaceholderText("Final validated URL will appear here...")
        if self.is_dark_mode:
            final_style = """
                QLineEdit {
                    background-color: #1e4a1e;
                    border: 1px solid #2d6a2d;
                    padding: 4px;
                    font-family: monospace;
                    color: #90ee90;
                }
            """
        else:
            final_style = """
                QLineEdit {
                    background-color: #e8f5e9;
                    border: 1px solid #4caf50;
                    padding: 4px;
                    font-family: monospace;
                    color: #2e7d32;
                }
            """
        self.final_url_edit.setStyleSheet(final_style)
        final_layout.addWidget(self.final_url_edit)
        preview_container.addLayout(final_layout)
        
        endpoint_layout.addLayout(preview_container)

        endpoint_group.setLayout(endpoint_layout)
        top_layout.addWidget(endpoint_group)

        # Create tab widget for request configuration (Postman-like)
        self.request_tabs = QTabWidget()
        top_layout.addWidget(self.request_tabs)

        # Params tab
        params_tab = QWidget()
        params_layout = QVBoxLayout()
        params_tab.setLayout(params_layout)
        self.params_editor = ParamsEditor()
        params_layout.addWidget(self.params_editor)
        self.request_tabs.addTab(params_tab, "Params")
        
        # Connect params editor changes to update preview URL and save config
        if hasattr(self.params_editor, 'query_table'):
            self.params_editor.query_table.cellChanged.connect(self.update_preview_url)
            self.params_editor.query_table.cellChanged.connect(self.save_config)
        if hasattr(self.params_editor, 'url_table'):
            self.params_editor.url_table.cellChanged.connect(self.update_preview_url)
            self.params_editor.url_table.cellChanged.connect(self.save_config)

        # Headers tab
        headers_tab = QWidget()
        headers_layout = QVBoxLayout()
        headers_tab.setLayout(headers_layout)
        
        # Inherit setting info label (reactive to global headers changes)
        inherit_info_layout = QHBoxLayout()
        self.inherit_info_label = QLabel()
        self.inherit_info_label.setWordWrap(True)
        if self.is_dark_mode:
            inherit_info_style = """
                QLabel {
                    background-color: #1e3a5f;
                    border: 1px solid #2d4a6f;
                    border-radius: 4px;
                    padding: 8px;
                    color: #7cb3e8;
                    font-size: 11px;
                }
            """
        else:
            inherit_info_style = """
                QLabel {
                    background-color: #e7f3ff;
                    border: 1px solid #b3d9ff;
                    border-radius: 4px;
                    padding: 8px;
                    color: #0066cc;
                    font-size: 11px;
                }
            """
        self.inherit_info_label.setStyleSheet(inherit_info_style)
        inherit_info_layout.addWidget(self.inherit_info_label)
        headers_layout.addLayout(inherit_info_layout)
        
        # Update inherit info label with current global headers
        self.update_inherit_info_label()
        
        # Get global headers and pass to HeadersEditor
        global_headers = {}
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            global_headers = self.main_window.config_panel.get_global_headers()
        
        print(f"[ApiTestTab] Initializing HeadersEditor with {len(global_headers)} global headers")  # Debug
        if global_headers:
            print(f"[ApiTestTab] Global headers: {list(global_headers.keys())}")  # Debug
        
        self.headers_editor = HeadersEditor(global_headers=global_headers)
        headers_layout.addWidget(self.headers_editor)
        headers_tab_index = self.request_tabs.addTab(headers_tab, "Headers (0)")
        
        # Store reference for count updates
        self.headers_editor.tab_widget = self.request_tabs
        self.headers_editor.tab_index = headers_tab_index
        
        # Connect headers editor changes to save config
        if hasattr(self.headers_editor, 'headers_table'):
            self.headers_editor.headers_table.cellChanged.connect(self.save_config)

        # Body tab
        body_tab = QWidget()
        body_layout = QVBoxLayout()
        body_tab.setLayout(body_layout)
        self.body_editor = BodyEditor()
        body_layout.addWidget(self.body_editor)
        self.request_tabs.addTab(body_tab, "Body")

        # Advanced Testing Section - Checkbox and Button
        advanced_layout = QHBoxLayout()
        self.enable_advanced_checkbox = QCheckBox("Enable Advanced Testing")
        self.enable_advanced_checkbox.stateChanged.connect(self.on_advanced_enabled_changed)
        self.enable_advanced_checkbox.stateChanged.connect(self.save_config)
        advanced_layout.addWidget(self.enable_advanced_checkbox)
        
        self.open_advanced_config_btn = QPushButton("⚙️ Open Advanced Config...")
        self.open_advanced_config_btn.clicked.connect(self.open_advanced_config_window)
        self.open_advanced_config_btn.setEnabled(False)  # Disabled by default
        advanced_layout.addWidget(self.open_advanced_config_btn)
        advanced_layout.addStretch()
        top_layout.addLayout(advanced_layout)
        
        # Advanced testing window (created on demand)
        self.advanced_testing_window = None
        
        # Connect body editor changes to save config
        if hasattr(self.body_editor, 'body_type_combo'):
            self.body_editor.body_type_combo.currentTextChanged.connect(self.save_config)
        if hasattr(self.body_editor, 'raw_text_edit'):
            self.body_editor.raw_text_edit.textChanged.connect(self.save_config)
        if hasattr(self.body_editor, 'form_data_table'):
            self.body_editor.form_data_table.cellChanged.connect(self.save_config)
        if hasattr(self.body_editor, 'urlencoded_table'):
            self.body_editor.urlencoded_table.cellChanged.connect(self.save_config)
        if hasattr(self.body_editor, 'graphql_query_edit'):
            self.body_editor.graphql_query_edit.textChanged.connect(self.save_config)
        if hasattr(self.body_editor, 'graphql_vars_edit'):
            self.body_editor.graphql_vars_edit.textChanged.connect(self.save_config)

        # Buttons
        button_layout = QHBoxLayout()
        self.run_test_btn = QPushButton("Run Tests")
        self.run_test_btn.clicked.connect(self.run_tests)
        self.run_test_btn.setEnabled(False)
        button_layout.addWidget(self.run_test_btn)
        top_layout.addLayout(button_layout)

        # Progress
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        top_layout.addWidget(self.progress_bar)
        
        # Add top section to splitter
        main_splitter.addWidget(top_section)
        
        # Bottom section widget (Status and Console Logs)
        bottom_section = QWidget()
        bottom_layout = QVBoxLayout()
        bottom_section.setLayout(bottom_layout)

        # Create tab widget for Status and Console Logs
        logs_tabs = QTabWidget()
        
        # Status tab
        status_tab = QWidget()
        status_layout = QVBoxLayout()
        status_tab.setLayout(status_layout)
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        status_layout.addWidget(self.status_text)
        logs_tabs.addTab(status_tab, "Status")
        
        # Console Logs tab
        console_tab = QWidget()
        console_layout = QVBoxLayout()
        console_tab.setLayout(console_layout)
        self.console_logs = ConsoleLogs()
        console_layout.addWidget(self.console_logs)
        logs_tabs.addTab(console_tab, "Console Logs")
        
        bottom_layout.addWidget(logs_tabs)
        
        # Add bottom section to splitter
        main_splitter.addWidget(bottom_section)
        
        # Set stretch factors (top section gets 2x, bottom gets 1x)
        main_splitter.setStretchFactor(0, 2)
        main_splitter.setStretchFactor(1, 1)
        
        # Add main splitter to main layout
        main_layout.addWidget(main_splitter)
        
        # Add main widget to horizontal splitter (with sidebar)
        splitter.addWidget(main_widget)
        splitter.setStretchFactor(1, 3)
        
        # Set initial splitter sizes
        splitter.setSizes([300, 900])
        layout.addWidget(splitter)
        
        # Initialize preview URL
        self.update_preview_url()
        
        # Load advanced testing config state
        self.load_advanced_testing_config()

    def add_users(self, users: list[User]):
        """Add users to the list."""
        # Filter to only logged-in users
        logged_in_users = [u for u in users if u.is_logged_in()]
        self.users = logged_in_users
        # Pass directly to sidebar (sidebar will filter again, but that's okay for safety)
        self.user_sidebar.add_users(logged_in_users)
        # Update console with available users
        self.console_logs.set_available_users(logged_in_users)
        self.run_test_btn.setEnabled(len(logged_in_users) > 0)
    
    def refresh_users_from_login(self):
        """Refresh users from Login tab."""
        if not self.main_window:
            return
        
        # Get logged-in users from login tab
        if hasattr(self.main_window, 'login_tab'):
            login_tab = self.main_window.login_tab
            # Get all users from login tab that are logged in
            logged_in_users = [u for u in login_tab.users if u.is_logged_in()]
            
            if logged_in_users:
                self.users = logged_in_users
                self.user_sidebar.add_users(logged_in_users)
                # Update console with available users
                self.console_logs.set_available_users(logged_in_users)
                self.run_test_btn.setEnabled(True)
                self.status_text.append(f"✅ Refreshed: Found {len(logged_in_users)} logged-in users")
            else:
                self.users = []
                self.user_sidebar.add_users([])
                # Update console with empty users
                self.console_logs.set_available_users([])
                self.run_test_btn.setEnabled(False)
                self.status_text.append("⚠️ No logged-in users found in Login tab")

    def get_selected_users(self) -> list[User]:
        """Get selected users."""
        return self.user_sidebar.get_selected_users()

    def run_tests(self):
        """Run API tests."""
        selected_users = self.get_selected_users()
        if not selected_users:
            QMessageBox.warning(self, "No Selection", "Please select users for testing.")
            return

        # Save config before running tests
        self.save_config()

        # Check resources
        thread_pool_size = self.settings.default_thread_pool_size
        is_safe, warning = self.resource_monitor.check_thread_pool_size(thread_pool_size)

        if warning and warning.level == "critical":
            dialog = ResourceWarningDialog([warning], self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

        # Build endpoint
        try:
            import json
            method = HttpMethod[self.method_combo.currentText()]
            path = self.path_edit.text()
            
            # Get headers (get_headers() now returns only enabled headers, including inherited ones)
            headers = self.headers_editor.get_headers()
            print(f"[ApiTestTab.run_tests] Headers from editor: {len(headers)} headers")
            if headers:
                print(f"[ApiTestTab.run_tests] Header keys: {list(headers.keys())}")
            else:
                print(f"[ApiTestTab.run_tests] WARNING: No headers retrieved from editor!")
            
            # Get query params and URL params
            query_params = self.params_editor.get_query_params()
            url_params = self.params_editor.get_url_params()
            
            # Note: URL params will be replaced in test_runner AFTER variable resolution
            # This allows variables like {user_auth._id} to work in URL param values
            
            # Get body
            body_data, body_type_str = self.body_editor.get_body()
            
            # Map body type to RequestType
            body_type_map = {
                "none": RequestType.JSON,  # Will be None
                "form-data": RequestType.MULTIPART,
                "x-www-form-urlencoded": RequestType.URL_ENCODED,
                "raw": RequestType.RAW,
                "binary": RequestType.MULTIPART,  # Binary as multipart
                "graphql": RequestType.JSON,  # GraphQL as JSON
            }
            body_type = body_type_map.get(body_type_str, RequestType.JSON)
            
            # Process body based on type
            body = None
            files = []
            
            if body_type_str == "form-data" and isinstance(body_data, dict):
                body = body_data.get("data", {})
                files = body_data.get("files", [])
            elif body_type_str == "x-www-form-urlencoded":
                body = body_data
            elif body_type_str == "raw":
                body = body_data
            elif body_type_str == "graphql" and isinstance(body_data, dict):
                body = body_data
            elif body_type_str == "binary" and isinstance(body_data, dict):
                file_path = body_data.get("file_path")
                if file_path:
                    files = [{"key": "file", "path": file_path}]
            
            endpoint = Endpoint(
                method=method,
                path=path,
                base_url=self.settings.base_url,
                headers=headers,
                query_params=query_params,
                path_params=url_params,
                body=body,
                body_type=body_type,
                body_type_str=body_type_str,  # Store original body type string
                files=files,
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Invalid endpoint configuration: {str(e)}")
            return

        # Initialize test runner with environment variables
        env_vars = {}
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            env_vars = self.main_window.config_panel.get_env_variables()
        test_runner = TestRunner(env_variables=env_vars)
        
        # Check if advanced testing is enabled (trust checkbox state)
        is_advanced_enabled = self.enable_advanced_checkbox.isChecked()
        
        # Get advanced config from window if it exists, otherwise from saved config
        if self.advanced_testing_window:
            advanced_config = self.advanced_testing_window.get_config()
            # Ensure enabled state matches checkbox
            advanced_config["enabled"] = is_advanced_enabled
        else:
            # Load from saved config
            advanced_config = self.config_manager.load_advanced_testing_config() or {}
            # Override enabled state with checkbox state (checkbox is source of truth)
            advanced_config["enabled"] = is_advanced_enabled
        
        if is_advanced_enabled:
            # Advanced mode: use run_advanced_tests_concurrent
            body_variations = advanced_config.get("body_variations", [])
            if not body_variations:
                QMessageBox.warning(self, "No Body Variations", "Please add at least one body variation in Advanced Testing section.")
                return
            
            call_count = advanced_config.get("call_count", 1)
            call_mode = advanced_config.get("call_mode", "simultaneous")
            delay_between_bodies_ms = advanced_config.get("delay_between_bodies_ms", 500)
            delay_between_calls_ms = advanced_config.get("delay_between_calls_ms", 500)
            distribution_mode = advanced_config.get("distribution_mode", "all_per_user")
            custom_body_amount = advanced_config.get("custom_body_amount", 1)
            randomize_bodies = advanced_config.get("randomize_bodies", False)
            
            # Calculate total operations for progress bar based on distribution mode
            if distribution_mode == "one_per_user":
                # Each user gets 1 body
                total_operations = len(selected_users) * 1 * call_count
            elif distribution_mode == "custom_amount":
                # Each user gets custom_body_amount bodies (but not more than available)
                actual_amount = min(custom_body_amount, len(body_variations)) if body_variations else 0
                total_operations = len(selected_users) * actual_amount * call_count
            else:  # "all_per_user"
                # Each user gets all bodies
                total_operations = len(selected_users) * len(body_variations) * call_count
            
            # Start advanced worker
            self.worker = ApiTestAdvancedWorker(
                test_runner,
                endpoint,
                selected_users,
                body_variations,
                call_count,
                call_mode,
                delay_between_bodies_ms,
                delay_between_calls_ms,
                thread_pool_size,
                distribution_mode,
                custom_body_amount,
                randomize_bodies
            )
            self.worker.progress.connect(self.on_progress)
            self.worker.finished.connect(self.on_finished)
            
            self.run_test_btn.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setMaximum(total_operations)
            self.progress_bar.setValue(0)
            self.status_text.clear()
            self.console_logs.clear_logs()
            
            self.worker.start()
        else:
            # Standard mode: use existing run_tests_concurrent
            self.worker = ApiTestWorker(test_runner, endpoint, selected_users, thread_pool_size)
            self.worker.progress.connect(self.on_progress)
            self.worker.finished.connect(self.on_finished)

            self.run_test_btn.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setMaximum(len(selected_users))
            self.progress_bar.setValue(0)
            self.status_text.clear()
            self.console_logs.clear_logs()

            self.worker.start()

    def on_progress(self, completed: int, total: int, message: str):
        """Handle progress update."""
        self.progress_bar.setValue(completed)
        self.status_text.append(message)

    def on_finished(self, results: list):
        """Handle completion."""
        self.run_test_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        # Check if stopped
        stop_signal = StopSignal()
        if stop_signal.is_stopped():
            self.status_text.append(f"\n⚠️ Operation stopped by user")
            stop_signal.reset()
            # Reset stop button in config panel
            if self.main_window and hasattr(self.main_window, 'config_panel'):
                self.main_window.config_panel.reset_stop_button()

        success_count = sum(1 for r in results if r.success)
        failed_count = len(results) - success_count

        self.status_text.append(f"\n✅ Completed {len(results)} tests ({success_count} successful)")
        if failed_count > 0:
            self.status_text.append(f"❌ Failed: {failed_count} tests")

        # Log each result to console
        for result in results:
            self.console_logs.log_request_response(result)

        # Export results based on settings
        export_format = ExportFormat(self.settings.default_export_format)
        if export_format != ExportFormat.PREVIEW:
            try:
                export_info = self.result_handler.export(results, export_format)
                self.status_text.append(f"📁 Exported results: {export_info}")
            except Exception as e:
                self.status_text.append(f"❌ Export error: {str(e)}")

        # Emit signal
        self.tests_completed.emit(results)

    def update_settings(self, settings: AppSettings):
        """Update settings."""
        self.settings = settings
        self.result_handler = ResultHandler(settings.results_directory)
        # Update preview URL when settings change (e.g., base_url)
        self.update_preview_url()
        # Update inherit info label when global headers change
        self.update_inherit_info_label()
        
        # Update global headers in headers editor
        if hasattr(self, 'headers_editor'):
            global_headers = {}
            if self.main_window and hasattr(self.main_window, 'config_panel'):
                global_headers = self.main_window.config_panel.get_global_headers()
            print(f"[ApiTestTab] Updating global headers: {len(global_headers)} headers")  # Debug
            self.headers_editor.set_global_headers(global_headers)
    
    def update_inherit_info_label(self):
        """Update the inherit info label to show current global headers reactively."""
        if not hasattr(self, 'inherit_info_label'):
            return
        
        # Get current global headers
        global_headers = {}
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            global_headers = self.main_window.config_panel.get_global_headers()
        
        if global_headers:
            # Show count and sample of global headers
            header_count = len(global_headers)
            header_keys = list(global_headers.keys())[:3]  # Show first 3 keys
            header_preview = ", ".join(header_keys)
            if header_count > 3:
                header_preview += f", ... (+{header_count - 3} more)"
            
            text = f"ℹ️ Headers inherit from Global Headers ({header_count}): {header_preview}. Tab-specific headers will override global ones."
        else:
            text = "ℹ️ Headers inherit from Global Headers (Config Panel). Tab-specific headers will override global ones."
        
        self.inherit_info_label.setText(text)
    
    def auto_detect_path_params(self):
        """Auto-detect path parameters from path field (Postman-style :paramName)."""
        if not hasattr(self, 'params_editor') or not self.params_editor:
            return
        
        try:
            path = self.path_edit.text().strip()
            if not path:
                return
            
            # Extract path parameters (Postman-style: :paramName or {paramName})
            import re
            # Match both :paramName and {paramName} patterns
            # Pattern matches: :paramName or {paramName}
            colon_params = re.findall(r':(\w+)', path)  # Match :paramName
            brace_params = re.findall(r'\{(\w+)\}', path)  # Match {paramName}
            detected_params = list(set(colon_params + brace_params))  # Combine and remove duplicates
            
            if not detected_params:
                return
            
            # Get current URL params
            current_params = self.params_editor.get_url_params() if hasattr(self.params_editor, 'get_url_params') else {}
            
            # Update URL params: add new ones, keep existing values
            updated_params = current_params.copy()
            for param_name in detected_params:
                # Only add if not already present, or if existing value is empty
                if param_name not in updated_params or not updated_params.get(param_name, '').strip():
                    if param_name not in updated_params:
                        updated_params[param_name] = ''
            
            # Remove params that are no longer in the path
            params_to_remove = [key for key in updated_params.keys() if key not in detected_params]
            for key in params_to_remove:
                del updated_params[key]
            
            # Only update if there are changes
            if updated_params != current_params:
                self.params_editor.set_url_params(updated_params)
        except Exception as e:
            # Silently fail - don't interrupt user typing
            pass
    
    @staticmethod
    def clean_url(url: str) -> str:
        """Clean URL by removing multiple consecutive slashes (except after protocol)."""
        if not url:
            return url
        
        # Split by protocol if present
        if '://' in url:
            parts = url.split('://', 1)
            protocol = parts[0] + '://'
            rest = parts[1]
            # Clean the rest (after protocol)
            cleaned_rest = '/'.join(filter(None, rest.split('/')))
            return protocol + cleaned_rest
        else:
            # No protocol, clean all slashes
            cleaned = '/'.join(filter(None, url.split('/')))
            # Ensure leading slash if original had one
            if url.startswith('/'):
                cleaned = '/' + cleaned
            return cleaned
    
    def update_preview_url(self):
        """Update the preview URL display (both unresolved and final)."""
        if not hasattr(self, 'preview_url_edit') or not self.preview_url_edit:
            return
        
        try:
            base_url = self.settings.base_url.rstrip('/')
            path = self.path_edit.text().strip()
            
            # Check if path contains collection variable pattern {{any}}
            # If so, don't prepend base URL as the variable might contain the full URL
            import re
            has_collection_var = bool(re.search(r'\{\{[^}]+\}\}', path))
            
            # Build unresolved URL (original, with variables and placeholders)
            unresolved_path = path
            if unresolved_path:
                if has_collection_var:
                    # Path contains collection variable, use as-is (might be full URL)
                    unresolved_url = unresolved_path.lstrip('/')
                else:
                    # Normal path, combine with base URL
                    unresolved_url = f"{base_url}/{unresolved_path.lstrip('/')}"
            else:
                unresolved_url = base_url
            
            # Add query params to unresolved URL
            query_params = self.params_editor.get_query_params() if hasattr(self.params_editor, 'get_query_params') else {}
            if query_params:
                query_parts = []
                for key, value in query_params.items():
                    if value is not None and str(value).strip():
                        query_parts.append(f"{key}={value}")
                if query_parts:
                    unresolved_url = f"{unresolved_url}?{'&'.join(query_parts)}"
            
            # Set unresolved URL
            self.preview_url_edit.setText(unresolved_url)
            
            # Build final URL (with URL params replaced, then cleaned)
            if path:
                # Get URL params and replace in path
                url_params = self.params_editor.get_url_params() if hasattr(self.params_editor, 'get_url_params') else {}
                # Replace both :paramName and {paramName} formats (but keep {{variable}} as-is)
                final_path = path
                for key, value in url_params.items():
                    if value and str(value).strip():
                        # Replace with actual value
                        final_path = final_path.replace(f":{key}", str(value))
                        final_path = final_path.replace(f"{{{key}}}", str(value))
                
                # Combine base URL and path (or use path as-is if it contains collection var)
                if has_collection_var:
                    final_url = final_path.lstrip('/')
                else:
                    final_url = f"{base_url}/{final_path.lstrip('/')}"
            else:
                final_url = base_url
            
            # Add query params to final URL
            if query_params:
                query_parts = []
                for key, value in query_params.items():
                    if value is not None and str(value).strip():
                        query_parts.append(f"{key}={value}")
                if query_parts:
                    final_url = f"{final_url}?{'&'.join(query_parts)}"
            
            # Clean the final URL (remove multiple slashes)
            final_url = self.clean_url(final_url)
            
            # Set final URL
            if hasattr(self, 'final_url_edit') and self.final_url_edit:
                self.final_url_edit.setText(final_url)
        except Exception as e:
            self.preview_url_edit.setText(f"Error: {str(e)}")
            if hasattr(self, 'final_url_edit') and self.final_url_edit:
                self.final_url_edit.setText(f"Error: {str(e)}")

    def save_config(self):
        """Save API test configuration."""
        try:
            # Get all config data
            config = {
                "method": self.method_combo.currentText(),
                "path": self.path_edit.text(),
                "query_params": self.params_editor.get_query_params() if hasattr(self.params_editor, 'get_query_params') else {},
                "url_params": self.params_editor.get_url_params() if hasattr(self.params_editor, 'get_url_params') else {},
                "headers": self.headers_editor.get_headers() if hasattr(self.headers_editor, 'get_headers') else {},
            }
            
            # Get body data and type
            if hasattr(self.body_editor, 'get_body'):
                body_data, body_type = self.body_editor.get_body()
                config["body_data"] = body_data
                config["body_type"] = body_type
            else:
                config["body_data"] = None
                config["body_type"] = "none"
            
            self.config_manager.save_api_test_config(config)
            
            # Save advanced testing config state (enabled/disabled)
            # The window will save its own config when changed
            if hasattr(self, 'enable_advanced_checkbox'):
                advanced_config = {
                    "enabled": self.enable_advanced_checkbox.isChecked()
                }
                # Merge with existing config if window is open
                if self.advanced_testing_window:
                    full_config = self.advanced_testing_window.get_config()
                    advanced_config = full_config
                else:
                    # Load existing config and just update enabled state
                    existing_config = self.config_manager.load_advanced_testing_config() or {}
                    existing_config["enabled"] = advanced_config["enabled"]
                    advanced_config = existing_config
                self.config_manager.save_advanced_testing_config(advanced_config)
        except Exception as e:
            # Silently fail - don't interrupt user workflow
            print(f"Error saving API test config: {e}")

    def load_config(self):
        """Load API test configuration."""
        try:
            config = self.config_manager.load_api_test_config()
            if not config:
                return
            
            # Restore method
            if "method" in config:
                index = self.method_combo.findText(config["method"])
                if index >= 0:
                    self.method_combo.setCurrentIndex(index)
            
            # Restore path
            if "path" in config:
                self.path_edit.setText(config["path"])
            
            # Restore query params
            if "query_params" in config and hasattr(self.params_editor, 'set_query_params'):
                self.params_editor.set_query_params(config["query_params"])
            
            # Restore URL params
            if "url_params" in config and hasattr(self.params_editor, 'set_url_params'):
                self.params_editor.set_url_params(config["url_params"])
            
            # Restore headers
            if "headers" in config and hasattr(self.headers_editor, 'set_headers'):
                self.headers_editor.set_headers(config["headers"])
            
            # Restore body
            if "body_data" in config and "body_type" in config:
                if hasattr(self.body_editor, 'set_body'):
                    self.body_editor.set_body(config["body_data"], config["body_type"])
            
            # Update preview URL after loading config
            self.update_preview_url()
        except Exception as e:
            # Silently fail - don't interrupt user workflow
            print(f"Error loading API test config: {e}")
    
    def load_advanced_testing_config(self):
        """Load advanced testing configuration state."""
        try:
            config = self.config_manager.load_advanced_testing_config()
            if config and hasattr(self, 'enable_advanced_checkbox'):
                # Set checkbox state
                self.enable_advanced_checkbox.setChecked(config.get("enabled", False))
                # Update button state
                self.on_advanced_enabled_changed()
                # If window is open, update it
                if self.advanced_testing_window:
                    self.advanced_testing_window.set_config(config)
        except Exception as e:
            # Silently fail - don't interrupt user workflow
            print(f"Error loading advanced testing config: {e}")
    
    def on_advanced_enabled_changed(self):
        """Handle advanced testing checkbox state change."""
        enabled = self.enable_advanced_checkbox.isChecked()
        self.open_advanced_config_btn.setEnabled(enabled)
        # Sync enabled state to advanced window if it's open
        if self.advanced_testing_window:
            # Update window's enabled checkbox without triggering save (to avoid recursion)
            self.advanced_testing_window.enable_checkbox.blockSignals(True)
            self.advanced_testing_window.enable_checkbox.setChecked(enabled)
            self.advanced_testing_window.enable_checkbox.blockSignals(False)
            # Update config group enabled state
            self.advanced_testing_window.config_group.setEnabled(enabled)
    
    def open_advanced_config_window(self):
        """Open advanced testing configuration window."""
        # Create window if it doesn't exist
        if self.advanced_testing_window is None:
            self.advanced_testing_window = AdvancedTestingWindow(self)
            # Connect config changed signal
            self.advanced_testing_window.config_changed.connect(self.on_advanced_config_changed)
            # Connect enabled checkbox change to sync with main tab
            self.advanced_testing_window.enable_checkbox.stateChanged.connect(self.on_advanced_window_enabled_changed)
            # Load config into window
            config = self.config_manager.load_advanced_testing_config()
            if config:
                self.advanced_testing_window.set_config(config)
            else:
                # If no saved config, sync current checkbox state to window
                enabled = self.enable_advanced_checkbox.isChecked()
                self.advanced_testing_window.enable_checkbox.setChecked(enabled)
                self.advanced_testing_window.config_group.setEnabled(enabled)
            # Position window to the right of main window
            if self.main_window:
                main_geometry = self.main_window.geometry()
                window_x = main_geometry.x() + main_geometry.width() + 10
                window_y = main_geometry.y()
                self.advanced_testing_window.move(window_x, window_y)
            # Clean up when window is closed
            self.advanced_testing_window.finished.connect(self.on_advanced_window_closed)
        else:
            # Window exists, sync current checkbox state to it
            enabled = self.enable_advanced_checkbox.isChecked()
            self.advanced_testing_window.enable_checkbox.blockSignals(True)
            self.advanced_testing_window.enable_checkbox.setChecked(enabled)
            self.advanced_testing_window.enable_checkbox.blockSignals(False)
            self.advanced_testing_window.config_group.setEnabled(enabled)
        
        # Show and raise window
        self.advanced_testing_window.show()
        self.advanced_testing_window.raise_()
        self.advanced_testing_window.activateWindow()
    
    def on_advanced_config_changed(self):
        """Handle advanced config change from window."""
        # Save config when window changes
        self.save_config()
        # Sync enabled state from window to checkbox
        if self.advanced_testing_window:
            enabled = self.advanced_testing_window.is_enabled()
            if enabled != self.enable_advanced_checkbox.isChecked():
                self.enable_advanced_checkbox.blockSignals(True)
                self.enable_advanced_checkbox.setChecked(enabled)
                self.enable_advanced_checkbox.blockSignals(False)
                self.on_advanced_enabled_changed()
    
    def on_advanced_window_enabled_changed(self, state):
        """Handle enabled checkbox change in advanced window."""
        # Sync to main tab checkbox
        enabled = state == Qt.CheckState.Checked.value
        if enabled != self.enable_advanced_checkbox.isChecked():
            self.enable_advanced_checkbox.blockSignals(True)
            self.enable_advanced_checkbox.setChecked(enabled)
            self.enable_advanced_checkbox.blockSignals(False)
            self.on_advanced_enabled_changed()
    
    def on_advanced_window_closed(self):
        """Handle advanced testing window close event."""
        # Sync enabled state from window to checkbox
        if self.advanced_testing_window:
            config = self.advanced_testing_window.get_config()
            enabled = config.get("enabled", False)
            # Update checkbox without triggering save (to avoid recursion)
            self.enable_advanced_checkbox.blockSignals(True)
            self.enable_advanced_checkbox.setChecked(enabled)
            self.enable_advanced_checkbox.blockSignals(False)
            self.on_advanced_enabled_changed()
            # Save config
            self.save_config()

