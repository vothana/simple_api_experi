"""Runner tab widget for Postman collection execution."""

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
    QTreeWidget,
    QTreeWidgetItem,
    QMenu,
    QFileDialog,
    QDialog,
    QDialogButtonBox,
    QRadioButton,
    QButtonGroup,
    QSplitter,
    QSpinBox,
    QFrame,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)
from PyQt6.QtCore import pyqtSignal, QThread, Qt, QMimeData, QTimer, QSize, QPoint
from PyQt6.QtGui import QAction, QIcon, QColor, QBrush, QPixmap, QPainter, QDrag, QPalette, QShortcut, QKeySequence, QPen, QFont
from PyQt6.QtWidgets import QApplication

import sys
import json
from pathlib import Path
from typing import Optional
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import AppSettings
from models.user import User
from models.endpoint import Endpoint, HttpMethod, RequestType
from models.postman_collection import (
    PostmanCollection,
    PostmanItem,
    PostmanRequest,
    PostmanUrl,
    PostmanHeader,
    PostmanBody,
    PostmanEvent,
)
from core.test_runner import TestRunner
from core.result_handler import ResultHandler, ExportFormat
from core.stop_signal import StopSignal
from gui.dialogs.resource_warning import ResourceWarningDialog
from gui.widgets.headers_editor import HeadersEditor
from gui.widgets.params_editor import ParamsEditor
from gui.widgets.body_editor import BodyEditor, BodyType
from gui.widgets.console_logs import ConsoleLogs
from gui.widgets.user_selection_sidebar import UserSelectionSidebar
from utils.resource_monitor import ResourceMonitor
from utils.postman_parser import PostmanParser
from utils.postman_converter import PostmanConverter
from utils.config_manager import ConfigManager


class RunnerWorker(QThread):
    """Worker thread for running requests."""

    progress = pyqtSignal(int, int, str)
    finished = pyqtSignal(list)

    def __init__(self, test_runner: TestRunner, endpoints: list[Endpoint], users: list[User], max_workers: int, sequential: bool = False):
        """Initialize worker."""
        super().__init__()
        self.test_runner = test_runner
        self.endpoints = endpoints
        self.users = users
        self.max_workers = max_workers
        self.sequential = sequential

    def run(self):
        """Run tests."""
        all_results = []
        total = len(self.endpoints) * len(self.users)
        completed = 0

        if self.sequential:
            # Run endpoints sequentially
            for endpoint in self.endpoints:
                for user in self.users:
                    if StopSignal().is_stopped():
                        break
                    result = self.test_runner.run_test(endpoint, user)
                    all_results.append(result)
                    completed += 1
                    self.progress.emit(completed, total, f"Completed {endpoint.name or endpoint.path} for user {user.phone or user._id}")
        else:
            # Run all requests simultaneously (concurrent)
            for endpoint in self.endpoints:
                results = self.test_runner.run_tests_concurrent(
                    endpoint,
                    self.users,
                    max_workers=self.max_workers,
                    progress_callback=lambda c, t, m: self.progress.emit(completed + c, total, m),
                )
                all_results.extend(results)
                completed += len(results)

        self.finished.emit(all_results)


class RequestListItemWidget(QWidget):
    """Custom widget for request list item with checkbox, label, and remove button."""

    remove_requested = pyqtSignal(QListWidgetItem)

    def __init__(self, postman_item: PostmanItem, list_item: QListWidgetItem, runner_tab, is_dark_mode: bool, parent=None):
        """Initialize request list item widget."""
        super().__init__(parent)
        self.postman_item = postman_item
        self.list_item = list_item
        self.runner_tab = runner_tab
        self.is_dark_mode = is_dark_mode
        self.init_ui()

    def init_ui(self):
        """Initialize UI components."""
        layout = QHBoxLayout()
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(6)
        self.setLayout(layout)

        # Checkbox
        self.checkbox = QCheckBox()
        self.checkbox.setChecked(True)
        self.checkbox.stateChanged.connect(self.on_checkbox_changed)
        layout.addWidget(self.checkbox)

        # Method icon and name label
        method = "GET"
        if self.postman_item.request and self.postman_item.request.method:
            method = self.postman_item.request.method.upper()

        # Create icon label for method badge
        icon_label = QLabel()
        if self.runner_tab:
            method_icon = self.runner_tab._create_method_icon(method)
            icon_label.setPixmap(method_icon.pixmap(20, 20))
        icon_label.setFixedSize(24, 20)
        layout.addWidget(icon_label)

        # Method and name label
        method_label = QLabel(f"{method} | {self.postman_item.name}")
        method_color = self.runner_tab.METHOD_COLORS.get(method, QColor(155, 155, 155)) if self.runner_tab else QColor(155, 155, 155)
        method_label.setStyleSheet(f"color: {method_color.name()};")
        method_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout.addWidget(method_label)

        # Remove button (minus icon)
        self.remove_btn = QPushButton("−")
        self.remove_btn.setFixedSize(24, 24)
        self.remove_btn.setToolTip("Remove from running (does not delete from collection)")

        # Style the remove button
        if self.is_dark_mode:
            remove_btn_style = """
                QPushButton {
                    background-color: transparent;
                    border: 1px solid #3c3c3c;
                    border-radius: 3px;
                    color: #cccccc;
                    font-size: 16px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #3c3c3c;
                    border-color: #ff6b6b;
                    color: #ff6b6b;
                }
                QPushButton:pressed {
                    background-color: #ff6b6b;
                    color: white;
                }
            """
        else:
            remove_btn_style = """
                QPushButton {
                    background-color: transparent;
                    border: 1px solid #dee2e6;
                    border-radius: 3px;
                    color: #6c757d;
                    font-size: 16px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #f8f9fa;
                    border-color: #dc3545;
                    color: #dc3545;
                }
                QPushButton:pressed {
                    background-color: #dc3545;
                    color: white;
                }
            """
        self.remove_btn.setStyleSheet(remove_btn_style)
        self.remove_btn.clicked.connect(self.on_remove_clicked)
        layout.addWidget(self.remove_btn)

    def on_checkbox_changed(self, state):
        """Handle checkbox state change."""
        # No need to sync with list_item checkState since we disabled the built-in checkbox
        pass

    def on_remove_clicked(self):
        """Handle remove button click."""
        self.remove_requested.emit(self.list_item)

    def set_checked(self, checked: bool):
        """Set checkbox state."""
        self.checkbox.setChecked(checked)

    def is_checked(self) -> bool:
        """Get checkbox state."""
        return self.checkbox.isChecked()


class DraggableRequestList(QListWidget):
    """List widget with drag-and-drop support for reordering requests."""

    def __init__(self, parent=None):
        """Initialize draggable list."""
        super().__init__(parent)
        self.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

    def dropEvent(self, event):
        """Handle drop event for reordering."""
        super().dropEvent(event)
        # Emit signal after reorder if needed
        if hasattr(self.parent(), 'on_request_reordered'):
            self.parent().on_request_reordered()


