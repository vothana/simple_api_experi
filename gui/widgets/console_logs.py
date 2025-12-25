"""Console logs widget for displaying request/response details (Postman-like)."""

import json
from datetime import datetime
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QPushButton,
    QLabel,
    QTextEdit,
    QMenu,
    QFrame,
    QSizePolicy,
    QComboBox,
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QTextCharFormat, QColor, QTextCursor, QAction, QFont, QPalette
from PyQt6.QtWidgets import QApplication

from models.result import TestResult
from models.user import User


class CollapsibleSection(QWidget):
    """A collapsible section widget for request/response details."""
    
    def __init__(self, title: str, content_widget: QWidget, parent=None):
        """Initialize collapsible section."""
        super().__init__(parent)
        self.content_widget = content_widget
        self.is_expanded = False
        self.is_dark_mode = self._detect_dark_mode()
        self.init_ui(title)
    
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
        
        # Store original title
        self.original_title = title.replace("▼", "").replace("▶", "").strip()
        
        # Header button
        self.header_btn = QPushButton(f"▶ {self.original_title}")
        self.header_btn.setFlat(True)
        self.header_btn.setCheckable(True)
        self.header_btn.setChecked(False)
        self.header_btn.clicked.connect(self.toggle)
        # Style based on dark mode
        if self.is_dark_mode:
            self.header_btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 4px 8px;
                    font-weight: bold;
                    background-color: #252526;
                    color: #cccccc;
                    border: none;
                    border-bottom: 1px solid #3c3c3c;
                }
                QPushButton:hover {
                    background-color: #2d2d2d;
                }
                QPushButton:checked {
                    background-color: #1e1e1e;
                }
            """)
        else:
            self.header_btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 4px 8px;
                    font-weight: bold;
                    background-color: #f5f5f5;
                    color: #333333;
                    border: none;
                    border-bottom: 1px solid #ddd;
                }
                QPushButton:hover {
                    background-color: #e8e8e8;
                }
                QPushButton:checked {
                    background-color: #e0e0e0;
                }
            """)
        layout.addWidget(self.header_btn)
        
        # Content widget
        self.content_widget.setParent(self)
        self.content_widget.setVisible(False)
        layout.addWidget(self.content_widget)
    
    def toggle(self, checked: bool = None):
        """Toggle expand/collapse."""
        if checked is None:
            checked = self.header_btn.isChecked()
        else:
            self.header_btn.setChecked(checked)
        
        self.is_expanded = checked
        self.content_widget.setVisible(self.is_expanded)
        if self.is_expanded:
            self.header_btn.setText(f"▼ {self.original_title}")
        else:
            self.header_btn.setText(f"▶ {self.original_title}")


