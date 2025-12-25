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
)
from PyQt6.QtCore import Qt
from typing import Dict, Optional


class HeadersEditor(QWidget):
    """Headers editor with key-value table interface."""

    def __init__(self, parent=None):
        """Initialize headers editor."""
        super().__init__(parent)
        self.tab_widget = None  # Reference to parent QTabWidget
        self.tab_index = None  # Index of this tab
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Headers table
        self.headers_table = QTableWidget()
        self.headers_table.setColumnCount(3)
        self.headers_table.setHorizontalHeaderLabels(["Key", "Value", ""])
        self.headers_table.horizontalHeader().setStretchLastSection(False)
        self.headers_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.headers_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.headers_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.headers_table.setColumnWidth(2, 80)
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

        # Add initial empty row
        self.add_header_row()
        
        # Connect table changes to update count
        self.headers_table.itemChanged.connect(self.update_header_count)

    def add_header_row(self):
        """Add a new header row."""
        row = self.headers_table.rowCount()
        self.headers_table.insertRow(row)

        # Key input
        key_item = QTableWidgetItem("")
        self.headers_table.setItem(row, 0, key_item)

        # Value input
        value_item = QTableWidgetItem("")
        self.headers_table.setItem(row, 1, value_item)

        # Delete button
        delete_btn = QPushButton("×")
        delete_btn.setMaximumWidth(30)
        delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
        delete_btn.clicked.connect(lambda: self.remove_header_row(row))
        self.headers_table.setCellWidget(row, 2, delete_btn)

    def remove_header_row(self, row: int):
        """Remove a header row."""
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
        current_headers = self.get_headers()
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
        """Get headers as dictionary."""
        headers = {}
        for row in range(self.headers_table.rowCount()):
            key_item = self.headers_table.item(row, 0)
            value_item = self.headers_table.item(row, 1)
            if key_item and value_item:
                key = key_item.text().strip()
                value = value_item.text().strip()
                if key:  # Only add non-empty keys
                    headers[key] = value
        return headers

    def set_headers(self, headers: Dict[str, str]):
        """Set headers from dictionary."""
        # Clear existing rows
        self.headers_table.setRowCount(0)

        # Add headers
        for key, value in headers.items():
            self.add_header_row()
            row = self.headers_table.rowCount() - 1
            self.headers_table.item(row, 0).setText(key)
            self.headers_table.item(row, 1).setText(str(value))

        # Add one empty row if no headers
        if len(headers) == 0:
            self.add_header_row()

    def get_headers_json(self) -> str:
        """Get headers as JSON string."""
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
        """Update header count in parent tab if available."""
        count = len(self.get_headers())
        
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