class RunConfigurationTab(QWidget):
    """Tab for configuring folder run with request selection and ordering."""

    def __init__(self, parent=None):
        """Initialize run configuration tab."""
        super().__init__(parent)
        self.requests: list[PostmanItem] = []
        self.folder_item: Optional[PostmanItem] = None
        self.is_dark_mode = self._detect_dark_mode()
        self.init_ui()

    def _detect_dark_mode(self) -> bool:
        """Detect if system is in dark mode."""
        try:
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
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        self.setLayout(layout)

        # Folder name label
        self.folder_label = QLabel("No folder selected")
        if self.is_dark_mode:
            folder_label_style = """
                QLabel {
                    font-weight: bold;
                    font-size: 12px;
                    color: #cccccc;
                    padding: 8px;
                    background-color: #2d2d30;
                    border-radius: 4px;
                    border: 1px solid #3c3c3c;
                }
            """
        else:
            folder_label_style = """
                QLabel {
                    font-weight: bold;
                    font-size: 12px;
                    color: #495057;
                    padding: 8px;
                    background-color: #f8f9fa;
                    border-radius: 4px;
                    border: 1px solid #dee2e6;
                }
            """
        self.folder_label.setStyleSheet(folder_label_style)
        layout.addWidget(self.folder_label)

        # Select all checkbox
        select_all_layout = QHBoxLayout()
        self.select_all_checkbox = QCheckBox("Select All")
        self.select_all_checkbox.setChecked(True)
        self.select_all_checkbox.stateChanged.connect(self.on_select_all_changed)
        select_all_layout.addWidget(self.select_all_checkbox)
        select_all_layout.addStretch()
        layout.addLayout(select_all_layout)

        # Draggable request list
        self.request_list = DraggableRequestList(self)
        if self.is_dark_mode:
            list_style = """
                QListWidget {
                    border: 1px solid #3c3c3c;
                    border-radius: 4px;
                    background-color: #1e1e1e;
                }
                QListWidget::item {
                    padding: 0px;
                    border-bottom: 1px solid #2d2d30;
                    color: #cccccc;
                    min-height: 32px;
                }
                QListWidget::item:selected {
                    background-color: #094771;
                }
                QListWidget::item:hover {
                    background-color: #2d2d30;
                }
            """
        else:
            list_style = """
                QListWidget {
                    border: 1px solid #dee2e6;
                    border-radius: 4px;
                    background-color: white;
                }
                QListWidget::item {
                    padding: 0px;
                    border-bottom: 1px solid #e9ecef;
                    min-height: 32px;
                }
                QListWidget::item:selected {
                    background-color: #e7f3ff;
                }
                QListWidget::item:hover {
                    background-color: #f8f9fa;
                }
            """
        self.request_list.setStyleSheet(list_style)
        # Connect item click to load request for editing
        # Note: Clicking checkbox toggles selection, clicking item text loads for editing
        self.request_list.itemClicked.connect(self.on_request_item_clicked)
        layout.addWidget(self.request_list)

    def set_folder(self, folder_item: PostmanItem):
        """Set folder and populate requests."""
        self.folder_item = folder_item
        self.requests = folder_item.get_all_requests()

        # Update folder label
        self.folder_label.setText(f"📁 {folder_item.name} ({len(self.requests)} requests)")

        # Populate request list
        self.request_list.clear()
        runner_tab = self._get_runner_tab()

        for req in self.requests:
            # Get method for display
            method = "GET"
            if req.request and req.request.method:
                method = req.request.method.upper()

            # Create list item (invisible, just a container)
            # Note: Don't set checkState here - the custom widget has its own checkbox
            item = QListWidgetItem()
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)  # Disable built-in checkbox
            item.setData(Qt.ItemDataRole.UserRole, req)
            item.setSizeHint(QSize(0, 32))  # Set item height

            # Create custom widget for the item
            item_widget = RequestListItemWidget(req, item, runner_tab, self.is_dark_mode, self)
            item_widget.remove_requested.connect(self.on_remove_request)

            # Add item to list
            self.request_list.addItem(item)
            self.request_list.setItemWidget(item, item_widget)

        # Update select all checkbox
        self.select_all_checkbox.setChecked(True)

    def _get_runner_tab(self):
        """Get the RunnerTab parent."""
        parent = self.parent()
        while parent:
            if isinstance(parent, RunnerTab):
                return parent
            parent = parent.parent()
        return None

    def on_select_all_changed(self, state):
        """Handle select all checkbox change."""
        checked = state == Qt.CheckState.Checked.value
        for i in range(self.request_list.count()):
            item = self.request_list.item(i)
            item_widget = self.request_list.itemWidget(item)
            if item_widget and isinstance(item_widget, RequestListItemWidget):
                item_widget.set_checked(checked)

    def get_selected_requests(self) -> list[PostmanItem]:
        """Get selected requests in current order."""
        selected = []
        for i in range(self.request_list.count()):
            item = self.request_list.item(i)
            item_widget = self.request_list.itemWidget(item)
            if item_widget and isinstance(item_widget, RequestListItemWidget):
                if item_widget.is_checked():
                    req = item.data(Qt.ItemDataRole.UserRole)
                    if req:
                        selected.append(req)
        return selected

    def on_request_reordered(self):
        """Handle request reordering (for future use if needed)."""
        pass

    def on_remove_request(self, item: QListWidgetItem):
        """Handle remove request - remove item from list."""
        if item:
            row = self.request_list.row(item)
            if row >= 0:
                self.request_list.takeItem(row)
                # Update folder label with new count
                remaining_count = self.request_list.count()
                if self.folder_item:
                    self.folder_label.setText(f"📁 {self.folder_item.name} ({remaining_count} requests)")
                # Update select all checkbox state
                if remaining_count == 0:
                    self.select_all_checkbox.setChecked(False)
                else:
                    # Check if all remaining items are checked
                    all_checked = all(
                        self.request_list.itemWidget(self.request_list.item(i)).is_checked()
                        if isinstance(self.request_list.itemWidget(self.request_list.item(i)), RequestListItemWidget)
                        else False
                        for i in range(remaining_count)
                    )
                    self.select_all_checkbox.setChecked(all_checked)

    def on_request_item_clicked(self, item: QListWidgetItem):
        """Handle request item click in Run Config tab."""
        # Get the widget to check if click was on remove button
        item_widget = self.request_list.itemWidget(item)
        if item_widget and isinstance(item_widget, RequestListItemWidget):
            # Check if click was on the remove button (handled by button's clicked signal)
            # In Run Config tab, clicking a request just selects it (via checkbox)
            # Don't switch away from Run Config view - keep it visible
            pass


