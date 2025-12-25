"""Variables reference window showing available variables with examples."""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QScrollArea,
    QFrame,
    QApplication,
    QMessageBox,
    QDialog,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QClipboard, QFont, QPalette

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class VariableItem(QFrame):
    """Widget for displaying a single variable with copy button."""
    
    def __init__(self, variable: str, description: str, example: str, parent=None, status_callback=None, is_dark_mode=False):
        """Initialize variable item.
        
        Args:
            variable: Variable syntax (e.g., "{env.api_key}")
            description: Description of the variable
            example: Example usage
            parent: Parent widget
            status_callback: Callback function to show status message (optional)
            is_dark_mode: Whether dark mode is enabled
        """
        super().__init__(parent)
        self.variable = variable
        self.status_callback = status_callback
        self.is_dark_mode = is_dark_mode
        self.init_ui(variable, description, example)
    
    def init_ui(self, variable: str, description: str, example: str):
        """Initialize UI."""
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(6)
        self.setLayout(layout)
        
        # Variable name and copy button row
        var_row = QHBoxLayout()
        var_row.setSpacing(8)
        
        # Variable syntax (monospace font)
        code_bg = "#2d2d30" if self.is_dark_mode else "#f0f0f0"
        code_color = "#cccccc" if self.is_dark_mode else "#000000"
        var_label = QLabel(f"<code style='background-color: {code_bg}; color: {code_color}; padding: 2px 6px; border-radius: 3px;'>{variable}</code>")
        var_label.setTextFormat(Qt.TextFormat.RichText)
        var_font = QFont("Consolas", 11)
        var_font.setStyleHint(QFont.StyleHint.Monospace)
        var_label.setFont(var_font)
        var_row.addWidget(var_label)
        
        var_row.addStretch()
        
        # Copy button
        copy_btn = QPushButton("📋")
        copy_btn.setToolTip(f"Copy {variable} to clipboard")
        copy_btn.setMaximumWidth(40)
        copy_btn.setMaximumHeight(30)
        copy_btn.clicked.connect(lambda: self.copy_to_clipboard(variable))
        var_row.addWidget(copy_btn)
        
        layout.addLayout(var_row)
        
        # Description
        desc_color = "#cccccc" if self.is_dark_mode else "#666"
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(f"color: {desc_color}; font-size: 11px;")
        layout.addWidget(desc_label)
        
        # Example
        if example:
            example_bg = "#1e3a5f" if self.is_dark_mode else "#f0f7ff"
            example_color = "#7cb3e8" if self.is_dark_mode else "#0066cc"
            example_label = QLabel(f"<b>Example:</b> {example}")
            example_label.setWordWrap(True)
            example_label.setStyleSheet(f"color: {example_color}; font-size: 10px; padding: 4px; background-color: {example_bg}; border-radius: 3px;")
            example_label.setTextFormat(Qt.TextFormat.RichText)
            layout.addWidget(example_label)
        
        # Style the frame based on dark mode
        if self.is_dark_mode:
            self.setStyleSheet("""
                QFrame {
                    background-color: #2d2d30;
                    border: 1px solid #3c3c3c;
                    border-radius: 6px;
                    margin: 2px;
                }
                QFrame:hover {
                    background-color: #3c3c3c;
                    border: 1px solid #0078d4;
                }
                QPushButton {
                    background-color: #0078d4;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px;
                }
                QPushButton:hover {
                    background-color: #106ebe;
                }
                QPushButton:pressed {
                    background-color: #005a9e;
                }
            """)
        else:
            self.setStyleSheet("""
                QFrame {
                    background-color: white;
                    border: 1px solid #e0e0e0;
                    border-radius: 6px;
                    margin: 2px;
                }
                QFrame:hover {
                    background-color: #f9f9f9;
                    border: 1px solid #0078d4;
                }
                QPushButton {
                    background-color: #0078d4;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 4px;
                }
                QPushButton:hover {
                    background-color: #106ebe;
                }
                QPushButton:pressed {
                    background-color: #005a9e;
                }
            """)
    
    def copy_to_clipboard(self, text: str):
        """Copy text to clipboard."""
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        # Show status feedback via callback if available
        if self.status_callback:
            self.status_callback(f"✓ Copied: {text}")