class RequestItemWidget(QWidget):
    """Widget representing a single request/response entry (Postman-style)."""
    
    def __init__(self, result: TestResult, parent=None):
        """Initialize request item widget."""
        super().__init__(parent)
        self.result = result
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
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(0)
        self.setLayout(layout)
        
        # Main container frame (theme-aware)
        frame = QFrame()
        frame.setFrameStyle(QFrame.Shape.Box)
        if self.is_dark_mode:
            frame.setStyleSheet("""
                QFrame {
                    background-color: #252526;
                    border: 1px solid #3c3c3c;
                    border-radius: 4px;
                }
            """)
        else:
            frame.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                }
            """)
        frame_layout = QVBoxLayout()
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)
        frame.setLayout(frame_layout)
        
        # Header with method, endpoint, status, time
        header = self._create_header()
        frame_layout.addWidget(header)
        
        # Request section
        request_section = self._create_request_section()
        frame_layout.addWidget(request_section)
        
        # Response section
        response_section = self._create_response_section()
        frame_layout.addWidget(response_section)
        
        layout.addWidget(frame)
    
    def _create_header(self) -> QWidget:
        """Create header widget with method, endpoint, status, time."""
        header_widget = QWidget()
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(12, 8, 12, 8)
        header_layout.setSpacing(12)
        header_widget.setLayout(header_layout)
        
        # Format timestamp
        try:
            timestamp = datetime.fromisoformat(self.result.timestamp.replace('Z', '+00:00'))
            time_str = timestamp.strftime("%H:%M:%S.%f")[:-3]
        except:
            time_str = self.result.timestamp
        
        # Method badge with color
        method_color = self._get_method_color(self.result.method)
        method_label = QLabel(self.result.method)
        method_label.setStyleSheet(f"""
            QLabel {{
                background-color: {method_color};
                color: white;
                padding: 2px 8px;
                border-radius: 3px;
                font-weight: bold;
                font-size: 10pt;
            }}
        """)
        method_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        header_layout.addWidget(method_label)
        
        # Endpoint
        endpoint_label = QLabel(self.result.endpoint)
        if self.is_dark_mode:
            endpoint_label.setStyleSheet("font-weight: bold; font-size: 10pt; color: #cccccc;")
        else:
            endpoint_label.setStyleSheet("font-weight: bold; font-size: 10pt; color: #333333;")
        header_layout.addWidget(endpoint_label)
        
        header_layout.addStretch()
        
        # Status badge
        status_code = self.result.response.get("status_code", "N/A")
        status_color = self._get_status_color(status_code)
        status_label = QLabel(str(status_code))
        status_label.setStyleSheet(f"""
            QLabel {{
                background-color: {status_color};
                color: white;
                padding: 2px 8px;
                border-radius: 3px;
                font-weight: bold;
                font-size: 10pt;
            }}
        """)
        status_label.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        header_layout.addWidget(status_label)
        
        # Time
        time_label = QLabel(f"{self.result.response_time_ms:.0f}ms")
        if self.is_dark_mode:
            time_label.setStyleSheet("color: #858585; font-size: 9pt;")
        else:
            time_label.setStyleSheet("color: #666; font-size: 9pt;")
        header_layout.addWidget(time_label)
        
        # User ID
        user_label = QLabel(f"User: {self.result.user_id}")
        if self.is_dark_mode:
            user_label.setStyleSheet("color: #858585; font-size: 9pt;")
        else:
            user_label.setStyleSheet("color: #666; font-size: 9pt;")
        header_layout.addWidget(user_label)
        
        # Timestamp
        time_label_full = QLabel(time_str)
        if self.is_dark_mode:
            time_label_full.setStyleSheet("color: #6a6a6a; font-size: 8pt;")
        else:
            time_label_full.setStyleSheet("color: #999; font-size: 8pt;")
        header_layout.addWidget(time_label_full)
        
        # Success indicator
        success_icon = "✓" if self.result.success else "✗"
        icon_color = "#28a745" if self.result.success else "#dc3545"
        icon_label = QLabel(success_icon)
        icon_label.setStyleSheet(f"color: {icon_color}; font-weight: bold; font-size: 12pt;")
        header_layout.addWidget(icon_label)
        
        # Header background color based on success (theme-aware)
        if self.is_dark_mode:
            bg_color = "#1e3a52" if self.result.success else "#4a2a2a"
            border_color = "#3c3c3c"
        else:
            bg_color = "#f0f9ff" if self.result.success else "#fff5f5"
            border_color = "#ddd"
        header_widget.setStyleSheet(f"background-color: {bg_color}; border-bottom: 1px solid {border_color};")
        
        return header_widget
    
    def _create_request_section(self) -> QWidget:
        """Create request details section."""
        request = self.result.request
        request_url = request.get("url", "N/A")
        request_headers = request.get("headers", {})
        request_body = request.get("body")
        request_query = request.get("query_params", {})
        
        # Create content widget
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(16, 8, 16, 8)
        content_layout.setSpacing(8)
        content_widget.setLayout(content_layout)
        
        # URL
        url_label = QLabel("URL:")
        if self.is_dark_mode:
            url_label.setStyleSheet("color: #cccccc; font-weight: bold;")
        else:
            url_label.setStyleSheet("color: #333333; font-weight: bold;")
        content_layout.addWidget(url_label)
        url_text = QTextEdit()
        url_text.setReadOnly(True)
        url_text.setMaximumHeight(40)
        url_text.setPlainText(f"URL: {request_url}")
        if self.is_dark_mode:
            url_text.setStyleSheet("background-color: #1e1e1e; color: #cccccc; border: 1px solid #3c3c3c; border-radius: 2px; font-family: monospace;")
        else:
            url_text.setStyleSheet("background-color: #fafafa; color: #333333; border: 1px solid #e0e0e0; border-radius: 2px; font-family: monospace;")
        content_layout.addWidget(url_text)
        
        # Headers
        if request_headers:
            headers_label = QLabel("Headers:")
            if self.is_dark_mode:
                headers_label.setStyleSheet("color: #cccccc; font-weight: bold;")
            else:
                headers_label.setStyleSheet("color: #333333; font-weight: bold;")
            content_layout.addWidget(headers_label)
            headers_text = QTextEdit()
            headers_text.setReadOnly(True)
            headers_text.setMaximumHeight(100)
            headers_text.setPlainText(self._format_dict(request_headers))
            if self.is_dark_mode:
                headers_text.setStyleSheet("background-color: #1e1e1e; color: #cccccc; border: 1px solid #3c3c3c; border-radius: 2px; font-family: monospace;")
            else:
                headers_text.setStyleSheet("background-color: #fafafa; color: #333333; border: 1px solid #e0e0e0; border-radius: 2px; font-family: monospace;")
            content_layout.addWidget(headers_text)
        
        # Query Params
        if request_query:
            query_label = QLabel("Query Params:")
            if self.is_dark_mode:
                query_label.setStyleSheet("color: #cccccc; font-weight: bold;")
            else:
                query_label.setStyleSheet("color: #333333; font-weight: bold;")
            content_layout.addWidget(query_label)
            query_text = QTextEdit()
            query_text.setReadOnly(True)
            query_text.setMaximumHeight(100)
            query_text.setPlainText(self._format_dict(request_query))
            if self.is_dark_mode:
                query_text.setStyleSheet("background-color: #1e1e1e; color: #cccccc; border: 1px solid #3c3c3c; border-radius: 2px; font-family: monospace;")
            else:
                query_text.setStyleSheet("background-color: #fafafa; color: #333333; border: 1px solid #e0e0e0; border-radius: 2px; font-family: monospace;")
            content_layout.addWidget(query_text)
        
        # Body
        if request_body:
            body_label = QLabel("Body:")
            if self.is_dark_mode:
                body_label.setStyleSheet("color: #cccccc; font-weight: bold;")
            else:
                body_label.setStyleSheet("color: #333333; font-weight: bold;")
            content_layout.addWidget(body_label)
            body_text = QTextEdit()
            body_text.setReadOnly(True)
            body_text.setMaximumHeight(200)
            body_text.setPlainText(self._format_body(request_body))
            if self.is_dark_mode:
                body_text.setStyleSheet("background-color: #1e1e1e; color: #cccccc; border: 1px solid #3c3c3c; border-radius: 2px; font-family: monospace;")
            else:
                body_text.setStyleSheet("background-color: #fafafa; color: #333333; border: 1px solid #e0e0e0; border-radius: 2px; font-family: monospace;")
            content_layout.addWidget(body_text)
        
        # Create collapsible section
        section = CollapsibleSection("▶ Request", content_widget)
        return section
    
    def _create_response_section(self) -> QWidget:
        """Create response details section."""
        response = self.result.response
        response_status = response.get("status_code", "N/A")
        response_headers = response.get("headers", {})
        response_body = response.get("body")
        
        # Create content widget
        content_widget = QWidget()
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(16, 8, 16, 8)
        content_layout.setSpacing(8)
        content_widget.setLayout(content_layout)
        
        # Status
        status_text = QTextEdit()
        status_text.setReadOnly(True)
        status_text.setMaximumHeight(30)
        status_text.setPlainText(f"Status: {response_status}")
        status_color = self._get_status_color(response_status)
        # Theme-aware background opacity
        if self.is_dark_mode:
            status_text.setStyleSheet(f"background-color: {status_color}40; border: 1px solid {status_color}; border-radius: 2px; color: {status_color}; font-weight: bold;")
        else:
            status_text.setStyleSheet(f"background-color: {status_color}20; border: 1px solid {status_color}; border-radius: 2px; color: {status_color}; font-weight: bold;")
        content_layout.addWidget(status_text)
        
        # Headers
        if response_headers:
            headers_label = QLabel("Headers:")
            if self.is_dark_mode:
                headers_label.setStyleSheet("color: #cccccc; font-weight: bold;")
            else:
                headers_label.setStyleSheet("color: #333333; font-weight: bold;")
            content_layout.addWidget(headers_label)
            headers_text = QTextEdit()
            headers_text.setReadOnly(True)
            headers_text.setMaximumHeight(100)
            headers_text.setPlainText(self._format_dict(response_headers))
            if self.is_dark_mode:
                headers_text.setStyleSheet("background-color: #1e1e1e; color: #cccccc; border: 1px solid #3c3c3c; border-radius: 2px; font-family: monospace;")
            else:
                headers_text.setStyleSheet("background-color: #fafafa; color: #333333; border: 1px solid #e0e0e0; border-radius: 2px; font-family: monospace;")
            content_layout.addWidget(headers_text)
        
        # Body
        if response_body:
            body_label = QLabel("Body:")
            if self.is_dark_mode:
                body_label.setStyleSheet("color: #cccccc; font-weight: bold;")
            else:
                body_label.setStyleSheet("color: #333333; font-weight: bold;")
            content_layout.addWidget(body_label)
            body_text = QTextEdit()
            body_text.setReadOnly(True)
            body_text.setMaximumHeight(300)
            body_text.setPlainText(self._format_body(response_body))
            if self.is_dark_mode:
                body_text.setStyleSheet("background-color: #1e1e1e; color: #cccccc; border: 1px solid #3c3c3c; border-radius: 2px; font-family: monospace;")
            else:
                body_text.setStyleSheet("background-color: #fafafa; color: #333333; border: 1px solid #e0e0e0; border-radius: 2px; font-family: monospace;")
            content_layout.addWidget(body_text)
        
        # Create collapsible section
        section = CollapsibleSection("▶ Response", content_widget)
        return section
    
    def _get_method_color(self, method: str) -> str:
        """Get color for HTTP method."""
        method = method.upper()
        colors = {
            "GET": "#61affe",
            "POST": "#49cc90",
            "PUT": "#fca130",
            "PATCH": "#50e3c2",
            "DELETE": "#f93e3e",
            "HEAD": "#9012fe",
            "OPTIONS": "#0d5aa7",
        }
        return colors.get(method, "#666666")
    
    def _get_status_color(self, status_code) -> str:
        """Get color for HTTP status code."""
        try:
            status = int(status_code)
            if 200 <= status < 300:
                return "#49cc90"  # Green
            elif 300 <= status < 400:
                return "#61affe"  # Blue
            elif 400 <= status < 500:
                return "#fca130"  # Orange
            elif status >= 500:
                return "#f93e3e"  # Red
            else:
                return "#666666"  # Gray
        except:
            return "#666666"
    
    def _format_dict(self, data: dict) -> str:
        """Format dictionary for display."""
        if not data:
            return "(none)"
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    def _format_body(self, body: any) -> str:
        """Format request/response body for display."""
        if body is None:
            return "(no body)"
        
        if isinstance(body, str):
            # Try to parse as JSON for pretty printing
            try:
                parsed = json.loads(body)
                return json.dumps(parsed, indent=2, ensure_ascii=False)
            except:
                return body
        elif isinstance(body, (dict, list)):
            return json.dumps(body, indent=2, ensure_ascii=False)
        else:
            return str(body)


class ConsoleLogs(QWidget):
    """Console logs widget showing detailed request/response information (Postman-style)."""
    
    def __init__(self, parent=None):
        """Initialize console logs widget."""
        super().__init__(parent)
        self.request_items = []
        self.all_results = []  # Store all results for filtering
        self.filtered_user_id = None  # None means "All Users"
        self.available_users = []  # List of available users for filter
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
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setLayout(layout)
        
        # Filter toolbar (theme-aware)
        filter_toolbar = QWidget()
        if self.is_dark_mode:
            filter_toolbar.setStyleSheet("""
                QWidget {
                    background-color: #2d2d2d;
                    border-bottom: 1px solid #1e1e1e;
                    padding: 4px;
                }
            """)
        else:
            filter_toolbar.setStyleSheet("""
                QWidget {
                    background-color: #f0f0f0;
                    border-bottom: 1px solid #ddd;
                    padding: 4px;
                }
            """)
        filter_layout = QHBoxLayout()
        filter_layout.setContentsMargins(8, 4, 8, 4)
        filter_layout.setSpacing(8)
        filter_toolbar.setLayout(filter_layout)
        
        # User filter label
        filter_label = QLabel("Filter by User:")
        if self.is_dark_mode:
            filter_label.setStyleSheet("font-weight: bold; color: #cccccc;")
        else:
            filter_label.setStyleSheet("font-weight: bold; color: #333333;")
        filter_layout.addWidget(filter_label)
        
        # User filter dropdown (theme-aware)
        self.user_filter_combo = QComboBox()
        self.user_filter_combo.addItem("All Users", None)
        self.user_filter_combo.currentIndexChanged.connect(self.on_user_filter_changed)
        if self.is_dark_mode:
            self.user_filter_combo.setStyleSheet("""
                QComboBox {
                    padding: 4px 8px;
                    min-width: 200px;
                    background-color: #3c3c3c;
                    color: #cccccc;
                    border: 1px solid #555555;
                    border-radius: 3px;
                }
                QComboBox:hover {
                    background-color: #454545;
                    border: 1px solid #666666;
                }
                QComboBox::drop-down {
                    border: none;
                    background-color: #3c3c3c;
                }
                QComboBox::down-arrow {
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-top: 5px solid #cccccc;
                    margin-right: 5px;
                }
                QComboBox QAbstractItemView {
                    background-color: #3c3c3c;
                    color: #cccccc;
                    border: 1px solid #555555;
                    selection-background-color: #0078d4;
                    selection-color: white;
                }
            """)
        else:
            self.user_filter_combo.setStyleSheet("""
                QComboBox {
                    padding: 4px 8px;
                    min-width: 200px;
                    background-color: white;
                    color: #333333;
                    border: 1px solid #ccc;
                    border-radius: 3px;
                }
                QComboBox:hover {
                    background-color: #f5f5f5;
                    border: 1px solid #999;
                }
                QComboBox::drop-down {
                    border: none;
                    background-color: white;
                }
                QComboBox::down-arrow {
                    image: none;
                    border-left: 4px solid transparent;
                    border-right: 4px solid transparent;
                    border-top: 5px solid #333333;
                    margin-right: 5px;
                }
                QComboBox QAbstractItemView {
                    background-color: white;
                    color: #333333;
                    border: 1px solid #ccc;
                    selection-background-color: #0078d4;
                    selection-color: white;
                }
            """)
        filter_layout.addWidget(self.user_filter_combo)
        
        filter_layout.addStretch()
        
        # Count label (theme-aware)
        self.count_label = QLabel("0 requests")
        if self.is_dark_mode:
            self.count_label.setStyleSheet("color: #999999; font-size: 9pt;")
        else:
            self.count_label.setStyleSheet("color: #666; font-size: 9pt;")
        filter_layout.addWidget(self.count_label)
        
        layout.addWidget(filter_toolbar)
        
        # Scroll area for request items (theme-aware)
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        if self.is_dark_mode:
            self.scroll_area.setStyleSheet("""
                QScrollArea {
                    border: none;
                    background-color: #1e1e1e;
                }
                QScrollBar:vertical {
                    background-color: #2d2d2d;
                    width: 12px;
                    border: none;
                }
                QScrollBar::handle:vertical {
                    background-color: #555555;
                    border-radius: 6px;
                    min-height: 20px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: #666666;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    height: 0px;
                }
            """)
        else:
            self.scroll_area.setStyleSheet("""
                QScrollArea {
                    border: none;
                    background-color: #f5f5f5;
                }
                QScrollBar:vertical {
                    background-color: #e0e0e0;
                    width: 12px;
                    border: none;
                }
                QScrollBar::handle:vertical {
                    background-color: #b0b0b0;
                    border-radius: 6px;
                    min-height: 20px;
                }
                QScrollBar::handle:vertical:hover {
                    background-color: #999999;
                }
                QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                    height: 0px;
                }
            """)
        
        # Container widget for request items (theme-aware)
        self.container_widget = QWidget()
        if self.is_dark_mode:
            self.container_widget.setStyleSheet("background-color: #1e1e1e;")
        else:
            self.container_widget.setStyleSheet("background-color: #f5f5f5;")
        self.container_layout = QVBoxLayout()
        self.container_layout.setContentsMargins(8, 8, 8, 8)
        self.container_layout.setSpacing(8)
        self.container_layout.addStretch()
        self.container_widget.setLayout(self.container_layout)
        
        self.scroll_area.setWidget(self.container_widget)
        layout.addWidget(self.scroll_area)
        
        # Set up context menu
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def set_available_users(self, users: list[User]):
        """Set available users for filtering."""
        self.available_users = users
        
        # Update filter dropdown
        current_user_id = self.filtered_user_id
        self.user_filter_combo.clear()
        self.user_filter_combo.addItem("All Users", None)
        
        for user in users:
            user_display = self._get_user_display_name(user)
            self.user_filter_combo.addItem(user_display, user._id)
        
        # Restore previous selection if still available
        if current_user_id is not None:
            for i in range(self.user_filter_combo.count()):
                if self.user_filter_combo.itemData(i) == current_user_id:
                    self.user_filter_combo.setCurrentIndex(i)
                    break
    
    def _get_user_display_name(self, user: User) -> str:
        """Get display name for user."""
        if user.first_name and user.last_name:
            return f"{user.first_name} {user.last_name} ({user._id})"
        elif user.first_name:
            return f"{user.first_name} ({user._id})"
        elif user.phone:
            return f"User {user.phone} ({user._id})"
        else:
            return f"User {user._id}"
    
    def on_user_filter_changed(self, index: int):
        """Handle user filter change."""
        user_id = self.user_filter_combo.itemData(index)
        self.filtered_user_id = user_id
        self.refresh_display()
    
    def refresh_display(self):
        """Refresh the display based on current filter."""
        # Clear current display
        while self.container_layout.count() > 1:  # Keep the stretch
            item = self.container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.request_items.clear()
        
        # Filter results
        if self.filtered_user_id is None:
            # Show all results
            filtered_results = self.all_results
        else:
            # Filter by user ID
            filtered_results = [r for r in self.all_results if r.user_id == self.filtered_user_id]
        
        # Add filtered results (newest first)
        for result in reversed(filtered_results):  # Reverse to show newest first
            request_item = RequestItemWidget(result, self)
            self.container_layout.insertWidget(0, request_item)
            self.request_items.insert(0, request_item)
        
        # Update count label
        total_count = len(self.all_results)
        filtered_count = len(filtered_results)
        if self.filtered_user_id is None:
            self.count_label.setText(f"{total_count} requests")
        else:
            self.count_label.setText(f"{filtered_count} of {total_count} requests")
    
    def show_context_menu(self, position):
        """Show context menu on right-click."""
        context_menu = QMenu(self)
        
        clear_action = QAction("Clear", self)
        clear_action.triggered.connect(self.clear_logs)
        context_menu.addAction(clear_action)
        
        context_menu.addSeparator()
        
        expand_all_action = QAction("Expand All", self)
        expand_all_action.triggered.connect(self.expand_all)
        context_menu.addAction(expand_all_action)
        
        collapse_all_action = QAction("Collapse All", self)
        collapse_all_action.triggered.connect(self.collapse_all)
        context_menu.addAction(collapse_all_action)
        
        context_menu.exec(self.mapToGlobal(position))
    
    def clear_logs(self):
        """Clear all console logs."""
        # Remove all request items
        while self.container_layout.count() > 1:  # Keep the stretch
            item = self.container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.request_items.clear()
        self.all_results.clear()
        self.count_label.setText("0 requests")
    
    def expand_all(self):
        """Expand all request items."""
        for item in self.request_items:
            # Find and expand all collapsible sections
            for child in item.findChildren(CollapsibleSection):
                if not child.is_expanded:
                    child.toggle(True)
    
    def collapse_all(self):
        """Collapse all request items."""
        for item in self.request_items:
            # Find and collapse all collapsible sections
            for child in item.findChildren(CollapsibleSection):
                if child.is_expanded:
                    child.toggle(False)
    
    def log_request_response(self, result: TestResult):
        """Log a request/response pair."""
        # Store result
        self.all_results.append(result)
        
        # Limit to 500 results to prevent memory issues
        if len(self.all_results) > 500:
            self.all_results.pop(0)  # Remove oldest
        
        # Check if result should be displayed based on current filter
        should_display = (
            self.filtered_user_id is None or 
            result.user_id == self.filtered_user_id
        )
        
        if should_display:
            # Create new request item widget
            request_item = RequestItemWidget(result, self)
            
            # Insert at the beginning (newest first) before the stretch
            self.container_layout.insertWidget(0, request_item)
            self.request_items.insert(0, request_item)
            
            # Limit displayed items to 100 to prevent UI issues
            if len(self.request_items) > 100:
                old_item = self.request_items.pop()
                old_item.deleteLater()
                # Remove from layout
                for i in range(self.container_layout.count()):
                    item = self.container_layout.itemAt(i)
                    if item and item.widget() == old_item:
                        self.container_layout.removeItem(item)
                        break
        
        # Update count label
        total_count = len(self.all_results)
        if self.filtered_user_id is None:
            filtered_count = total_count
        else:
            filtered_count = sum(1 for r in self.all_results if r.user_id == self.filtered_user_id)
        
        if self.filtered_user_id is None:
            self.count_label.setText(f"{total_count} requests")
        else:
            self.count_label.setText(f"{filtered_count} of {total_count} requests")