class RunnerTab(QWidget):
    """Runner tab for Postman collection execution."""

    tests_completed = pyqtSignal(list)

    # HTTP Method colors (modern Postman-like colors)
    METHOD_COLORS = {
        "GET": QColor(61, 153, 255),      # Blue
        "POST": QColor(97, 189, 109),    # Green
        "PUT": QColor(252, 161, 48),     # Orange
        "PATCH": QColor(128, 90, 213),   # Purple
        "DELETE": QColor(237, 80, 122),  # Red
        "HEAD": QColor(155, 155, 155),   # Gray
        "OPTIONS": QColor(155, 155, 155), # Gray
    }

    def __init__(self, settings: AppSettings, parent=None):
        """Initialize Runner tab."""
        super().__init__(parent)
        self.settings = settings
        self.main_window = None
        self.result_handler = ResultHandler(settings.results_directory)
        self.resource_monitor = ResourceMonitor()
        self.users = []
        self.collection: Optional[PostmanCollection] = None
        self.current_request_item: Optional[PostmanItem] = None
        self.collection_file_path: Optional[str] = None
        self.config_manager = ConfigManager()
        self.current_folder_item: Optional[PostmanItem] = None
        self.sidebar_tabs: Optional[QTabWidget] = None
        self.run_config_tab: Optional[RunConfigurationTab] = None
        self.run_config_tab_index: int = -1
        self.is_dark_mode = self._detect_dark_mode()
        self.has_unsaved_changes = False
        self.original_request_data: Optional[dict] = None
        self.init_ui()
        self.load_config()

    def _detect_dark_mode(self) -> bool:
        """Detect if system is in dark mode."""
        try:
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
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Top toolbar
        toolbar_layout = QHBoxLayout()
        load_btn = QPushButton("Load Collection")
        load_btn.clicked.connect(self.load_collection)
        toolbar_layout.addWidget(load_btn)

        new_request_btn = QPushButton("New Request")
        new_request_btn.clicked.connect(self.create_new_request)
        toolbar_layout.addWidget(new_request_btn)

        new_folder_btn = QPushButton("New Folder")
        new_folder_btn.clicked.connect(self.create_new_folder)
        toolbar_layout.addWidget(new_folder_btn)

        toolbar_layout.addStretch()
        layout.addLayout(toolbar_layout)

        # Main splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter)

        # Left sidebar with tabs (VSCode-like)
        self.sidebar_tabs = QTabWidget()

        # Collection tab
        collection_tab = QWidget()
        collection_layout = QVBoxLayout()
        collection_tab.setLayout(collection_layout)

        # Collection header with collapse/expand button
        collection_header_layout = QHBoxLayout()
        collection_header_layout.addWidget(QLabel("Collection"))
        collection_header_layout.addStretch()

        # Collapse/Expand all folders button
        self.collapse_folders_btn = QPushButton()
        self.collapse_folders_btn.setToolTip("Collapse all folders")
        self.collapse_folders_btn.setFixedSize(24, 24)
        self.collapse_folders_btn.setFlat(True)
        self.collapse_folders_btn.clicked.connect(self.toggle_collapse_all_folders)
        self._update_collapse_button_icon(expanded=True)
        collection_header_layout.addWidget(self.collapse_folders_btn)

        collection_layout.addLayout(collection_header_layout)

        self.collection_tree = QTreeWidget()
        self.collection_tree.setHeaderLabel("Requests")
        self.collection_tree.itemClicked.connect(self.on_item_clicked)
        self.collection_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.collection_tree.customContextMenuRequested.connect(self.on_tree_context_menu)
        collection_layout.addWidget(self.collection_tree)
        self.sidebar_tabs.addTab(collection_tab, "Collection")

        # Run Configuration tab (initially hidden, shown when folder is selected)
        self.run_config_tab = RunConfigurationTab(self)
        self.run_config_tab_index = self.sidebar_tabs.addTab(self.run_config_tab, "Run Config")
        self.sidebar_tabs.setTabVisible(self.run_config_tab_index, False)

        # Users tab
        self.user_sidebar = UserSelectionSidebar()
        # Set refresh callback
        self.user_sidebar.set_refresh_callback(self.refresh_users_from_login)
        self.sidebar_tabs.addTab(self.user_sidebar, "Users")

        splitter.addWidget(self.sidebar_tabs)
        splitter.setStretchFactor(0, 1)

        # Right main area - Stack widget for request config vs run config
        self.main_stack = QTabWidget()  # Using TabWidget as stack
        main_widget = QWidget()
        main_layout = QVBoxLayout()
        main_widget.setLayout(main_layout)

        # Request configuration view (default)
        request_config_widget = QWidget()
        request_config_layout = QVBoxLayout()
        request_config_widget.setLayout(request_config_layout)

        # Request name and method
        request_header_layout = QVBoxLayout()

        # First row: Request name
        name_row_layout = QHBoxLayout()
        name_row_layout.addWidget(QLabel("Request Name:"))
        self.unsaved_indicator = QLabel("")
        self.unsaved_indicator.setStyleSheet("""
            QLabel {
                color: #ff6b6b;
                font-weight: bold;
                font-size: 12px;
            }
        """)
        name_row_layout.addWidget(self.unsaved_indicator)
        name_row_layout.addStretch()

        self.request_name_edit = QLineEdit()
        self.request_name_edit.setPlaceholderText("Enter request name")
        self.request_name_edit.textChanged.connect(self.on_request_changed)
        name_row_layout.addWidget(self.request_name_edit)
        request_header_layout.addLayout(name_row_layout)

        # Second row: Method and Path
        method_path_layout = QHBoxLayout()
        method_path_layout.addWidget(QLabel("Method:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
        self.method_combo.currentTextChanged.connect(self.on_request_changed)
        self.method_combo.currentTextChanged.connect(self.update_preview_url)
        method_path_layout.addWidget(self.method_combo)

        method_path_layout.addWidget(QLabel("Path:"))
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("/api/endpoint")
        self.path_edit.textChanged.connect(self.on_request_changed)
        self.path_edit.textChanged.connect(self.update_preview_url)
        self.path_edit.textChanged.connect(self.auto_detect_path_params)
        method_path_layout.addWidget(self.path_edit)
        method_path_layout.addStretch()
        request_header_layout.addLayout(method_path_layout)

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

        request_header_layout.addLayout(preview_container)

        request_config_layout.addLayout(request_header_layout)

        # Add Ctrl+S shortcut for saving
        save_shortcut = QShortcut(QKeySequence("Ctrl+S"), self)
        save_shortcut.activated.connect(self.save_collection_to_file)

        # Request configuration tabs (similar to API Test tab)
        self.request_tabs = QTabWidget()

        # Params tab
        params_tab = QWidget()
        params_layout = QVBoxLayout()
        params_tab.setLayout(params_layout)
        self.params_editor = ParamsEditor()
        params_layout.addWidget(self.params_editor)
        self.request_tabs.addTab(params_tab, "Params")

        # Connect params editor changes to update preview URL
        if hasattr(self.params_editor, 'query_table'):
            self.params_editor.query_table.cellChanged.connect(self.update_preview_url)
        if hasattr(self.params_editor, 'url_table'):
            self.params_editor.url_table.cellChanged.connect(self.update_preview_url)

        # Headers tab
        headers_tab = QWidget()
        headers_layout = QVBoxLayout()
        headers_tab.setLayout(headers_layout)

        inherit_info_layout = QHBoxLayout()
        inherit_info_label = QLabel("ℹ️ Headers inherit from Global Headers (Config Panel). Tab-specific headers will override global ones.")
        inherit_info_label.setWordWrap(True)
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
        inherit_info_label.setStyleSheet(inherit_info_style)
        inherit_info_layout.addWidget(inherit_info_label)
        headers_layout.addLayout(inherit_info_layout)

        # Get global headers and pass to HeadersEditor
        global_headers = {}
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            global_headers = self.main_window.config_panel.get_global_headers()
        
        self.headers_editor = HeadersEditor(global_headers=global_headers)
        headers_layout.addWidget(self.headers_editor)
        headers_tab_index = self.request_tabs.addTab(headers_tab, "Headers (0)")

        self.headers_editor.tab_widget = self.request_tabs
        self.headers_editor.tab_index = headers_tab_index

        # Body tab
        body_tab = QWidget()
        body_layout = QVBoxLayout()
        body_tab.setLayout(body_layout)
        self.body_editor = BodyEditor()
        body_layout.addWidget(self.body_editor)
        self.request_tabs.addTab(body_tab, "Body")

        request_config_layout.addWidget(self.request_tabs)

        # Buttons
        button_layout = QHBoxLayout()
        self.run_request_btn = QPushButton("Run Request")
        self.run_request_btn.clicked.connect(self.run_current_request)
        self.run_request_btn.setEnabled(False)
        button_layout.addWidget(self.run_request_btn)
        request_config_layout.addLayout(button_layout)

        self.main_stack.addTab(request_config_widget, "Request")

        # Run Configuration view (shown when folder is selected)
        run_config_view = QWidget()
        run_config_view_layout = QVBoxLayout()
        run_config_view.setLayout(run_config_view_layout)

        # Configuration settings
        config_scroll = QWidget()
        config_scroll_layout = QVBoxLayout()
        config_scroll.setLayout(config_scroll_layout)

        # Run Mode
        mode_group = QGroupBox("Run Mode")
        mode_layout = QVBoxLayout()
        self.button_group = QButtonGroup(self)
        self.sequential_radio = QRadioButton("Sequential (Run one by one)")
        self.simultaneous_radio = QRadioButton("Simultaneous (Run all at once)")
        self.simultaneous_radio.setChecked(True)
        self.button_group.addButton(self.sequential_radio, 0)
        self.button_group.addButton(self.simultaneous_radio, 1)
        mode_layout.addWidget(self.sequential_radio)
        mode_layout.addWidget(self.simultaneous_radio)
        mode_group.setLayout(mode_layout)
        config_scroll_layout.addWidget(mode_group)

        # Thread Pool Size (inherited from settings, but can override)
        thread_group = QGroupBox("Thread Pool Size")
        thread_layout = QVBoxLayout()
        thread_info = QLabel("Inherited from Settings (Config Panel)")
        if self.is_dark_mode:
            thread_info.setStyleSheet("color: #858585; font-size: 10px;")
        else:
            thread_info.setStyleSheet("color: #6c757d; font-size: 10px;")
        thread_layout.addWidget(thread_info)

        thread_input_layout = QHBoxLayout()
        self.override_thread_checkbox = QCheckBox("Override")
        self.override_thread_checkbox.setChecked(False)
        self.thread_pool_override_spin = QSpinBox()
        self.thread_pool_override_spin.setMinimum(1)
        self.thread_pool_override_spin.setMaximum(100)
        self.thread_pool_override_spin.setValue(self.settings.default_thread_pool_size)
        self.thread_pool_override_spin.setEnabled(False)
        self.override_thread_checkbox.toggled.connect(self.thread_pool_override_spin.setEnabled)

        thread_input_layout.addWidget(self.override_thread_checkbox)
        thread_input_layout.addWidget(QLabel("Size:"))
        thread_input_layout.addWidget(self.thread_pool_override_spin)
        thread_input_layout.addStretch()
        thread_layout.addLayout(thread_input_layout)
        thread_group.setLayout(thread_layout)
        config_scroll_layout.addWidget(thread_group)

        # Environment Variables info
        env_info_group = QGroupBox("Environment Variables")
        env_info_layout = QVBoxLayout()
        env_info_label = QLabel("Inherited from Settings (Config Panel). Use {env.variable_name} in requests.")
        env_info_label.setWordWrap(True)
        if self.is_dark_mode:
            env_info_label.setStyleSheet("color: #858585; font-size: 10px; padding: 4px;")
        else:
            env_info_label.setStyleSheet("color: #6c757d; font-size: 10px; padding: 4px;")
        env_info_layout.addWidget(env_info_label)
        env_info_group.setLayout(env_info_layout)
        config_scroll_layout.addWidget(env_info_group)

        # Global Headers info
        headers_info_group = QGroupBox("Global Headers")
        headers_info_layout = QVBoxLayout()
        headers_info_label = QLabel("Inherited from Settings (Config Panel). Supports {env.*} and {user_auth.*} variables.")
        headers_info_label.setWordWrap(True)
        if self.is_dark_mode:
            headers_info_label.setStyleSheet("color: #858585; font-size: 10px; padding: 4px;")
        else:
            headers_info_label.setStyleSheet("color: #6c757d; font-size: 10px; padding: 4px;")
        headers_info_layout.addWidget(headers_info_label)
        headers_info_group.setLayout(headers_info_layout)
        config_scroll_layout.addWidget(headers_info_group)

        # Collection Variables (from Postman collection)
        collection_vars_group = QGroupBox("Collection Variables")
        collection_vars_layout = QVBoxLayout()
        collection_vars_info = QLabel("Variables from loaded Postman collection. Use {{variable_name}} in requests (double curly braces).")
        collection_vars_info.setWordWrap(True)
        if self.is_dark_mode:
            collection_vars_info.setStyleSheet("color: #858585; font-size: 10px; padding: 4px;")
        else:
            collection_vars_info.setStyleSheet("color: #6c757d; font-size: 10px; padding: 4px;")
        collection_vars_layout.addWidget(collection_vars_info)

        # Table for collection variables
        self.collection_vars_table = QTableWidget()
        self.collection_vars_table.setColumnCount(2)
        self.collection_vars_table.setHorizontalHeaderLabels(["Variable", "Value"])
        self.collection_vars_table.horizontalHeader().setStretchLastSection(True)
        self.collection_vars_table.setColumnWidth(0, 200)
        self.collection_vars_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)  # Read-only
        self.collection_vars_table.setAlternatingRowColors(True)
        self.collection_vars_table.setMaximumHeight(200)
        if self.is_dark_mode:
            table_style = """
                QTableWidget {
                    background-color: #1e1e1e;
                    border: 1px solid #3c3c3c;
                    color: #cccccc;
                }
                QTableWidget::item {
                    padding: 4px;
                }
                QHeaderView::section {
                    background-color: #2d2d30;
                    border: 1px solid #3c3c3c;
                    padding: 4px;
                    color: #cccccc;
                }
            """
        else:
            table_style = """
                QTableWidget {
                    background-color: white;
                    border: 1px solid #dee2e6;
                }
                QTableWidget::item {
                    padding: 4px;
                }
                QHeaderView::section {
                    background-color: #f8f9fa;
                    border: 1px solid #dee2e6;
                    padding: 4px;
                }
            """
        self.collection_vars_table.setStyleSheet(table_style)
        collection_vars_layout.addWidget(self.collection_vars_table)
        collection_vars_group.setLayout(collection_vars_layout)
        config_scroll_layout.addWidget(collection_vars_group)

        config_scroll_layout.addStretch()

        # Add scroll area for config
        from PyQt6.QtWidgets import QScrollArea
        scroll_area = QScrollArea()
        scroll_area.setWidget(config_scroll)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        run_config_view_layout.addWidget(scroll_area)

        # Run button
        run_button_layout = QHBoxLayout()
        self.run_folder_btn = QPushButton("▶ Run Selected Requests")
        if self.is_dark_mode:
            run_btn_style = """
                QPushButton {
                    background-color: #28a745;
                    color: white;
                    font-weight: bold;
                    padding: 10px;
                    border-radius: 5px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #218838;
                }
                QPushButton:disabled {
                    background-color: #4a4a4a;
                    color: #858585;
                }
            """
        else:
            run_btn_style = """
                QPushButton {
                    background-color: #28a745;
                    color: white;
                    font-weight: bold;
                    padding: 10px;
                    border-radius: 5px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #218838;
                }
                QPushButton:disabled {
                    background-color: #6c757d;
                }
            """
        self.run_folder_btn.setStyleSheet(run_btn_style)
        self.run_folder_btn.clicked.connect(self.run_selected_folder_requests)
        self.run_folder_btn.setEnabled(False)
        run_button_layout.addWidget(self.run_folder_btn)
        run_config_view_layout.addLayout(run_button_layout)

        self.main_stack.addTab(run_config_view, "Run Config")
        self.main_stack.setTabVisible(1, False)  # Hide run config tab initially

        # Create vertical splitter for top and bottom sections
        main_splitter = QSplitter(Qt.Orientation.Vertical)

        # Top section widget (Request Config/Run Config + Progress)
        top_section = QWidget()
        top_layout = QVBoxLayout()
        top_section.setLayout(top_layout)

        top_layout.addWidget(self.main_stack)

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

        splitter.addWidget(main_widget)
        splitter.setStretchFactor(1, 3)

        # Set initial splitter sizes
        splitter.setSizes([300, 900])

        # Initialize preview URL
        self.update_preview_url()

    def load_collection(self):
        """Load a Postman collection file."""
        # Use last loaded path if available
        initial_dir = ""
        if self.collection_file_path:
            initial_dir = str(Path(self.collection_file_path).parent)

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Postman Collection",
            initial_dir,
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path:
            self.load_collection_from_file(file_path)

    def load_collection_from_file(self, file_path: str):
        """Load a Postman collection from a specific file path."""
        try:
            if not Path(file_path).exists():
                # Clear the saved path if file doesn't exist
                self.collection_file_path = None
                self.save_config()
                QMessageBox.warning(self, "File Not Found", f"The file does not exist: {file_path}")
                return

            self.collection = PostmanParser.parse_file(file_path)
            self.collection_file_path = file_path
            self.save_config()  # Save config with new file path
            self.populate_tree()
            self.status_text.append(f"✅ Loaded collection: {self.collection.info.get('name', 'Unknown')}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load collection: {str(e)}")
            # Clear the saved path if loading failed
            self.collection_file_path = None
            self.save_config()

    def auto_load_last_collection(self):
        """Automatically load the last selected collection if it exists."""
        if not self.collection_file_path:
            return

        if Path(self.collection_file_path).exists():
            try:
                # Load collection without showing dialog
                self.collection = PostmanParser.parse_file(self.collection_file_path)
                self.populate_tree()
                if hasattr(self, 'status_text') and self.status_text:
                    self.status_text.append(f"✅ Auto-loaded collection: {self.collection.info.get('name', 'Unknown')}")
            except Exception as e:
                # Silently fail on auto-load (file might be corrupted)
                # Clear the saved path
                self.collection_file_path = None
                self.save_config()
        else:
            # File doesn't exist, clear the saved path
            self.collection_file_path = None
            self.save_config()

    def populate_tree(self):
        """Populate the collection tree."""
        self.collection_tree.clear()

        if not self.collection:
            return

        for item in self.collection.item:
            tree_item = self._create_tree_item(item)
            self.collection_tree.addTopLevelItem(tree_item)
            tree_item.setExpanded(True)

        # Update collection variables display
        self.update_collection_variables()

        # Update collapse button icon after populating
        if hasattr(self, 'collapse_folders_btn') and self.collapse_folders_btn:
            self._update_collapse_button_icon(expanded=True)

    def toggle_collapse_all_folders(self):
        """Toggle collapse/expand all folders in the collection tree."""
        if not self.collection_tree:
            return

        # Check current state by checking if any top-level folder is expanded
        has_expanded = False
        for i in range(self.collection_tree.topLevelItemCount()):
            item = self.collection_tree.topLevelItem(i)
            if item and item.childCount() > 0:
                if item.isExpanded():
                    has_expanded = True
                    break

        # If any folder is expanded, collapse all; otherwise expand all
        should_expand = not has_expanded

        # Collapse or expand all folder items
        for i in range(self.collection_tree.topLevelItemCount()):
            item = self.collection_tree.topLevelItem(i)
            if item and item.childCount() > 0:  # Only folders have children
                item.setExpanded(should_expand)
                # Recursively handle nested folders
                self._set_folder_expansion(item, should_expand)

        # Update button icon
        self._update_collapse_button_icon(expanded=should_expand)

    def _set_folder_expansion(self, item: QTreeWidgetItem, expanded: bool):
        """Recursively set expansion state for folder items."""
        if item.childCount() > 0:
            item.setExpanded(expanded)
            for i in range(item.childCount()):
                child = item.child(i)
                if child and child.childCount() > 0:
                    self._set_folder_expansion(child, expanded)

    def _update_collapse_button_icon(self, expanded: bool):
        """Update the collapse/expand button icon based on state."""
        if not hasattr(self, 'collapse_folders_btn') or not self.collapse_folders_btn:
            return

        # Create icon based on state
        size = 16
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Set color based on dark mode
        if self.is_dark_mode:
            icon_color = QColor(200, 200, 200)
        else:
            icon_color = QColor(100, 100, 100)

        painter.setPen(QPen(icon_color, 2))
        painter.setBrush(QBrush(icon_color))

        if expanded:
            # Draw collapse icon (chevron down)
            points = [
                QPoint(size // 2 - 4, size // 2 - 2),
                QPoint(size // 2, size // 2 + 2),
                QPoint(size // 2 + 4, size // 2 - 2),
            ]
            painter.drawPolyline(points)
        else:
            # Draw expand icon (chevron right)
            points = [
                QPoint(size // 2 - 2, size // 2 - 4),
                QPoint(size // 2 + 2, size // 2),
                QPoint(size // 2 - 2, size // 2 + 4),
            ]
            painter.drawPolyline(points)

        painter.end()

        icon = QIcon(pixmap)
        self.collapse_folders_btn.setIcon(icon)
        self.collapse_folders_btn.setToolTip("Expand all folders" if not expanded else "Collapse all folders")

    def _create_method_icon(self, method: str, size: int = 20) -> QIcon:
        """Create a colored badge icon for HTTP method (Postman-style)."""
        method = method.upper()
        color = self.METHOD_COLORS.get(method, QColor(155, 155, 155))

        # Create a temporary pixmap to measure text
        temp_pixmap = QPixmap(1, 1)
        temp_painter = QPainter(temp_pixmap)
        font = temp_painter.font()
        font.setBold(True)
        font.setPixelSize(10)
        temp_painter.setFont(font)
        font_metrics = temp_painter.fontMetrics()
        text_width = font_metrics.horizontalAdvance(method) + 8  # Add padding
        temp_painter.end()

        icon_width = max(size, text_width)
        icon_height = size

        # Create a pixmap with colored background
        pixmap = QPixmap(icon_width, icon_height)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw colored rounded rectangle badge
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 2, icon_width, icon_height - 4, 4, 4)

        # Draw method text in white
        painter.setPen(QColor(255, 255, 255))  # White text
        painter.setFont(font)

        # Center the text vertically and horizontally
        text_rect = pixmap.rect()
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, method)

        painter.end()

        return QIcon(pixmap)

    def _create_folder_icon(self, size: int = 16) -> QIcon:
        """Create a folder icon."""
        # Try to use standard folder icon, fallback to custom
        folder_icon = QIcon.fromTheme("folder", QIcon())
        if not folder_icon.isNull():
            return folder_icon

        # Create custom folder icon
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Draw folder shape
        folder_color = QColor(255, 193, 7)  # Amber/yellow
        painter.setBrush(QBrush(folder_color))
        painter.setPen(QColor(200, 150, 0))
        painter.drawRoundedRect(2, 4, size - 4, size - 6, 2, 2)

        # Draw folder tab
        painter.drawRoundedRect(2, 2, 6, 4, 1, 1)

        painter.end()

        return QIcon(pixmap)

    def _create_tree_item(self, postman_item: PostmanItem) -> QTreeWidgetItem:
        """Create a tree item from a Postman item."""
        if postman_item.is_folder():
            item = QTreeWidgetItem([postman_item.name])
            item.setData(0, Qt.ItemDataRole.UserRole, postman_item)
            # Add folder icon
            folder_icon = self._create_folder_icon()
            item.setIcon(0, folder_icon)
            # Set folder color (slightly grayed) - dark mode aware
            if self.is_dark_mode:
                item.setForeground(0, QBrush(QColor(150, 150, 150)))  # Lighter gray for dark mode
            else:
                item.setForeground(0, QBrush(QColor(100, 100, 100)))  # Darker gray for light mode
            # Add children
            for child in postman_item.item:
                child_item = self._create_tree_item(child)
                item.addChild(child_item)
        else:
            # Get method
            method = "GET"
            if postman_item.request and postman_item.request.method:
                method = postman_item.request.method.upper()

            # Display just the request name (method shown via icon and color)
            item = QTreeWidgetItem([postman_item.name])
            item.setData(0, Qt.ItemDataRole.UserRole, postman_item)

            # Add method icon (badge-style)
            method_icon = self._create_method_icon(method)
            item.setIcon(0, method_icon)

            # Set method color for text
            method_color = self.METHOD_COLORS.get(method, QColor(155, 155, 155))
            item.setForeground(0, QBrush(method_color))

        return item

    def on_item_clicked(self, item: QTreeWidgetItem, column: int):
        """Handle item click."""
        postman_item = item.data(0, Qt.ItemDataRole.UserRole)
        if not postman_item:
            return

        if postman_item.is_request():
            # Switch to request config view
            self.main_stack.setTabVisible(1, False)
            self.main_stack.setCurrentIndex(0)
            self.load_request(postman_item)
        elif postman_item.is_folder():
            # Update folder selection (will show run config if needed)
            self.update_folder_selection(postman_item)

    def load_request(self, postman_item: PostmanItem):
        """Load a request into the editor."""
        # Save current request if it has unsaved changes
        if self.has_unsaved_changes and self.current_request_item:
            reply = QMessageBox.question(
                self,
                "Unsaved Changes",
                "You have unsaved changes. Do you want to save them before loading a new request?",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save
            )
            if reply == QMessageBox.StandardButton.Save:
                self.save_collection_to_file()
            elif reply == QMessageBox.StandardButton.Cancel:
                return

        self.current_request_item = postman_item

        if not postman_item.request:
            return

        request = postman_item.request

        # Store original data for comparison
        self.original_request_data = self._serialize_request(postman_item)

        # Temporarily disconnect change signals to avoid triggering unsaved indicator
        self._disconnect_change_signals()

        # Set name
        self.request_name_edit.setText(postman_item.name)

        # Set method
        method = request.method.upper()
        index = self.method_combo.findText(method)
        if index >= 0:
            self.method_combo.setCurrentIndex(index)

        # Set path
        if request.url:
            path = PostmanConverter._extract_path(request.url, {})
            self.path_edit.setText(path)

        # Set headers
        if request.header:
            headers = {}
            for h in request.header:
                if not getattr(h, 'disabled', False):
                    headers[h.key] = h.value
            self.headers_editor.set_headers(headers)

        # Set query params
        if request.url:
            query_params = PostmanConverter._extract_query_params(request.url, {})
            self.params_editor.set_query_params(query_params)

        # Set body
        if request.body:
            self._load_body(request.body)

        # Reconnect change signals
        self._connect_change_signals()

        # Reset unsaved changes flag
        self.has_unsaved_changes = False
        self.update_unsaved_indicator()

        # Update preview URL
        self.update_preview_url()

        self.run_request_btn.setEnabled(True)

    def _connect_change_signals(self):
        """Connect all change signals to track modifications."""
        self.request_name_edit.textChanged.connect(self.on_request_changed)
        self.method_combo.currentTextChanged.connect(self.on_request_changed)
        self.path_edit.textChanged.connect(self.on_request_changed)
        if hasattr(self.headers_editor, 'headers_table'):
            self.headers_editor.headers_table.cellChanged.connect(self.on_request_changed)
        if hasattr(self.params_editor, 'query_table'):
            self.params_editor.query_table.cellChanged.connect(self.on_request_changed)
        if hasattr(self.params_editor, 'url_table'):
            self.params_editor.url_table.cellChanged.connect(self.on_request_changed)
        if hasattr(self.body_editor, 'body_type_combo'):
            self.body_editor.body_type_combo.currentTextChanged.connect(self.on_request_changed)
        if hasattr(self.body_editor, 'raw_text_edit'):
            self.body_editor.raw_text_edit.textChanged.connect(self.on_request_changed)
        if hasattr(self.body_editor, 'graphql_query_edit'):
            self.body_editor.graphql_query_edit.textChanged.connect(self.on_request_changed)
        if hasattr(self.body_editor, 'graphql_vars_edit'):
            self.body_editor.graphql_vars_edit.textChanged.connect(self.on_request_changed)
        if hasattr(self.body_editor, 'form_data_table'):
            self.body_editor.form_data_table.cellChanged.connect(self.on_request_changed)
        if hasattr(self.body_editor, 'urlencoded_table'):
            self.body_editor.urlencoded_table.cellChanged.connect(self.on_request_changed)

    def _disconnect_change_signals(self):
        """Disconnect all change signals."""
        try:
            self.request_name_edit.textChanged.disconnect(self.on_request_changed)
            self.method_combo.currentTextChanged.disconnect(self.on_request_changed)
            self.path_edit.textChanged.disconnect(self.on_request_changed)
        except:
            pass

    def on_request_changed(self):
        """Handle request data change."""
        if not self.current_request_item:
            return

        # Compare current data with original
        current_data = self._serialize_current_request()
        if current_data != self.original_request_data:
            self.has_unsaved_changes = True
        else:
            self.has_unsaved_changes = False

        self.update_unsaved_indicator()

    def _serialize_request(self, postman_item: PostmanItem) -> dict:
        """Serialize request to dict for comparison."""
        if not postman_item.request:
            return {}

        request = postman_item.request
        data = {
            "name": postman_item.name,
            "method": request.method.upper() if request.method else "GET",
            "path": PostmanConverter._extract_path(request.url, {}) if request.url else "",
            "headers": {},
            "query_params": {},
            "body": None,
        }

        # Headers
        if request.header:
            for h in request.header:
                if not getattr(h, 'disabled', False):
                    data["headers"][h.key] = h.value

        # Query params
        if request.url:
            data["query_params"] = PostmanConverter._extract_query_params(request.url, {})

        # Body
        if request.body:
            mode = getattr(request.body, 'mode', 'raw')
            if mode == "raw":
                data["body"] = getattr(request.body, 'raw', None)
            elif mode == "urlencoded":
                urlencoded = getattr(request.body, 'urlencoded', [])
                data["body"] = {item.get("key"): item.get("value") for item in urlencoded if isinstance(item, dict)}
            elif mode == "formdata":
                formdata = getattr(request.body, 'formdata', [])
                data["body"] = {item.get("key"): item.get("value") for item in formdata if isinstance(item, dict) and item.get("type") == "text"}

        return data

    def _serialize_current_request(self) -> dict:
        """Serialize current editor state to dict."""
        data = {
            "name": self.request_name_edit.text(),
            "method": self.method_combo.currentText().upper(),
            "path": self.path_edit.text(),
            "headers": self.headers_editor.get_headers() if hasattr(self.headers_editor, 'get_headers') else {},
            "query_params": self.params_editor.get_query_params() if hasattr(self.params_editor, 'get_query_params') else {},
            "body": None,
            "body_type": "none",
        }

        # Get body data
        if hasattr(self.body_editor, 'get_body'):
            try:
                body_data, body_type = self.body_editor.get_body()
                data["body"] = body_data
                data["body_type"] = body_type
            except:
                pass

        return data

    def update_unsaved_indicator(self):
        """Update the unsaved changes indicator."""
        if self.has_unsaved_changes:
            self.unsaved_indicator.setText("● Unsaved")
        else:
            self.unsaved_indicator.setText("")

    def save_collection_to_file(self):
        """Save the current request changes to the collection file."""
        if not self.current_request_item or not self.collection_file_path:
            QMessageBox.warning(self, "No Collection", "No collection file loaded to save to.")
            return

        if not self.has_unsaved_changes:
            return

        try:
            # Update the current request item with editor data
            self._update_request_from_editor()

            # Save collection to JSON file
            self._save_collection_json()

            # Update original data
            self.original_request_data = self._serialize_current_request()
            self.has_unsaved_changes = False
            self.update_unsaved_indicator()

            # Update tree to reflect changes
            self.populate_tree()

            self.status_text.append("✅ Collection saved successfully")
            QMessageBox.information(self, "Saved", "Collection saved successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Save Error", f"Failed to save collection: {str(e)}")
            self.status_text.append(f"❌ Save error: {str(e)}")

    def _update_request_from_editor(self):
        """Update the current request item from editor data."""
        if not self.current_request_item:
            return

        # Update name
        self.current_request_item.name = self.request_name_edit.text()

        # Ensure request exists
        if not self.current_request_item.request:
            self.current_request_item.request = PostmanRequest()

        request = self.current_request_item.request

        # Update method
        request.method = self.method_combo.currentText().upper()

        # Update URL (path + query params)
        if not request.url:
            request.url = PostmanUrl()

        # Update path
        path = self.path_edit.text().strip()
        if path:
            # Remove leading slash and split
            path = path.lstrip('/')
            request.url.path = [p for p in path.split('/') if p]
        else:
            request.url.path = []

        # Update query params
        query_params = self.params_editor.get_query_params() if hasattr(self.params_editor, 'get_query_params') else {}
        request.url.query = [{"key": k, "value": str(v), "disabled": False} for k, v in query_params.items()]

        # Update raw URL (reconstruct from components)
        # For now, we'll let Postman format handle the raw URL reconstruction
        # The raw URL will be reconstructed when the collection is saved

        # Update headers
        headers = self.headers_editor.get_headers() if hasattr(self.headers_editor, 'get_headers') else {}
        request.header = [PostmanHeader(key=k, value=str(v)) for k, v in headers.items()]

        # Update body
        if hasattr(self.body_editor, 'get_body'):
            try:
                body_data, body_type = self.body_editor.get_body()
                request.body = PostmanBody()

                if body_type == "raw" and body_data:
                    request.body.mode = "raw"
                    if isinstance(body_data, str):
                        request.body.raw = body_data
                    else:
                        request.body.raw = json.dumps(body_data, indent=2)
                elif body_type == "x-www-form-urlencoded" and body_data:
                    request.body.mode = "urlencoded"
                    request.body.urlencoded = [{"key": k, "value": str(v)} for k, v in body_data.items()]
                elif body_type == "form-data" and body_data:
                    request.body.mode = "formdata"
                    if isinstance(body_data, dict) and "data" in body_data:
                        request.body.formdata = [{"key": k, "value": str(v), "type": "text"} for k, v in body_data["data"].items()]
                elif body_type == "graphql" and body_data:
                    request.body.mode = "graphql"
                    if isinstance(body_data, dict):
                        request.body.graphql = body_data
                elif body_type == "binary" and body_data:
                    request.body.mode = "file"
                    if isinstance(body_data, dict) and "file_path" in body_data:
                        request.body.file = {"src": body_data["file_path"]}
                else:
                    request.body.mode = "raw"
                    request.body.raw = None
            except Exception as e:
                # If body editor fails, set empty body
                request.body = PostmanBody()
                request.body.mode = "raw"
                request.body.raw = None

    def _save_collection_json(self):
        """Save collection to JSON file."""
        if not self.collection_file_path:
            return

        # Convert collection to dict
        collection_dict = self._collection_to_dict(self.collection)

        # Write to file
        with open(self.collection_file_path, 'w', encoding='utf-8') as f:
            json.dump(collection_dict, f, indent=2, ensure_ascii=False)

    def _collection_to_dict(self, collection: PostmanCollection) -> dict:
        """Convert PostmanCollection to dictionary."""
        result = {
            "info": collection.info,
            "item": [self._item_to_dict(item) for item in collection.item]
        }

        if collection.variable:
            result["variable"] = collection.variable
        if collection.auth:
            result["auth"] = collection.auth
        if collection.event:
            result["event"] = [self._event_to_dict(e) for e in collection.event]

        return result

    def _item_to_dict(self, item: PostmanItem) -> dict:
        """Convert PostmanItem to dictionary."""
        result = {"name": item.name}

        if item.description:
            result["description"] = item.description

        if item.request:
            result["request"] = self._request_to_dict(item.request)

        if item.item:
            result["item"] = [self._item_to_dict(i) for i in item.item]

        if item.response:
            result["response"] = item.response

        if item.event:
            result["event"] = [self._event_to_dict(e) for e in item.event]

        if item.auth:
            result["auth"] = item.auth

        if item.variable:
            result["variable"] = item.variable

        return result

    def _request_to_dict(self, request: PostmanRequest) -> dict:
        """Convert PostmanRequest to dictionary."""
        result = {"method": request.method}

        if request.url:
            url_dict = {}
            if request.url.raw:
                url_dict["raw"] = request.url.raw
            if request.url.protocol:
                url_dict["protocol"] = request.url.protocol
            if request.url.host:
                url_dict["host"] = request.url.host
            if request.url.path:
                url_dict["path"] = request.url.path
            if request.url.query:
                url_dict["query"] = request.url.query
            if request.url.variable:
                url_dict["variable"] = request.url.variable
            result["url"] = url_dict

        if request.header:
            result["header"] = [
                {
                    "key": h.key,
                    "value": h.value,
                    "type": h.type,
                    "disabled": h.disabled
                }
                for h in request.header
            ]

        if request.body:
            body_dict = {"mode": request.body.mode}
            if request.body.raw is not None:
                body_dict["raw"] = request.body.raw
            if request.body.urlencoded:
                body_dict["urlencoded"] = request.body.urlencoded
            if request.body.formdata:
                body_dict["formdata"] = request.body.formdata
            if request.body.file:
                body_dict["file"] = request.body.file
            if request.body.graphql:
                body_dict["graphql"] = request.body.graphql
            if request.body.options:
                body_dict["options"] = request.body.options
            result["body"] = body_dict

        if request.description:
            result["description"] = request.description

        if request.auth:
            result["auth"] = request.auth

        return result

    def _event_to_dict(self, event: PostmanEvent) -> dict:
        """Convert PostmanEvent to dictionary."""
        return {
            "listen": event.listen,
            "script": event.script
        }

    def _load_body(self, body):
        """Load body into body editor."""
        mode = getattr(body, 'mode', 'raw') if hasattr(body, 'mode') else 'raw'

        if mode == "raw":
            raw = getattr(body, 'raw', None) if hasattr(body, 'raw') else None
            if raw:
                try:
                    # Try to parse as JSON
                    body_data = json.loads(raw)
                    self.body_editor.set_body(body_data, "raw")
                except:
                    self.body_editor.set_body(raw, "raw")
        elif mode == "urlencoded":
            urlencoded = getattr(body, 'urlencoded', []) if hasattr(body, 'urlencoded') else []
            form_data = {}
            for item in urlencoded:
                if isinstance(item, dict):
                    key = item.get("key", "")
                    value = item.get("value", "")
                    if key:
                        form_data[key] = value
            self.body_editor.set_body(form_data, "x-www-form-urlencoded")
        elif mode == "formdata":
            formdata = getattr(body, 'formdata', []) if hasattr(body, 'formdata') else []
            form_data = {"data": {}}
            for item in formdata:
                if isinstance(item, dict):
                    key = item.get("key", "")
                    value = item.get("value", "")
                    item_type = item.get("type", "text")
                    if key and item_type == "text":
                        form_data["data"][key] = value
            self.body_editor.set_body(form_data, "form-data")
        else:
            # Clear body
            self.body_editor.set_body(None, "none")

    def on_tree_context_menu(self, position):
        """Show context menu for tree items."""
        item = self.collection_tree.itemAt(position)
        if not item:
            return

        postman_item = item.data(0, Qt.ItemDataRole.UserRole)
        if not postman_item:
            return

        menu = QMenu(self)

        if postman_item.is_folder():
            run_folder_action = QAction("Run Folder", self)
            run_folder_action.triggered.connect(lambda: self.run_folder(postman_item))
            menu.addAction(run_folder_action)

            run_each_action = QAction("Run Each Request", self)
            run_each_action.triggered.connect(lambda: self.run_folder_each(postman_item))
            menu.addAction(run_each_action)
        else:
            run_request_action = QAction("Run Request", self)
            run_request_action.triggered.connect(lambda: self.run_single_request(postman_item))
            menu.addAction(run_request_action)

        menu.exec(self.collection_tree.mapToGlobal(position))

    def run_folder(self, folder_item: PostmanItem):
        """Show run configuration for folder."""
        requests = folder_item.get_all_requests()
        if not requests:
            QMessageBox.warning(self, "No Requests", "This folder contains no requests.")
            return

        # Store current folder
        self.current_folder_item = folder_item

        # Update run configuration tab
        self.run_config_tab.set_folder(folder_item)

        # Show and activate run config tab in sidebar
        self.sidebar_tabs.setTabVisible(self.run_config_tab_index, True)
        self.sidebar_tabs.setCurrentIndex(self.run_config_tab_index)

        # Show run config view in main area
        self.main_stack.setTabVisible(1, True)
        self.main_stack.setCurrentIndex(1)

        # Enable run button
        self.run_folder_btn.setEnabled(True)

    def update_folder_selection(self, folder_item: Optional[PostmanItem]):
        """Update folder selection (called when user selects different folder)."""
        if folder_item and folder_item.is_folder():
            # If it's a different folder, update the run config
            if folder_item != self.current_folder_item:
                self.run_folder(folder_item)
        else:
            # If not a folder, hide run config
            if self.current_folder_item:
                self.main_stack.setTabVisible(1, False)
                self.main_stack.setCurrentIndex(0)
                self.sidebar_tabs.setTabVisible(self.run_config_tab_index, False)
                self.current_folder_item = None

    def run_folder_each(self, folder_item: PostmanItem):
        """Run each request in folder individually."""
        requests = folder_item.get_all_requests()
        if not requests:
            QMessageBox.warning(self, "No Requests", "This folder contains no requests.")
            return

        # Run each request one by one (sequential)
        self.run_requests(requests, sequential=True)

    def run_single_request(self, request_item: PostmanItem):
        """Run a single request."""
        self.run_requests([request_item], sequential=False)

    def run_current_request(self):
        """Run the currently loaded request."""
        if not self.current_request_item:
            QMessageBox.warning(self, "No Request", "Please select a request first.")
            return

        self.run_requests([self.current_request_item], sequential=False)

    def run_selected_folder_requests(self):
        """Run selected requests from folder configuration."""
        if not self.run_config_tab or not self.current_folder_item:
            return

        selected_requests = self.run_config_tab.get_selected_requests()
        if not selected_requests:
            QMessageBox.warning(self, "No Selection", "Please select at least one request.")
            return

        # Get sequential mode
        sequential = self.sequential_radio.isChecked()

        # Run requests
        self.run_requests(selected_requests, sequential)

    def run_requests(self, request_items: list[PostmanItem], sequential: bool = False):
        """Run multiple requests."""
        selected_users = self.get_selected_users()
        if not selected_users:
            QMessageBox.warning(self, "No Selection", "Please select users for testing.")
            return

        # Check resources - use override if enabled, otherwise use settings
        if self.override_thread_checkbox.isChecked():
            thread_pool_size = self.thread_pool_override_spin.value()
        else:
            thread_pool_size = self.settings.default_thread_pool_size
        is_safe, warning = self.resource_monitor.check_thread_pool_size(thread_pool_size)

        if warning and warning.level == "critical":
            dialog = ResourceWarningDialog([warning], self)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

        # Convert Postman requests to Endpoints
        collection_vars = {}
        if self.collection and self.collection.variable:
            for var in self.collection.variable:
                if isinstance(var, dict):
                    key = var.get("key", "")
                    value = var.get("value", "")
                    if key:
                        collection_vars[key] = value

        endpoints = []
        for req_item in request_items:
            try:
                endpoint = PostmanConverter.convert_request(
                    req_item,
                    self.settings.base_url,
                    collection_vars,
                )
                endpoints.append(endpoint)
            except Exception as e:
                self.status_text.append(f"❌ Error converting request {req_item.name}: {str(e)}")

        if not endpoints:
            QMessageBox.warning(self, "No Endpoints", "No valid endpoints to run.")
            return

        # Initialize test runner with environment variables
        env_vars = {}
        if self.main_window and hasattr(self.main_window, 'config_panel'):
            env_vars = self.main_window.config_panel.get_env_variables()
        test_runner = TestRunner(env_variables=env_vars)

        # Start worker thread
        self.worker = RunnerWorker(test_runner, endpoints, selected_users, thread_pool_size, sequential)
        self.worker.progress.connect(self.on_progress)
        self.worker.finished.connect(self.on_finished)

        self.run_request_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        total = len(endpoints) * len(selected_users)
        self.progress_bar.setMaximum(total)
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
        self.run_request_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        # Check if stopped
        stop_signal = StopSignal()
        if stop_signal.is_stopped():
            self.status_text.append(f"\n⚠️ Operation stopped by user")
            stop_signal.reset()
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

        # Export results
        export_format = ExportFormat(self.settings.default_export_format)
        if export_format != ExportFormat.PREVIEW:
            try:
                export_info = self.result_handler.export(results, export_format)
                self.status_text.append(f"📁 Exported results: {export_info}")
            except Exception as e:
                self.status_text.append(f"❌ Export error: {str(e)}")

        # Emit signal
        self.tests_completed.emit(results)

    def create_new_request(self):
        """Create a new request."""
        # For now, just clear the editor
        self.current_request_item = None
        self.request_name_edit.clear()
        self.method_combo.setCurrentIndex(0)
        self.path_edit.clear()
        self.headers_editor.set_headers({})
        self.params_editor.set_query_params({})
        self.params_editor.set_url_params({})
        self.body_editor.set_body(None, "none")
        self.update_preview_url()
        self.run_request_btn.setEnabled(True)

    def create_new_folder(self):
        """Create a new folder."""
        # TODO: Implement folder creation
        QMessageBox.information(self, "Info", "Folder creation will be implemented soon.")

    def add_users(self, users: list[User]):
        """Add users to the list."""
        logged_in_users = [u for u in users if u.is_logged_in()]
        self.users = logged_in_users
        self.user_sidebar.add_users(self.users)
        # Update console with available users
        self.console_logs.set_available_users(logged_in_users)
        self.run_request_btn.setEnabled(self.user_sidebar.has_users())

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
                self.run_request_btn.setEnabled(True)
                self.status_text.append(f"✅ Refreshed: Found {len(logged_in_users)} logged-in users")
            else:
                self.users = []
                self.user_sidebar.add_users([])
                # Update console with empty users
                self.console_logs.set_available_users([])
                self.run_request_btn.setEnabled(False)
                self.status_text.append("⚠️ No logged-in users found in Login tab")

    def get_selected_users(self) -> list[User]:
        """Get selected users."""
        return self.user_sidebar.get_selected_users()

    def save_config(self):
        """Save runner configuration."""
        config = {
            "collection_file_path": self.collection_file_path,
        }
        self.config_manager.save_runner_config(config)

    def load_config(self):
        """Load runner configuration."""
        config = self.config_manager.load_runner_config()
        if config:
            if "collection_file_path" in config:
                self.collection_file_path = config["collection_file_path"]
                # Auto-load the collection if it still exists
                self.auto_load_last_collection()

    def update_collection_variables(self):
        """Update the collection variables table display."""
        if not hasattr(self, 'collection_vars_table'):
            return

        # Clear existing rows
        self.collection_vars_table.setRowCount(0)

        if not self.collection or not self.collection.variable:
            return

        # Populate table with collection variables
        for var in self.collection.variable:
            if isinstance(var, dict):
                key = var.get("key", "")
                value = var.get("value", "")
                enabled = var.get("enabled", True)

                if key:  # Only show enabled variables or all if enabled status not specified
                    row = self.collection_vars_table.rowCount()
                    self.collection_vars_table.insertRow(row)

                    # Variable name
                    key_item = QTableWidgetItem(key)
                    self.collection_vars_table.setItem(row, 0, key_item)

                    # Variable value
                    value_item = QTableWidgetItem(str(value) if value is not None else "")
                    if not enabled:
                        # Gray out disabled variables
                        if self.is_dark_mode:
                            value_item.setForeground(QBrush(QColor(100, 100, 100)))
                        else:
                            value_item.setForeground(QBrush(QColor(150, 150, 150)))
                    self.collection_vars_table.setItem(row, 1, value_item)

    def update_global_headers(self):
        """Update global headers in headers editor when settings change."""
        if hasattr(self, 'headers_editor'):
            global_headers = {}
            if self.main_window and hasattr(self.main_window, 'config_panel'):
                global_headers = self.main_window.config_panel.get_global_headers()
            self.headers_editor.set_global_headers(global_headers)
    
    def update_settings(self, settings: AppSettings):
        """Update settings."""
        self.settings = settings
        self.result_handler = ResultHandler(settings.results_directory)
        # Update preview URL when settings change (e.g., base_url)
        self.update_preview_url()
        # Update global headers in headers editor
        self.update_global_headers()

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

    def _get_collection_vars(self) -> dict:
        """Get collection variables as a dictionary."""
        collection_vars = {}
        if hasattr(self, 'collection') and self.collection and self.collection.variable:
            for var in self.collection.variable:
                if isinstance(var, dict):
                    key = var.get("key", "")
                    value = var.get("value", "")
                    enabled = var.get("enabled", True)
                    if key and enabled:
                        collection_vars[key] = value
        return collection_vars

    def _resolve_collection_variables(self, text: str) -> str:
        """Resolve collection variables in format {{variable_name}}."""
        if not text or not isinstance(text, str):
            return text

        collection_vars = self._get_collection_vars()
        if not collection_vars:
            return text

        import re
        # Pattern to match {{variable_name}}
        pattern = r'\{\{([^}]+)\}\}'

        def replace_var(match):
            var_name = match.group(1).strip()
            value = collection_vars.get(var_name)
            if value is not None:
                return str(value)
            # Variable not found - return original
            return match.group(0)

        return re.sub(pattern, replace_var, text)

    def update_preview_url(self):
        """Update the preview URL display (both unresolved and final)."""
        if not hasattr(self, 'preview_url_edit') or not self.preview_url_edit:
            return

        try:
            # Base URL always comes from Settings Config
            base_url = self.settings.base_url.rstrip('/')
            path = self.path_edit.text().strip()

            # Build unresolved URL (original, with variables and placeholders)
            # Always use base_url from settings, even if path contains collection variables
            unresolved_path = path
            if unresolved_path:
                # Always combine with base URL from settings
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

            # Build final URL (with collection variables and URL params replaced, then cleaned)
            # Base URL always comes from Settings Config
            if path:
                # First resolve collection variables in the path only
                final_path = self._resolve_collection_variables(path)

                # Get URL params and replace in path
                url_params = self.params_editor.get_url_params() if hasattr(self.params_editor, 'get_url_params') else {}
                # Replace both :paramName and {paramName} formats
                for key, value in url_params.items():
                    if value and str(value).strip():
                        # Replace with actual value
                        final_path = final_path.replace(f":{key}", str(value))
                        final_path = final_path.replace(f"{{{key}}}", str(value))

                # Always use base_url from settings, combine with resolved path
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