class VariablesReferenceWindow(QDialog):
    """Window showing available variables with examples."""
    
    def __init__(self, main_window=None, parent=None):
        """Initialize variables reference window."""
        super().__init__(parent)
        self.main_window = main_window
        self.setWindowTitle("📚 Variables Reference")
        self.setMinimumSize(600, 700)
        self.resize(700, 800)
        # Make it a separate window that can be dragged (removed WindowStaysOnTopHint so it doesn't always cover)
        self.setWindowFlags(Qt.WindowType.Window)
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
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        self.setLayout(layout)
        
        # Title
        title = QLabel("📚 Available Variables")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Description
        desc = QLabel("Use these variables in paths, headers, query params, and body. Click 📋 to copy.")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #666; font-size: 11px; margin-bottom: 8px;")
        layout.addWidget(desc)
        
        # Scroll area for variable items
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout()
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(8)
        scroll_widget.setLayout(scroll_layout)
        
        # Environment Variables Section
        env_section = self.create_section("🌍 Environment Variables", [
            {
                "variable": "{env.variable_name}",
                "description": "Access variables defined in Config Panel → Environment Variables. These are global settings available to all requests.",
                "example": 'In Headers: "X-API-Key": "{env.api_key}"'
            },
        ])
        scroll_layout.addWidget(env_section)
        
        # User Auth Variables Section
        user_auth_section = self.create_section("👤 User Authentication Variables", [
            {
                "variable": "{user_auth._id}",
                "description": "User's unique ID. Available when testing with logged-in users.",
                "example": 'In Path: "/api/users/{user_auth._id}/profile"'
            },
            {
                "variable": "{user_auth.token}",
                "description": "User's authentication token. Automatically retrieved from logged-in user.",
                "example": 'In Headers: "Authorization": "Bearer {user_auth.token}"'
            },
            {
                "variable": "{user_auth.phone}",
                "description": "User's phone number.",
                "example": 'In Body: {"phone": "{user_auth.phone}"}'
            },
            {
                "variable": "{user_auth.first_name}",
                "description": "User's first name.",
                "example": 'In Body: {"name": "{user_auth.first_name} {user_auth.last_name}"}'
            },
            {
                "variable": "{user_auth.last_name}",
                "description": "User's last name.",
                "example": 'In Body: {"name": "{user_auth.first_name} {user_auth.last_name}"}'
            },
            {
                "variable": "{user_auth.x_token}",
                "description": "User's X-Token field (if available).",
                "example": 'In Headers: "xtoken": "{user_auth.x_token}"'
            },
            {
                "variable": "{user_auth.field_name}",
                "description": "Any other user field. Access any attribute from the user object or extra_data.",
                "example": 'In Query: "?userId={user_auth._id}&phone={user_auth.phone}"'
            },
        ])
        scroll_layout.addWidget(user_auth_section)
        
        # Collection Variables Section
        # Get actual collection variables if available
        collection_vars_list = [{
            "variable": "{{variable_name}}",
            "description": "Variables from loaded Postman collection. These are defined in the collection's variables section. Use double curly braces.",
            "example": 'In Path: "/{{APP_BASE_URL}}/{{API_VERSION}}/endpoint"'
        }]
        
        # Add actual collection variables if main window has a loaded collection
        if self.main_window and hasattr(self.main_window, 'runner_tab'):
            runner_tab = self.main_window.runner_tab
            if runner_tab and hasattr(runner_tab, 'collection') and runner_tab.collection:
                if runner_tab.collection.variable:
                    for var in runner_tab.collection.variable:
                        if isinstance(var, dict):
                            key = var.get("key", "")
                            value = var.get("value", "")
                            enabled = var.get("enabled", True)
                            if key and enabled:
                                collection_vars_list.append({
                                    "variable": f"{{{{{key}}}}}",
                                    "description": f"Collection variable '{key}' (value: {value if value else 'empty'})",
                                    "example": f'In Path: "/{{{{{key}}}}}/endpoint"'
                                })
        
        collection_section = self.create_section("📦 Collection Variables", collection_vars_list)
        scroll_layout.addWidget(collection_section)
        
        # Usage Notes Section
        notes_section = self.create_notes_section()
        scroll_layout.addWidget(notes_section)
        
        scroll_layout.addStretch()
        
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
        
        # Status label for copy feedback
        self.status_label = QLabel("")
        status_color = "#4ec9b0" if self.is_dark_mode else "#28a745"
        self.status_label.setStyleSheet(f"color: {status_color}; font-size: 11px; padding: 4px;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.close)
        close_btn.setMaximumWidth(100)
        if self.is_dark_mode:
            close_btn.setStyleSheet("""
                QPushButton {
                    background-color: #0078d4;
                    color: white;
                    border: none;
                    border-radius: 4px;
                    padding: 6px;
                }
                QPushButton:hover {
                    background-color: #106ebe;
                }
                QPushButton:pressed {
                    background-color: #005a9e;
                }
            """)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)
    
    def show_status(self, message: str):
        """Show status message."""
        if hasattr(self, 'status_label'):
            self.status_label.setText(message)
            # Clear after 2 seconds
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(2000, lambda: self.status_label.setText("") if hasattr(self, 'status_label') else None)
    
    def create_section(self, title: str, variables: list) -> QWidget:
        """Create a section with title and variable items."""
        section = QWidget()
        section_layout = QVBoxLayout()
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(8)
        section.setLayout(section_layout)
        
        # Section title
        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #0078d4; margin-top: 8px; margin-bottom: 4px;")
        section_layout.addWidget(title_label)
        
        # Variable items
        for var_info in variables:
            var_item = VariableItem(
                var_info["variable"],
                var_info["description"],
                var_info.get("example", ""),
                parent=self,
                status_callback=self.show_status,
                is_dark_mode=self.is_dark_mode
            )
            section_layout.addWidget(var_item)
        
        return section
    
    def create_notes_section(self) -> QWidget:
        """Create usage notes section."""
        section = QWidget()
        section_layout = QVBoxLayout()
        section_layout.setContentsMargins(0, 0, 0, 0)
        section_layout.setSpacing(8)
        section.setLayout(section_layout)
        
        title_label = QLabel("💡 Usage Notes")
        title_font = QFont()
        title_font.setPointSize(13)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #0078d4; margin-top: 8px; margin-bottom: 4px;")
        section_layout.addWidget(title_label)
        
        notes_frame = QFrame()
        notes_frame.setStyleSheet("""
            QFrame {
                background-color: #fff9e6;
                border: 1px solid #ffd700;
                border-radius: 6px;
                padding: 12px;
            }
        """)
        notes_layout = QVBoxLayout()
        notes_layout.setContentsMargins(8, 8, 8, 8)
        notes_frame.setLayout(notes_layout)
        
        notes = [
            "• Variables work in: Path, Headers, Query Params, URL Params, and Body",
            "• Environment variables are set in Config Panel → Environment Variables",
            "• User auth variables are available when testing with logged-in users",
            "• Collection variables come from loaded Postman collection",
            "• Variables are resolved before the request is sent",
            "• Unresolved variables remain as-is (no errors thrown)",
        ]
        
        for note in notes:
            note_label = QLabel(note)
            note_label.setWordWrap(True)
            note_label.setStyleSheet("color: #666; font-size: 11px;")
            notes_layout.addWidget(note_label)
        
        section_layout.addWidget(notes_frame)
        return section
    
    def update_collection_variables(self, collection_vars: dict):
        """Update collection variables section if collection is loaded."""
        # Find the collection section and update it with actual variables
        # This is called when a collection is loaded to show actual variable names
        if collection_vars:
            # Store for potential future dynamic updates
            self.collection_vars = collection_vars

