"""Configuration panel widget."""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QComboBox,
    QGroupBox,
    QPushButton,
    QDialog,
    QTextEdit,
    QFrame,
    QApplication,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
)
from PyQt6.QtCore import pyqtSignal, QTimer, Qt, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont, QPalette

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import AppSettings
from utils.resource_monitor import ResourceMonitor
from utils.config_manager import ConfigManager
from core.stop_signal import StopSignal


class CollapsibleSection(QWidget):
    """Modern collapsible section widget."""
    
    def __init__(self, title: str, parent=None, expanded: bool = True):
        """Initialize collapsible section.
        
        Args:
            title: Section title
            parent: Parent widget
            expanded: Whether section is expanded by default
        """
        super().__init__(parent)
        self.is_expanded = expanded
        self.is_dark_mode = self._detect_dark_mode()
        self.init_ui(title)
        if not expanded:
            self.toggle()  # Toggle to collapsed state
    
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
    
    def init_ui(self, title: str):
        """Initialize UI."""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setLayout(layout)
        
        # Header frame with clickable area
        header_frame = QFrame()
        # Initial style for expanded state (default) - dark mode aware
        if self.is_dark_mode:
            header_style = """
                QFrame {
                    background-color: #2d2d30;
                    border: 1px solid #3c3c3c;
                    border-bottom: none;
                    border-bottom-left-radius: 0;
                    border-bottom-right-radius: 0;
                    border-top-left-radius: 6px;
                    border-top-right-radius: 6px;
                    padding: 4px 6px;
                }
                QFrame:hover {
                    background-color: #3c3c3c;
                }
            """
        else:
            header_style = """
                QFrame {
                    background-color: #f8f9fa;
                    border: 1px solid #dee2e6;
                    border-bottom: none;
                    border-bottom-left-radius: 0;
                    border-bottom-right-radius: 0;
                    border-top-left-radius: 6px;
                    border-top-right-radius: 6px;
                    padding: 4px 6px;
                }
                QFrame:hover {
                    background-color: #e9ecef;
                }
            """
        header_frame.setStyleSheet(header_style)
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(6, 4, 6, 4)  # Reduced padding
        header_layout.setSpacing(6)  # Reduced spacing
        
        # Title label
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(9)  # Reduced from 10 to 9
        title_label.setFont(title_font)
        if self.is_dark_mode:
            title_label.setStyleSheet("color: #cccccc;")
        else:
            title_label.setStyleSheet("color: #212529;")
        
        # Chevron icon (using text for simplicity)
        self.chevron_label = QLabel("▼")
        if self.is_dark_mode:
            self.chevron_label.setStyleSheet("color: #858585; font-size: 10px;")  # Reduced from 12px
        else:
            self.chevron_label.setStyleSheet("color: #6c757d; font-size: 10px;")  # Reduced from 12px
        self.chevron_label.setFixedWidth(16)  # Reduced from 20
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.chevron_label)
        
        header_frame.setLayout(header_layout)
        
        # Store reference to header frame for styling updates
        self.header_frame = header_frame
        
        # Make header clickable - create a custom mousePressEvent handler
        def header_click(event):
            self.toggle()
        
        header_frame.mousePressEvent = header_click
        title_label.mousePressEvent = header_click
        self.chevron_label.mousePressEvent = header_click
        
        # Enable mouse tracking for hover effect
        header_frame.setCursor(Qt.CursorShape.PointingHandCursor)
        title_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chevron_label.setCursor(Qt.CursorShape.PointingHandCursor)
        
        layout.addWidget(header_frame)
        
        # Content frame (collapsible) - dark mode aware
        self.content_frame = QFrame()
        if self.is_dark_mode:
            content_style = """
                QFrame {
                    background-color: #1e1e1e;
                    border: 1px solid #3c3c3c;
                    border-top: none;
                    border-top-left-radius: 0;
                    border-top-right-radius: 0;
                    border-bottom-left-radius: 6px;
                    border-bottom-right-radius: 6px;
                    padding: 12px;
                }
            """
        else:
            content_style = """
                QFrame {
                    background-color: #ffffff;
                    border: 1px solid #dee2e6;
                    border-top: none;
                    border-top-left-radius: 0;
                    border-top-right-radius: 0;
                    border-bottom-left-radius: 6px;
                    border-bottom-right-radius: 6px;
                    padding: 12px;
                }
            """
        self.content_frame.setStyleSheet(content_style)
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(8)
        self.content_frame.setLayout(self.content_layout)
        
        layout.addWidget(self.content_frame)
    
    def toggle(self):
        """Toggle expand/collapse state."""
        self.is_expanded = not self.is_expanded
        
        if self.is_expanded:
            self.content_frame.show()
            self.chevron_label.setText("▼")
            # Update header border radius when expanded - dark mode aware
            if self.header_frame:
                if self.is_dark_mode:
                    header_style = """
                        QFrame {
                            background-color: #2d2d30;
                            border: 1px solid #3c3c3c;
                            border-bottom: none;
                            border-bottom-left-radius: 0;
                            border-bottom-right-radius: 0;
                            border-top-left-radius: 6px;
                            border-top-right-radius: 6px;
                            padding: 4px 6px;
                        }
                        QFrame:hover {
                            background-color: #3c3c3c;
                        }
                    """
                else:
                    header_style = """
                        QFrame {
                            background-color: #f8f9fa;
                            border: 1px solid #dee2e6;
                            border-bottom: none;
                            border-bottom-left-radius: 0;
                            border-bottom-right-radius: 0;
                            border-top-left-radius: 6px;
                            border-top-right-radius: 6px;
                            padding: 4px 6px;
                        }
                        QFrame:hover {
                            background-color: #e9ecef;
                        }
                    """
                self.header_frame.setStyleSheet(header_style)
            # Update content frame border - dark mode aware
            if self.is_dark_mode:
                content_style = """
                    QFrame {
                        background-color: #1e1e1e;
                        border: 1px solid #3c3c3c;
                        border-top: none;
                        border-top-left-radius: 0;
                        border-top-right-radius: 0;
                        border-bottom-left-radius: 6px;
                        border-bottom-right-radius: 6px;
                        padding: 12px;
                    }
                """
            else:
                content_style = """
                    QFrame {
                        background-color: #ffffff;
                        border: 1px solid #dee2e6;
                        border-top: none;
                        border-top-left-radius: 0;
                        border-top-right-radius: 0;
                        border-bottom-left-radius: 6px;
                        border-bottom-right-radius: 6px;
                        padding: 12px;
                    }
                """
            self.content_frame.setStyleSheet(content_style)
        else:
            self.content_frame.hide()
            self.chevron_label.setText("▶")
            # Update header border radius when collapsed - dark mode aware
            if self.header_frame:
                if self.is_dark_mode:
                    header_style = """
                        QFrame {
                            background-color: #2d2d30;
                            border: 1px solid #3c3c3c;
                            border-radius: 6px;
                            padding: 4px 6px;
                        }
                        QFrame:hover {
                            background-color: #3c3c3c;
                        }
                    """
                else:
                    header_style = """
                        QFrame {
                            background-color: #f8f9fa;
                            border: 1px solid #dee2e6;
                            border-radius: 6px;
                            padding: 4px 6px;
                        }
                        QFrame:hover {
                            background-color: #e9ecef;
                        }
                    """
                self.header_frame.setStyleSheet(header_style)
    
    def add_widget(self, widget: QWidget):
        """Add widget to content area."""
        self.content_layout.addWidget(widget)
    
    def add_layout(self, layout):
        """Add layout to content area."""
        self.content_layout.addLayout(layout)


