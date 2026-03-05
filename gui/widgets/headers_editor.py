"""Headers editor widget with Postman-like interface."""

import json
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QLineEdit,
    QComboBox,
    QTabWidget,
    QGroupBox,
    QMessageBox,
    QCheckBox,
)
from PyQt6.QtCore import Qt, QEvent
from typing import Dict, Optional


class HeadersEditor(QWidget):
    """Headers editor with key-value table interface."""

    def __init__(self, parent=None, global_headers: Optional[Dict[str, str]] = None):
        """Initialize headers editor.
        
        Args:
            parent: Parent widget
            global_headers: Dictionary of global headers to inherit from Settings
        """
        super().__init__(parent)
        self.tab_widget = None  # Reference to parent QTabWidget
        self.tab_index = None  # Index of this tab
        self.global_headers = global_headers or {}  # Headers inherited from Settings
        self.local_headers = {}  # Headers specific to this tab
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Headers table
        self.headers_table = QTableWidget()
        self.headers_table.setColumnCount(5)
        self.headers_table.setHorizontalHeaderLabels(["✓", "Key", "Value", "Source", ""])
        self.headers_table.horizontalHeader().setStretchLastSection(False)
        self.headers_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)  # Checkbox
        self.headers_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)  # Key
        self.headers_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)  # Value
        self.headers_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)  # Source
        self.headers_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)  # Delete
        self.headers_table.setColumnWidth(0, 40)  # Checkbox column
        self.headers_table.setColumnWidth(3, 80)  # Source column
        self.headers_table.setColumnWidth(4, 80)  # Delete button column
        self.headers_table.setMinimumHeight(200)
        layout.addWidget(self.headers_table)

        # Buttons
        buttons_layout = QHBoxLayout()
        self.add_header_btn = QPushButton("+ Add Header")
        self.add_header_btn.clicked.connect(self.add_header_row)
        self.bulk_edit_btn = QPushButton("Bulk Edit (JSON)")
        self.bulk_edit_btn.clicked.connect(self.show_bulk_edit)
        buttons_layout.addWidget(self.add_header_btn)
        buttons_layout.addWidget(self.bulk_edit_btn)
        buttons_layout.addStretch()
        layout.addLayout(buttons_layout)

        # Load headers (global + local)
        self.refresh_headers_table()
        
        # Connect table changes to update count and save local headers
        self.headers_table.itemChanged.connect(self._on_item_changed)
    
    def showEvent(self, event: QEvent):
        """Override showEvent to refresh global headers when widget becomes visible."""
        super().showEvent(event)
        # Refresh global headers when tab becomes visible
        # This ensures we always have the latest global headers
        if hasattr(self, 'parent') and self.parent():
            # Try to get global headers from main window if available
            parent = self.parent()
            while parent:
                if hasattr(parent, 'main_window') and parent.main_window:
                    if hasattr(parent.main_window, 'config_panel'):
                        global_headers = parent.main_window.config_panel.get_global_headers()
                        if global_headers != self.global_headers:
                            print(f"[HeadersEditor] Refreshing global headers on show: {len(global_headers)} headers")
                            self.set_global_headers(global_headers)
                        break
                parent = parent.parent() if hasattr(parent, 'parent') else None

    def add_header_row(self, key: str = "", value: str = "", is_inherited: bool = False, enabled: bool = True):
        """Add a new header row.
        
        Args:
            key: Header key
            value: Header value
            is_inherited: Whether this header is inherited from global headers
            enabled: Whether the header is enabled
        """
        row = self.headers_table.rowCount()
        self.headers_table.insertRow(row)

        # Checkbox for enable/disable
        checkbox = QCheckBox()
        checkbox.setChecked(enabled)
        checkbox.stateChanged.connect(self.update_header_count)
        self.headers_table.setCellWidget(row, 0, checkbox)

        # Key input
        key_item = QTableWidgetItem(key)
        if is_inherited:
            key_item.setFlags(key_item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # Read-only for inherited
            key_item.setForeground(Qt.GlobalColor.gray)
        self.headers_table.setItem(row, 1, key_item)

        # Value input
        value_item = QTableWidgetItem(value)
        if is_inherited:
            value_item.setFlags(value_item.flags() & ~Qt.ItemFlag.ItemIsEditable)  # Read-only for inherited
            value_item.setForeground(Qt.GlobalColor.gray)
        self.headers_table.setItem(row, 2, value_item)

        # Source label (inherit or local)
        source_text = "inherit" if is_inherited else ("local" if key else "")
        source_item = QTableWidgetItem(source_text)
        source_item.setFlags(source_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        if is_inherited:
            source_item.setForeground(Qt.GlobalColor.blue)
        elif source_text == "local":
            source_item.setForeground(Qt.GlobalColor.darkGreen)
        self.headers_table.setItem(row, 3, source_item)

        # Delete button (only for local headers, not for empty new rows)
        if not is_inherited and key:
            delete_btn = QPushButton("×")
            delete_btn.setMaximumWidth(30)
            delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
            delete_btn.clicked.connect(lambda: self.remove_header_row(row))
            self.headers_table.setCellWidget(row, 4, delete_btn)

    def remove_header_row(self, row: int):
        """Remove a header row (only works for local headers)."""
        source_item = self.headers_table.item(row, 3)
        if source_item and source_item.text() == "inherit":
            # Cannot delete inherited headers
            return
        
        # Remove from local headers if it exists
        key_item = self.headers_table.item(row, 1)
        if key_item:
            key = key_item.text().strip()
            if key in self.local_headers:
                del self.local_headers[key]
        
        self.headers_table.removeRow(row)
        self.update_header_count()

    def show_bulk_edit(self):
        """Show bulk edit dialog for JSON input."""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout

        dialog = QDialog(self)
        dialog.setWindowTitle("Bulk Edit Headers (JSON)")
        dialog.setMinimumSize(500, 400)

        layout = QVBoxLayout()
        dialog.setLayout(layout)

        # JSON editor
        json_edit = QTextEdit()
        current_headers = self.get_all_headers()  # Show all headers in bulk edit
        json_edit.setPlainText(json.dumps(current_headers, indent=2))
        layout.addWidget(json_edit)

        # Buttons
        buttons_layout = QHBoxLayout()
        ok_btn = QPushButton("OK")
        cancel_btn = QPushButton("Cancel")

        def apply_json():
            try:
                headers_dict = json.loads(json_edit.toPlainText())
                if not isinstance(headers_dict, dict):
                    raise ValueError("Must be a JSON object")
                self.set_headers(headers_dict)
                dialog.accept()
            except Exception as e:
                QMessageBox.warning(dialog, "Invalid JSON", f"Error parsing JSON: {str(e)}")

        ok_btn.clicked.connect(apply_json)
        cancel_btn.clicked.connect(dialog.reject)
        buttons_layout.addStretch()
        buttons_layout.addWidget(ok_btn)
        buttons_layout.addWidget(cancel_btn)
        layout.addLayout(buttons_layout)

        dialog.exec()

    def get_headers(self) -> Dict[str, str]:
        """Get enabled headers as dictionary (only enabled headers are returned)."""
        headers = {}
        enabled_count = 0
        disabled_count = 0
        no_checkbox_count = 0
        empty_key_count = 0
        
        for row in range(self.headers_table.rowCount()):
            # Check if header is enabled
            checkbox = self.headers_table.cellWidget(row, 0)
            if checkbox is None:
                # No checkbox found - this might be an issue, but include the header anyway
                no_checkbox_count += 1
                print(f"[HeadersEditor.get_headers] WARNING: Row {row} has no checkbox widget!")
            elif not checkbox.isChecked():
                disabled_count += 1
                key_item = self.headers_table.item(row, 1)
                if key_item:
                    print(f"[HeadersEditor.get_headers] Row {row} header '{key_item.text()}' is DISABLED (checkbox unchecked)")
                continue  # Skip disabled headers
            
            key_item = self.headers_table.item(row, 1)
            value_item = self.headers_table.item(row, 2)
            if key_item and value_item:
                key = key_item.text().strip()
                value = value_item.text().strip()
                if key:  # Only add non-empty keys
                    # Preserve original key case but ensure no extra whitespace
                    headers[key] = value
                    enabled_count += 1
                    # Debug: Log header details
                    if key.lower() in ['xtoken', 'authorization', 'token']:
                        print(f"[HeadersEditor.get_headers] Found auth header '{key}': length={len(value)}, value_preview={value[:20]}...")
                else:
                    empty_key_count += 1
            else:
                # Row with missing key or value item
                pass
        
        print(f"[HeadersEditor.get_headers] Summary: {enabled_count} enabled, {disabled_count} disabled, {no_checkbox_count} no checkbox, {empty_key_count} empty keys")
        print(f"[HeadersEditor.get_headers] Returning {len(headers)} enabled headers")
        if headers:
            print(f"[HeadersEditor.get_headers] Header keys: {list(headers.keys())}")
            # Check for common auth headers
            auth_keys = [k for k in headers.keys() if k.lower() in ['authorization', 'xtoken', 'token', 'x-auth-token']]
            if auth_keys:
                print(f"[HeadersEditor.get_headers] ✓ Found auth headers: {auth_keys}")
            else:
                print(f"[HeadersEditor.get_headers] ⚠ WARNING: No authentication headers found!")
        else:
            print(f"[HeadersEditor.get_headers] ⚠ WARNING: No enabled headers found! This will cause 401 errors!")
        return headers
    
    def get_all_headers(self) -> Dict[str, str]:
        """Get all headers (enabled and disabled) as dictionary."""
        headers = {}
        for row in range(self.headers_table.rowCount()):
            key_item = self.headers_table.item(row, 1)
            value_item = self.headers_table.item(row, 2)
            if key_item and value_item:
                key = key_item.text().strip()
                value = value_item.text().strip()
                if key:  # Only add non-empty keys
                    headers[key] = value
        return headers

    def set_headers(self, headers: Dict[str, str]):
        """Set local headers from dictionary (replaces existing local headers)."""
        self.local_headers = headers.copy()
        self.refresh_headers_table()
    
    def set_global_headers(self, global_headers: Dict[str, str]):
        """Update global headers and refresh the table."""
        self.global_headers = global_headers or {}
        print(f"[HeadersEditor] Setting global headers: {len(self.global_headers)} headers")  # Debug
        if self.global_headers:
            print(f"[HeadersEditor] Global headers keys: {list(self.global_headers.keys())}")  # Debug
        self.refresh_headers_table()
    
    def refresh_headers_table(self):
        """Refresh the headers table with global and local headers."""
        # Clear existing rows
        self.headers_table.setRowCount(0)
        
        print(f"[HeadersEditor] Refreshing headers table - Global: {len(self.global_headers)}, Local: {len(self.local_headers)}")  # Debug
        
        # First, add inherited headers (from global)
        for key, value in self.global_headers.items():
            if key:  # Only add non-empty keys
                print(f"[HeadersEditor] Adding inherited header: {key} = {value}")  # Debug
                self.add_header_row(key=key, value=str(value), is_inherited=True, enabled=True)
        
        # Then, add local headers (override global if same key)
        for key, value in self.local_headers.items():
            if key:  # Only add non-empty keys
                # Check if this key already exists (from global)
                existing_row = None
                for row in range(self.headers_table.rowCount()):
                    key_item = self.headers_table.item(row, 1)
                    if key_item and key_item.text().strip() == key:
                        existing_row = row
                        break
                
                if existing_row is not None:
                    # Update existing row (change from inherit to local)
                    value_item = self.headers_table.item(existing_row, 2)
                    if value_item:
                        value_item.setText(str(value))
                        value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
                        value_item.setForeground(Qt.GlobalColor.black)
                    
                    key_item = self.headers_table.item(existing_row, 1)
                    if key_item:
                        key_item.setFlags(key_item.flags() | Qt.ItemFlag.ItemIsEditable)
                        key_item.setForeground(Qt.GlobalColor.black)
                    
                    source_item = self.headers_table.item(existing_row, 3)
                    if source_item:
                        source_item.setText("local")
                        source_item.setForeground(Qt.GlobalColor.darkGreen)
                    
                    # Add delete button if not present
                    if not self.headers_table.cellWidget(existing_row, 4):
                        delete_btn = QPushButton("×")
                        delete_btn.setMaximumWidth(30)
                        delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
                        delete_btn.clicked.connect(lambda: self.remove_header_row(existing_row))
                        self.headers_table.setCellWidget(existing_row, 4, delete_btn)
                else:
                    # Add new local header
                    self.add_header_row(key=key, value=str(value), is_inherited=False, enabled=True)
        
        # Add one empty row if no headers
        if self.headers_table.rowCount() == 0:
            self.add_header_row()
    
    def _on_item_changed(self, item: QTableWidgetItem):
        """Handle item changed event."""
        row = item.row()
        col = item.column()
        
        # Update header count
        self.update_header_count()
        
        # Save local headers if this is a local header being edited
        if col in [1, 2]:  # Key or Value column
            source_item = self.headers_table.item(row, 3)
            if not source_item:
                return
            
            source_text = source_item.text()
            
            if source_text == "local":
                # Update existing local header
                key_item = self.headers_table.item(row, 1)
                value_item = self.headers_table.item(row, 2)
                if key_item and value_item:
                    key = key_item.text().strip()
                    value = value_item.text().strip()
                    if key:
                        self.local_headers[key] = value
                    # Clean up: remove keys that are now empty
                    self._cleanup_local_headers()
            elif not source_text or source_text == "":
                # New row being edited - mark as local when key is entered
                key_item = self.headers_table.item(row, 1)
                if key_item and key_item.text().strip():
                    # This is a new local header
                    source_item.setText("local")
                    source_item.setForeground(Qt.GlobalColor.darkGreen)
                    # Make fields editable (they should already be, but ensure)
                    key_item.setFlags(key_item.flags() | Qt.ItemFlag.ItemIsEditable)
                    key_item.setForeground(Qt.GlobalColor.black)
                    value_item = self.headers_table.item(row, 2)
                    if value_item:
                        value_item.setFlags(value_item.flags() | Qt.ItemFlag.ItemIsEditable)
                        value_item.setForeground(Qt.GlobalColor.black)
                    # Add delete button
                    if not self.headers_table.cellWidget(row, 4):
                        delete_btn = QPushButton("×")
                        delete_btn.setMaximumWidth(30)
                        delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
                        delete_btn.clicked.connect(lambda: self.remove_header_row(row))
                        self.headers_table.setCellWidget(row, 4, delete_btn)
                    # Save to local headers
                    if value_item:
                        key = key_item.text().strip()
                        value = value_item.text().strip()
                        if key:
                            self.local_headers[key] = value
    
    def _cleanup_local_headers(self):
        """Remove local headers that no longer exist in the table."""
        # Get all local header keys from table
        local_keys_in_table = set()
        for r in range(self.headers_table.rowCount()):
            source_item = self.headers_table.item(r, 3)
            key_item = self.headers_table.item(r, 1)
            if source_item and source_item.text() == "local" and key_item:
                key = key_item.text().strip()
                if key:
                    local_keys_in_table.add(key)
        
        # Remove keys from local_headers that are not in table
        keys_to_remove = [k for k in self.local_headers.keys() if k not in local_keys_in_table]
        for k in keys_to_remove:
            del self.local_headers[k]

    def get_headers_json(self) -> str:
        """Get enabled headers as JSON string."""
        headers = self.get_headers()
        return json.dumps(headers, indent=2)

    def set_headers_from_json(self, json_str: str):
        """Set headers from JSON string."""
        try:
            headers = json.loads(json_str) if json_str.strip() else {}
            if isinstance(headers, dict):
                self.set_headers(headers)
            else:
                raise ValueError("Headers must be a JSON object")
        except json.JSONDecodeError as e:
            QMessageBox.warning(self, "Invalid JSON", f"Error parsing JSON: {str(e)}")
    
    def update_header_count(self):
        """Update header count in parent tab if available (counts enabled headers)."""
        # Count enabled headers
        enabled_count = 0
        total_count = 0
        for row in range(self.headers_table.rowCount()):
            key_item = self.headers_table.item(row, 1)
            if key_item and key_item.text().strip():
                total_count += 1
                checkbox = self.headers_table.cellWidget(row, 0)
                if checkbox and checkbox.isChecked():
                    enabled_count += 1
        
        # Update tab text with enabled count
        count = enabled_count
        
        # Use stored reference if available
        if self.tab_widget is not None and self.tab_index is not None:
            self.tab_widget.setTabText(self.tab_index, f"Headers ({count})" if count > 0 else "Headers")
            return
        
        # Fallback: Try to find parent tab widget
        parent = self.parent()
        while parent:
            if isinstance(parent, QTabWidget):
                for i in range(parent.count()):
                    widget = parent.widget(i)
                    # Check if this widget contains the headers editor
                    if widget == self or (hasattr(widget, 'findChildren') and 
                                         self in widget.findChildren(HeadersEditor)):
                        current_text = parent.tabText(i)
                        # Extract base name (remove count if exists)
                        base_name = current_text.split(" (")[0] if " (" in current_text else current_text
                        if base_name == "Headers":
                            parent.setTabText(i, f"Headers ({count})" if count > 0 else "Headers")
                        break
                break
            parent = parent.parent()