class KeyValueTableEditor(QWidget):
    """Key-value table editor with JSON bulk edit support."""
    
    data_changed = pyqtSignal()
    
    def __init__(self, parent=None, placeholder_key="key", placeholder_value="value"):
        """Initialize key-value table editor.
        
        Args:
            parent: Parent widget
            placeholder_key: Placeholder text for key column
            placeholder_value: Placeholder text for value column
        """
        super().__init__(parent)
        self.placeholder_key = placeholder_key
        self.placeholder_value = placeholder_value
        self.is_dark_mode = self._detect_dark_mode()
        self.init_ui()
    
    def _detect_dark_mode(self) -> bool:
        """Detect if system is in dark mode."""
        try:
            app = QApplication.instance()
            if app:
                palette = app.palette()
                bg_color = palette.color(QPalette.ColorRole.Window)
                return bg_color.lightness() < 128
        except:
            pass
        return False
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.setLayout(layout)
        
        # Toolbar with buttons
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(0, 0, 0, 0)
        
        add_btn = QPushButton("➕ Add")
        add_btn.setMaximumWidth(80)
        add_btn.clicked.connect(self.add_row)
        
        remove_btn = QPushButton("➖ Remove")
        remove_btn.setMaximumWidth(100)
        remove_btn.clicked.connect(self.remove_selected_row)
        
        json_btn = QPushButton("📝 JSON Editor")
        json_btn.setMaximumWidth(120)
        json_btn.clicked.connect(self.toggle_json_editor)
        
        toolbar.addWidget(add_btn)
        toolbar.addWidget(remove_btn)
        toolbar.addStretch()
        toolbar.addWidget(json_btn)
        layout.addLayout(toolbar)
        
        # Table widget
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Key", "Value"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setMinimumHeight(150)
        
        # Style table based on dark mode (including smaller scrollbars)
        if self.is_dark_mode:
            self.table.setStyleSheet("""
                QTableWidget {
                    background-color: #252526;
                    border: 1px solid #3c3c3c;
                    border-radius: 4px;
                    color: #cccccc;
                    gridline-color: #3c3c3c;
                }
                QTableWidget::item {
                    padding: 4px;
                }
                QTableWidget::item:selected {
                    background-color: #0078d4;
                    color: #ffffff;
                }
                QHeaderView::section {
                    background-color: #2d2d30;
                    color: #cccccc;
                    padding: 6px;
                    border: none;
                    border-bottom: 1px solid #3c3c3c;
                }
                QScrollBar:vertical {
                    width: 8px;
                    background: transparent;
                }
                QScrollBar::handle:vertical {
                    background: #858585;
                    min-height: 20px;
                    border-radius: 4px;
                }
                QScrollBar::handle:vertical:hover {
                    background: #a0a0a0;
                }
                QScrollBar:horizontal {
                    height: 8px;
                    background: transparent;
                }
                QScrollBar::handle:horizontal {
                    background: #858585;
                    min-width: 20px;
                    border-radius: 4px;
                }
                QScrollBar::handle:horizontal:hover {
                    background: #a0a0a0;
                }
            """)
        else:
            self.table.setStyleSheet("""
                QTableWidget {
                    background-color: #ffffff;
                    border: 1px solid #ced4da;
                    border-radius: 4px;
                    gridline-color: #dee2e6;
                }
                QTableWidget::item {
                    padding: 4px;
                }
                QTableWidget::item:selected {
                    background-color: #0d6efd;
                    color: #ffffff;
                }
                QHeaderView::section {
                    background-color: #f8f9fa;
                    color: #212529;
                    padding: 6px;
                    border: none;
                    border-bottom: 1px solid #dee2e6;
                }
                QScrollBar:vertical {
                    width: 8px;
                    background: transparent;
                }
                QScrollBar::handle:vertical {
                    background: #c0c0c0;
                    min-height: 20px;
                    border-radius: 4px;
                }
                QScrollBar::handle:vertical:hover {
                    background: #a0a0a0;
                }
                QScrollBar:horizontal {
                    height: 8px;
                    background: transparent;
                }
                QScrollBar::handle:horizontal {
                    background: #c0c0c0;
                    min-width: 20px;
                    border-radius: 4px;
                }
                QScrollBar::handle:horizontal:hover {
                    background: #a0a0a0;
                }
            """)
        
        # Connect cell changed signal
        self.table.cellChanged.connect(self.on_cell_changed)
        
        layout.addWidget(self.table)
        
        # JSON editor (hidden by default)
        self.json_editor = QTextEdit()
        self.json_editor.setPlaceholderText('{\n  "key1": "value1",\n  "key2": "value2"\n}')
        self.json_editor.setMinimumHeight(100)
        self.json_editor.setVisible(False)
        
        if self.is_dark_mode:
            self.json_editor.setStyleSheet("""
                QTextEdit {
                    background-color: #252526;
                    border: 1px solid #3c3c3c;
                    border-radius: 4px;
                    padding: 8px;
                    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                    font-size: 11px;
                    color: #cccccc;
                }
                QTextEdit:focus {
                    border: 2px solid #0078d4;
                    background-color: #1e1e1e;
                }
            """)
        else:
            self.json_editor.setStyleSheet("""
                QTextEdit {
                    background-color: #ffffff;
                    border: 1px solid #ced4da;
                    border-radius: 4px;
                    padding: 8px;
                    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
                    font-size: 11px;
                }
                QTextEdit:focus {
                    border: 2px solid #0d6efd;
                    background-color: #f8f9ff;
                }
            """)
        
        self.json_editor.textChanged.connect(self.on_json_changed)
        layout.addWidget(self.json_editor)
        
        self.json_mode = False
    
    def add_row(self):
        """Add a new row to the table."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        
        key_item = QTableWidgetItem("")
        key_item.setFlags(key_item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 0, key_item)
        
        value_item = QTableWidgetItem("")
        value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 1, value_item)
        
        self.table.editItem(key_item)
        self.data_changed.emit()
    
    def remove_selected_row(self):
        """Remove selected row(s) from the table."""
        current_row = self.table.currentRow()
        if current_row >= 0:
            self.table.removeRow(current_row)
            self.data_changed.emit()
    
    def toggle_json_editor(self):
        """Toggle between table and JSON editor."""
        self.json_mode = not self.json_mode
        
        if self.json_mode:
            # Switch to JSON mode - convert table to JSON
            # Get current data from table (not JSON, to ensure we have latest table state)
            data = {}
            for row in range(self.table.rowCount()):
                key_item = self.table.item(row, 0)
                value_item = self.table.item(row, 1)
                if key_item and value_item:
                    key = key_item.text().strip()
                    value = value_item.text().strip()
                    if key:  # Only add non-empty keys
                        data[key] = value
            import json
            self.json_editor.setPlainText(json.dumps(data, indent=2))
            self.table.setVisible(False)
            self.json_editor.setVisible(True)
        else:
            # Switch to table mode - convert JSON to table
            # Load JSON into table (this will update table with JSON content)
            self.load_from_json()
            self.table.setVisible(True)
            self.json_editor.setVisible(False)
    
    def on_cell_changed(self, row, column):
        """Handle cell change in table."""
        if not self.json_mode:
            self.data_changed.emit()
            # Sync JSON editor even when in table mode (for when user switches to JSON mode)
            # This ensures JSON editor always reflects current table state
            import json
            data = self.get_data()
            self.json_editor.setPlainText(json.dumps(data, indent=2))
    
    def on_json_changed(self):
        """Handle JSON editor change."""
        if self.json_mode:
            self.data_changed.emit()
            # Sync table even when in JSON mode (for when user switches to table mode)
            # This ensures table always reflects current JSON state
            self.load_from_json_silent()
    
    def get_data(self) -> dict:
        """Get data as dictionary."""
        if self.json_mode:
            # Get from JSON editor
            import json
            json_text = self.json_editor.toPlainText().strip()
            if json_text:
                try:
                    data = json.loads(json_text)
                    if isinstance(data, dict):
                        return data
                except json.JSONDecodeError:
                    pass
            return {}
        else:
            # Get from table
            data = {}
            for row in range(self.table.rowCount()):
                key_item = self.table.item(row, 0)
                value_item = self.table.item(row, 1)
                if key_item and value_item:
                    key = key_item.text().strip()
                    value = value_item.text().strip()
                    if key:  # Only add non-empty keys
                        data[key] = value
            return data
    
    def set_data(self, data: dict):
        """Set data from dictionary."""
        if not data:
            data = {}
        
        # Ensure data is a dictionary
        if not isinstance(data, dict):
            print(f"[KeyValueTableEditor] Warning: set_data received non-dict: {type(data)}")
            data = {}
        
        print(f"[KeyValueTableEditor] Setting data: {len(data)} items")  # Debug
        
        # Clear table
        self.table.setRowCount(0)
        
        # Populate table
        for key, value in data.items():
            row = self.table.rowCount()
            self.table.insertRow(row)
            
            key_item = QTableWidgetItem(str(key))
            key_item.setFlags(key_item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 0, key_item)
            
            value_item = QTableWidgetItem(str(value))
            value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 1, value_item)
        
        print(f"[KeyValueTableEditor] Table populated with {self.table.rowCount()} rows")  # Debug
        
        # Update JSON editor if in JSON mode
        if self.json_mode:
            import json
            self.json_editor.setPlainText(json.dumps(data, indent=2))
    
    def load_from_json(self):
        """Load data from JSON editor to table."""
        self.load_from_json_silent()
    
    def load_from_json_silent(self):
        """Load data from JSON editor to table without triggering data_changed or infinite loops."""
        import json
        json_text = self.json_editor.toPlainText().strip()
        if json_text:
            try:
                data = json.loads(json_text)
                if isinstance(data, dict):
                    # Temporarily disable signals to prevent infinite loop and data_changed emission
                    self.table.blockSignals(True)
                    self.json_editor.blockSignals(True)
                    
                    # Clear table
                    self.table.setRowCount(0)
                    
                    # Populate table
                    for key, value in data.items():
                        row = self.table.rowCount()
                        self.table.insertRow(row)
                        
                        key_item = QTableWidgetItem(str(key))
                        key_item.setFlags(key_item.flags() | Qt.ItemFlag.ItemIsEditable)
                        self.table.setItem(row, 0, key_item)
                        
                        value_item = QTableWidgetItem(str(value))
                        value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
                        self.table.setItem(row, 1, value_item)
                    
                    # Re-enable signals
                    self.table.blockSignals(False)
                    self.json_editor.blockSignals(False)
            except json.JSONDecodeError:
                # Re-enable signals even on error
                self.table.blockSignals(False)
                self.json_editor.blockSignals(False)
                pass


class ConfigPanel(QWidget):
    """Configuration panel for global settings."""

    settings_changed = pyqtSignal(AppSettings)
    stop_requested = pyqtSignal()
    toggle_requested = pyqtSignal()

    def __init__(self, settings: AppSettings, parent=None):
        """Initialize config panel."""
        super().__init__(parent)
        self.settings = settings
        self.resource_monitor = ResourceMonitor()
        self.stop_signal = StopSignal()
        self.config_manager = ConfigManager()
        self.is_dark_mode = self._detect_dark_mode()
        self._is_loading = False  # Flag to prevent saving during initial load
        self.init_ui()
        self.start_resource_monitoring()
        self.load_config()
    
    def _detect_dark_mode(self) -> bool:
        """Detect if system is in dark mode."""
        try:
            app = QApplication.instance()
            if app:
                palette = app.palette()
                bg_color = palette.color(QPalette.ColorRole.Window)
                return bg_color.lightness() < 128
        except:
            pass
        return False

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        self.setLayout(layout)

        # Header with title and toggle button
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 8)
        
        title_label = QLabel("Settings")
        title_font = QFont()
        title_font.setBold(True)
        title_font.setPointSize(11)
        title_label.setFont(title_font)
        
        # Small toggle button
        self.toggle_btn = QPushButton("◀")
        self.toggle_btn.setMaximumSize(24, 24)
        self.toggle_btn.setToolTip("Hide Settings Panel (Ctrl+S)")
        self.toggle_btn.clicked.connect(self.toggle_requested.emit)
        
        # Style the toggle button
        is_dark = self._detect_dark_mode()
        if is_dark:
            self.toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #2d2d30;
                    border: 1px solid #3c3c3c;
                    border-radius: 4px;
                    color: #cccccc;
                    font-size: 10px;
                }
                QPushButton:hover {
                    background-color: #3c3c3c;
                    border: 1px solid #0078d4;
                }
                QPushButton:pressed {
                    background-color: #1e1e1e;
                }
            """)
        else:
            self.toggle_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f8f9fa;
                    border: 1px solid #dee2e6;
                    border-radius: 4px;
                    color: #6c757d;
                    font-size: 10px;
                }
                QPushButton:hover {
                    background-color: #e9ecef;
                    border: 1px solid #0d6efd;
                }
                QPushButton:pressed {
                    background-color: #dee2e6;
                }
            """)
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.toggle_btn)
        layout.addLayout(header_layout)

        # Base URL
        url_group = QGroupBox("Base URL")
        url_layout = QVBoxLayout()
        self.base_url_edit = QLineEdit(self.settings.base_url)
        self.base_url_edit.editingFinished.connect(self.on_settings_changed)
        url_layout.addWidget(self.base_url_edit)
        url_group.setLayout(url_layout)
        layout.addWidget(url_group)

        # API Endpoints
        endpoints_group = QGroupBox("API Endpoints")
        endpoints_layout = QVBoxLayout()
        
        register_layout = QHBoxLayout()
        register_layout.addWidget(QLabel("Register Endpoint:"))
        self.register_endpoint_edit = QLineEdit(self.settings.register_endpoint)
        self.register_endpoint_edit.setPlaceholderText("/user/register")
        self.register_endpoint_edit.editingFinished.connect(self.on_settings_changed)
        register_layout.addWidget(self.register_endpoint_edit)
        endpoints_layout.addLayout(register_layout)
        
        login_layout = QHBoxLayout()
        login_layout.addWidget(QLabel("Login Endpoint:"))
        self.login_endpoint_edit = QLineEdit(self.settings.login_endpoint)
        self.login_endpoint_edit.setPlaceholderText("/user/login")
        self.login_endpoint_edit.editingFinished.connect(self.on_settings_changed)
        login_layout.addWidget(self.login_endpoint_edit)
        endpoints_layout.addLayout(login_layout)
        
        endpoints_group.setLayout(endpoints_layout)
        layout.addWidget(endpoints_group)

        # Environment Variables (for {env.*} usage) - Modern Collapsible with Table
        env_section = CollapsibleSection("🔐 Environment Variables")
        env_info_label = QLabel("Use in API tests as: {env.variable_name}")
        is_dark = env_section.is_dark_mode
        if is_dark:
            env_info_style = """
                QLabel {
                    color: #858585;
                    font-size: 11px;
                    padding: 6px;
                    background-color: #2d2d30;
                    border-radius: 4px;
                    border: 1px solid #3c3c3c;
                }
            """
        else:
            env_info_style = """
                QLabel {
                    color: #6c757d;
                    font-size: 11px;
                    padding: 6px;
                    background-color: #f8f9fa;
                    border-radius: 4px;
                    border: 1px solid #e9ecef;
                }
            """
        env_info_label.setStyleSheet(env_info_style)
        env_info_label.setWordWrap(True)
        env_section.add_widget(env_info_label)
        
        # Use table editor instead of text edit
        self.env_vars_editor = KeyValueTableEditor()
        self.env_vars_editor.data_changed.connect(self.on_settings_changed)
        env_section.add_widget(self.env_vars_editor)
        layout.addWidget(env_section)

        # Global Headers (applies to all requests) - Modern Collapsible with Table
        headers_section = CollapsibleSection("📋 Global Headers")
        headers_info_label = QLabel("Supports variables: {env.*} and {user_auth.*}")
        is_dark_headers = headers_section.is_dark_mode
        if is_dark_headers:
            headers_info_style = """
                QLabel {
                    color: #858585;
                    font-size: 11px;
                    padding: 6px;
                    background-color: #2d2d30;
                    border-radius: 4px;
                    border: 1px solid #3c3c3c;
                }
            """
        else:
            headers_info_style = """
                QLabel {
                    color: #6c757d;
                    font-size: 11px;
                    padding: 6px;
                    background-color: #f8f9fa;
                    border-radius: 4px;
                    border: 1px solid #e9ecef;
                }
            """
        headers_info_label.setStyleSheet(headers_info_style)
        headers_info_label.setWordWrap(True)
        headers_section.add_widget(headers_info_label)
        
        # Use table editor instead of text edit
        self.global_headers_editor = KeyValueTableEditor()
        self.global_headers_editor.data_changed.connect(self.on_settings_changed)
        headers_section.add_widget(self.global_headers_editor)
        layout.addWidget(headers_section)

        # Thread Pool Size
        thread_group = QGroupBox("Thread Pool Size")
        thread_layout = QVBoxLayout()
        thread_input_layout = QHBoxLayout()

        self.thread_pool_spin = QSpinBox()
        self.thread_pool_spin.setMinimum(1)
        self.thread_pool_spin.setMaximum(100)
        self.thread_pool_spin.setValue(self.settings.default_thread_pool_size)
        self.thread_pool_spin.valueChanged.connect(self.on_thread_pool_changed)

        self.auto_suggest_btn = QPushButton("Auto Suggest")
        self.auto_suggest_btn.clicked.connect(self.auto_suggest_thread_pool)

        thread_input_layout.addWidget(self.thread_pool_spin)
        thread_input_layout.addWidget(self.auto_suggest_btn)
        thread_layout.addLayout(thread_input_layout)

        self.thread_pool_warning = QLabel("")
        self.thread_pool_warning.setWordWrap(True)
        self.thread_pool_warning.setStyleSheet("color: orange;")
        thread_layout.addWidget(self.thread_pool_warning)

        thread_group.setLayout(thread_layout)
        layout.addWidget(thread_group)

        # Export Format
        export_group = QGroupBox("Export Format")
        export_layout = QVBoxLayout()
        self.export_format_combo = QComboBox()
        self.export_format_combo.addItems(["preview", "separate", "merged"])
        self.export_format_combo.setCurrentText(self.settings.default_export_format)
        self.export_format_combo.currentTextChanged.connect(self.on_settings_changed)
        export_layout.addWidget(self.export_format_combo)
        export_group.setLayout(export_layout)
        layout.addWidget(export_group)

        # Resource Monitor
        resource_group = QGroupBox("System Resources")
        resource_layout = QVBoxLayout()

        self.cpu_label = QLabel("CPU: --%")
        self.memory_label = QLabel("Memory: --%")
        self.resource_warning_label = QLabel("")
        self.resource_warning_label.setWordWrap(True)
        self.resource_warning_label.setStyleSheet("color: red;")

        resource_layout.addWidget(self.cpu_label)
        resource_layout.addWidget(self.memory_label)
        resource_layout.addWidget(self.resource_warning_label)

        resource_group.setLayout(resource_layout)
        layout.addWidget(resource_group)

        # Emergency Stop Button
        stop_group = QGroupBox("Emergency Control")
        stop_layout = QVBoxLayout()
        self.stop_btn = QPushButton("🛑 STOP ALL OPERATIONS")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:pressed {
                background-color: #bd2130;
            }
        """)
        self.stop_btn.clicked.connect(self.on_stop_clicked)
        stop_layout.addWidget(self.stop_btn)
        stop_group.setLayout(stop_layout)
        layout.addWidget(stop_group)

        layout.addStretch()

    def start_resource_monitoring(self):
        """Start resource monitoring timer."""
        self.resource_timer = QTimer()
        self.resource_timer.timeout.connect(self.update_resource_display)
        self.resource_timer.start(1000)  # Update every second
        self.update_resource_display()

    def update_resource_display(self):
        """Update resource display."""
        status = self.resource_monitor.get_status()
        self.cpu_label.setText(f"CPU: {status.cpu_percent:.1f}%")
        self.memory_label.setText(f"Memory: {status.memory_percent:.1f}%")

        if status.warnings:
            warning_text = "\n".join([w.message for w in status.warnings[:2]])
            self.resource_warning_label.setText(warning_text)
        else:
            self.resource_warning_label.setText("")

    def on_thread_pool_changed(self):
        """Handle thread pool size change."""
        thread_pool_size = self.thread_pool_spin.value()
        is_safe, warning = self.resource_monitor.check_thread_pool_size(thread_pool_size)

        if warning:
            self.thread_pool_warning.setText(f"⚠ {warning.message}")
            if warning.level == "critical":
                self.thread_pool_warning.setStyleSheet("color: red;")
            else:
                self.thread_pool_warning.setStyleSheet("color: orange;")
        else:
            self.thread_pool_warning.setText("")

        self.on_settings_changed()

    def auto_suggest_thread_pool(self):
        """Auto-suggest thread pool size."""
        suggested = self.resource_monitor.suggest_thread_pool_size()
        self.thread_pool_spin.setValue(suggested)

    def on_stop_clicked(self):
        """Handle stop button click."""
        self.stop_signal.stop()
        self.stop_requested.emit()
        self.stop_btn.setText("⏸️ STOPPING...")
        self.stop_btn.setEnabled(False)

    def reset_stop_button(self):
        """Reset stop button state."""
        self.stop_signal.reset()
        self.stop_btn.setText("🛑 STOP ALL OPERATIONS")
        self.stop_btn.setEnabled(True)

    def on_settings_changed(self):
        """Handle settings change."""
        self.settings.base_url = self.base_url_edit.text()
        self.settings.register_endpoint = self.register_endpoint_edit.text()
        self.settings.login_endpoint = self.login_endpoint_edit.text()
        self.settings.default_thread_pool_size = self.thread_pool_spin.value()
        self.settings.default_export_format = self.export_format_combo.currentText()
        
        # Save config automatically (but not during initial load)
        if not self._is_loading:
            self.save_config()
        
        self.settings_changed.emit(self.settings)

    def get_global_headers(self) -> dict:
        """Get global headers as dictionary."""
        return self.global_headers_editor.get_data()

    def get_env_variables(self) -> dict:
        """Get environment variables as dictionary."""
        return self.env_vars_editor.get_data()

    def set_global_headers(self, headers: dict):
        """Set global headers from dictionary."""
        self.global_headers_editor.set_data(headers if headers else {})

    def save_config(self):
        """Save settings configuration."""
        config = {
            "base_url": self.base_url_edit.text(),
            "register_endpoint": self.register_endpoint_edit.text(),
            "login_endpoint": self.login_endpoint_edit.text(),
            "default_thread_pool_size": self.thread_pool_spin.value(),
            "default_export_format": self.export_format_combo.currentText(),
            "global_headers": self.get_global_headers(),
            "env_variables": self.get_env_variables(),
        }
        self.config_manager.save_settings_config(config)

    def load_config(self):
        """Load settings configuration."""
        self._is_loading = True  # Prevent saving during load
        config = self.config_manager.load_settings_config()
        if config:
            print(f"[ConfigPanel] Loading config: {list(config.keys())}")  # Debug
            if "base_url" in config:
                self.base_url_edit.setText(config["base_url"])
            if "register_endpoint" in config:
                self.register_endpoint_edit.setText(config["register_endpoint"])
            if "login_endpoint" in config:
                self.login_endpoint_edit.setText(config["login_endpoint"])
            if "default_thread_pool_size" in config:
                self.thread_pool_spin.setValue(config["default_thread_pool_size"])
            if "default_export_format" in config:
                index = self.export_format_combo.findText(config["default_export_format"])
                if index >= 0:
                    self.export_format_combo.setCurrentIndex(index)
            if "global_headers" in config:
                headers_data = config["global_headers"]
                print(f"[ConfigPanel] Loading global_headers: {headers_data} (type: {type(headers_data)})")  # Debug
                if isinstance(headers_data, dict):
                    # Load even if empty - don't skip empty dicts
                    self.set_global_headers(headers_data)
                    if headers_data:
                        print(f"[ConfigPanel] Global headers loaded with {len(headers_data)} items")  # Debug
                    else:
                        print(f"[ConfigPanel] Global headers is empty dict")  # Debug
                else:
                    print(f"[ConfigPanel] Global headers is not a dict: {type(headers_data)}")  # Debug
            else:
                print("[ConfigPanel] No 'global_headers' key found in config")  # Debug
            if "env_variables" in config:
                env_data = config["env_variables"]
                print(f"[ConfigPanel] Loading env_variables: {env_data} (type: {type(env_data)})")  # Debug
                if isinstance(env_data, dict):
                    # Load even if empty - don't skip empty dicts
                    self.env_vars_editor.set_data(env_data)
                    if env_data:
                        print(f"[ConfigPanel] Env variables loaded with {len(env_data)} items")  # Debug
                    else:
                        print(f"[ConfigPanel] Env variables is empty dict")  # Debug
                else:
                    print(f"[ConfigPanel] Env variables is not a dict: {type(env_data)}")  # Debug
            else:
                print("[ConfigPanel] No 'env_variables' key found in config")  # Debug
            
            # Update settings object with loaded values
            self.settings.base_url = self.base_url_edit.text()
            self.settings.register_endpoint = self.register_endpoint_edit.text()
            self.settings.login_endpoint = self.login_endpoint_edit.text()
            self.settings.default_thread_pool_size = self.thread_pool_spin.value()
            self.settings.default_export_format = self.export_format_combo.currentText()
            
            # Update settings object (but don't save immediately to avoid overwriting)
            # Only save if user actually makes changes, not on initial load
            QTimer.singleShot(100, lambda: setattr(self, '_is_loading', False))
            # Removed auto-save on load to prevent overwriting existing data
        else:
            print("[ConfigPanel] No config loaded")  # Debug
            self._is_loading = False

