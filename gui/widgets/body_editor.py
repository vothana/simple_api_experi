"""Body editor widget with multiple body type options."""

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
    QComboBox,
    QTextEdit,
    QFileDialog,
    QMessageBox,
    QGroupBox,
)
from PyQt6.QtCore import Qt
from typing import Dict, Optional, Any
from enum import Enum


class BodyType(Enum):
    """Body content types."""
    NONE = "none"
    FORM_DATA = "form-data"
    URL_ENCODED = "x-www-form-urlencoded"
    RAW = "raw"
    BINARY = "binary"
    GRAPHQL = "graphql"


class BodyEditor(QWidget):
    """Body editor with multiple body type options."""

    def __init__(self, parent=None):
        """Initialize body editor."""
        super().__init__(parent)
        self.current_body_type = BodyType.NONE
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Body type selector
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Body Type:"))
        self.body_type_combo = QComboBox()
        self.body_type_combo.addItems([
            "none",
            "form-data",
            "x-www-form-urlencoded",
            "raw",
            "binary",
            "GraphQL"
        ])
        self.body_type_combo.currentTextChanged.connect(self.on_body_type_changed)
        type_layout.addWidget(self.body_type_combo)
        type_layout.addStretch()
        layout.addLayout(type_layout)

        # Body content widget (stacked)
        self.body_stack = QWidget()
        self.body_stack_layout = QVBoxLayout()
        self.body_stack.setLayout(self.body_stack_layout)
        layout.addWidget(self.body_stack)

        # Initialize all body type widgets
        self.init_body_widgets()

        # Set initial body type
        self.on_body_type_changed("none")

    def init_body_widgets(self):
        """Initialize widgets for all body types."""
        # None widget
        self.none_widget = QWidget()
        none_layout = QVBoxLayout()
        none_label = QLabel("No body data will be sent with this request.")
        none_label.setStyleSheet("color: gray; padding: 20px;")
        none_layout.addWidget(none_label)
        none_layout.addStretch()
        self.none_widget.setLayout(none_layout)

        # Form-data widget
        self.form_data_widget = QWidget()
        form_data_layout = QVBoxLayout()
        self.form_data_table = QTableWidget()
        self.form_data_table.setColumnCount(4)
        self.form_data_table.setHorizontalHeaderLabels(["Key", "Value", "Type", ""])
        self.form_data_table.horizontalHeader().setStretchLastSection(False)
        self.form_data_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.form_data_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.form_data_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.form_data_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.form_data_table.setColumnWidth(2, 100)
        self.form_data_table.setColumnWidth(3, 80)
        self.form_data_table.setMinimumHeight(200)
        form_data_layout.addWidget(self.form_data_table)

        form_data_buttons = QHBoxLayout()
        add_form_btn = QPushButton("+ Add Field")
        add_form_btn.clicked.connect(lambda: self.add_form_data_row())
        form_data_buttons.addWidget(add_form_btn)
        form_data_buttons.addStretch()
        form_data_layout.addLayout(form_data_buttons)
        self.form_data_widget.setLayout(form_data_layout)

        # URL-encoded widget
        self.urlencoded_widget = QWidget()
        urlencoded_layout = QVBoxLayout()
        self.urlencoded_table = QTableWidget()
        self.urlencoded_table.setColumnCount(3)
        self.urlencoded_table.setHorizontalHeaderLabels(["Key", "Value", ""])
        self.urlencoded_table.horizontalHeader().setStretchLastSection(False)
        self.urlencoded_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.urlencoded_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.urlencoded_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.urlencoded_table.setColumnWidth(2, 80)
        self.urlencoded_table.setMinimumHeight(200)
        urlencoded_layout.addWidget(self.urlencoded_table)

        urlencoded_buttons = QHBoxLayout()
        add_urlencoded_btn = QPushButton("+ Add Field")
        add_urlencoded_btn.clicked.connect(lambda: self.add_urlencoded_row())
        urlencoded_buttons.addWidget(add_urlencoded_btn)
        urlencoded_buttons.addStretch()
        urlencoded_layout.addLayout(urlencoded_buttons)
        self.urlencoded_widget.setLayout(urlencoded_layout)

        # Raw widget (JSON with pretty formatting)
        self.raw_widget = QWidget()
        raw_layout = QVBoxLayout()
        raw_buttons = QHBoxLayout()
        self.pretty_json_btn = QPushButton("Pretty JSON")
        self.pretty_json_btn.clicked.connect(self.pretty_json)
        raw_buttons.addWidget(self.pretty_json_btn)
        raw_buttons.addStretch()
        raw_layout.addLayout(raw_buttons)

        self.raw_text_edit = QTextEdit()
        self.raw_text_edit.setPlaceholderText('{"key": "value"}')
        self.raw_text_edit.setMinimumHeight(200)
        raw_layout.addWidget(self.raw_text_edit)
        self.raw_widget.setLayout(raw_layout)

        # Binary widget
        self.binary_widget = QWidget()
        binary_layout = QVBoxLayout()
        binary_buttons = QHBoxLayout()
        self.binary_file_btn = QPushButton("Select File")
        self.binary_file_btn.clicked.connect(self.select_binary_file)
        self.binary_file_path = QLabel("No file selected")
        binary_buttons.addWidget(self.binary_file_btn)
        binary_buttons.addWidget(self.binary_file_path)
        binary_buttons.addStretch()
        binary_layout.addLayout(binary_buttons)
        self.binary_widget.setLayout(binary_layout)

        # GraphQL widget
        self.graphql_widget = QWidget()
        graphql_layout = QVBoxLayout()
        graphql_layout.addWidget(QLabel("Query:"))
        self.graphql_query_edit = QTextEdit()
        self.graphql_query_edit.setPlaceholderText("query { ... }")
        self.graphql_query_edit.setMinimumHeight(150)
        graphql_layout.addWidget(self.graphql_query_edit)

        graphql_layout.addWidget(QLabel("Variables (JSON):"))
        self.graphql_vars_edit = QTextEdit()
        self.graphql_vars_edit.setPlaceholderText('{"key": "value"}')
        self.graphql_vars_edit.setMinimumHeight(100)
        graphql_layout.addWidget(self.graphql_vars_edit)
        self.graphql_widget.setLayout(graphql_layout)

        # Add initial rows
        self.add_form_data_row()
        self.add_urlencoded_row()

    def on_body_type_changed(self, body_type: str):
        """Handle body type change."""
        # Clear current widget
        while self.body_stack_layout.count():
            item = self.body_stack_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)

        # Show appropriate widget
        if body_type == "none":
            self.current_body_type = BodyType.NONE
            self.body_stack_layout.addWidget(self.none_widget)
        elif body_type == "form-data":
            self.current_body_type = BodyType.FORM_DATA
            self.body_stack_layout.addWidget(self.form_data_widget)
        elif body_type == "x-www-form-urlencoded":
            self.current_body_type = BodyType.URL_ENCODED
            self.body_stack_layout.addWidget(self.urlencoded_widget)
        elif body_type == "raw":
            self.current_body_type = BodyType.RAW
            self.body_stack_layout.addWidget(self.raw_widget)
        elif body_type == "binary":
            self.current_body_type = BodyType.BINARY
            self.body_stack_layout.addWidget(self.binary_widget)
        elif body_type == "GraphQL":
            self.current_body_type = BodyType.GRAPHQL
            self.body_stack_layout.addWidget(self.graphql_widget)

    def add_form_data_row(self):
        """Add a new form-data row."""
        row = self.form_data_table.rowCount()
        self.form_data_table.insertRow(row)

        key_item = QTableWidgetItem("")
        self.form_data_table.setItem(row, 0, key_item)

        value_item = QTableWidgetItem("")
        self.form_data_table.setItem(row, 1, value_item)

        type_combo = QComboBox()
        type_combo.addItems(["Text", "File"])
        self.form_data_table.setCellWidget(row, 2, type_combo)

        delete_btn = QPushButton("×")
        delete_btn.setMaximumWidth(30)
        delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
        delete_btn.clicked.connect(lambda: self.form_data_table.removeRow(row))
        self.form_data_table.setCellWidget(row, 3, delete_btn)

    def add_urlencoded_row(self):
        """Add a new urlencoded row."""
        row = self.urlencoded_table.rowCount()
        self.urlencoded_table.insertRow(row)

        key_item = QTableWidgetItem("")
        self.urlencoded_table.setItem(row, 0, key_item)

        value_item = QTableWidgetItem("")
        self.urlencoded_table.setItem(row, 1, value_item)

        delete_btn = QPushButton("×")
        delete_btn.setMaximumWidth(30)
        delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
        delete_btn.clicked.connect(lambda: self.urlencoded_table.removeRow(row))
        self.urlencoded_table.setCellWidget(row, 2, delete_btn)

    def pretty_json(self):
        """Format JSON in raw editor."""
        try:
            text = self.raw_text_edit.toPlainText().strip()
            if text:
                parsed = json.loads(text)
                formatted = json.dumps(parsed, indent=2, ensure_ascii=False)
                self.raw_text_edit.setPlainText(formatted)
            else:
                QMessageBox.information(self, "Info", "No JSON to format.")
        except json.JSONDecodeError as e:
            QMessageBox.warning(self, "Invalid JSON", f"Error parsing JSON: {str(e)}")

    def select_binary_file(self):
        """Select binary file."""
        file_path, _ = QFileDialog.getOpenFileName(self, "Select Binary File")
        if file_path:
            self.binary_file_path.setText(file_path)

    def get_body(self) -> tuple[Optional[Any], str]:
        """
        Get body data based on current body type.

        Returns:
            Tuple of (body_data, body_type_string)
        """
        if self.current_body_type == BodyType.NONE:
            return None, "none"
        elif self.current_body_type == BodyType.FORM_DATA:
            data = {}
            files = []
            for row in range(self.form_data_table.rowCount()):
                key_item = self.form_data_table.item(row, 0)
                value_item = self.form_data_table.item(row, 1)
                type_combo = self.form_data_table.cellWidget(row, 2)
                if key_item:
                    key = key_item.text().strip()
                    if key:
                        if type_combo and type_combo.currentText() == "File":
                            if value_item:
                                file_path = value_item.text().strip()
                                if file_path:
                                    files.append({"key": key, "path": file_path})
                        else:
                            value = value_item.text().strip() if value_item else ""
                            data[key] = value
            return {"data": data, "files": files}, "form-data"
        elif self.current_body_type == BodyType.URL_ENCODED:
            data = {}
            for row in range(self.urlencoded_table.rowCount()):
                key_item = self.urlencoded_table.item(row, 0)
                value_item = self.urlencoded_table.item(row, 1)
                if key_item:
                    key = key_item.text().strip()
                    if key:
                        value = value_item.text().strip() if value_item else ""
                        data[key] = value
            return data, "x-www-form-urlencoded"
        elif self.current_body_type == BodyType.RAW:
            text = self.raw_text_edit.toPlainText().strip()
            if text:
                try:
                    # Try to parse as JSON
                    return json.loads(text), "raw"
                except json.JSONDecodeError:
                    # Return as string if not valid JSON
                    return text, "raw"
            return None, "raw"
        elif self.current_body_type == BodyType.BINARY:
            file_path = self.binary_file_path.text()
            if file_path and file_path != "No file selected":
                return {"file_path": file_path}, "binary"
            return None, "binary"
        elif self.current_body_type == BodyType.GRAPHQL:
            query = self.graphql_query_edit.toPlainText().strip()
            vars_text = self.graphql_vars_edit.toPlainText().strip()
            variables = {}
            if vars_text:
                try:
                    variables = json.loads(vars_text)
                except json.JSONDecodeError:
                    pass
            return {"query": query, "variables": variables}, "graphql"
        return None, "none"

    def set_body(self, body_data: Any, body_type: str):
        """Set body data."""
        # Set body type
        index = self.body_type_combo.findText(body_type)
        if index >= 0:
            self.body_type_combo.setCurrentIndex(index)
            self.on_body_type_changed(body_type)

        # Set body data based on type
        if body_type == "form-data" and isinstance(body_data, dict):
            if "data" in body_data:
                # Clear and populate form-data table
                self.form_data_table.setRowCount(0)
                for key, value in body_data["data"].items():
                    self.add_form_data_row()
                    row = self.form_data_table.rowCount() - 1
                    self.form_data_table.item(row, 0).setText(key)
                    self.form_data_table.item(row, 1).setText(str(value))
        elif body_type == "x-www-form-urlencoded" and isinstance(body_data, dict):
            self.urlencoded_table.setRowCount(0)
            for key, value in body_data.items():
                self.add_urlencoded_row()
                row = self.urlencoded_table.rowCount() - 1
                self.urlencoded_table.item(row, 0).setText(key)
                self.urlencoded_table.item(row, 1).setText(str(value))
        elif body_type == "raw":
            if isinstance(body_data, dict):
                self.raw_text_edit.setPlainText(json.dumps(body_data, indent=2))
            else:
                self.raw_text_edit.setPlainText(str(body_data))
        elif body_type == "graphql" and isinstance(body_data, dict):
            if "query" in body_data:
                self.graphql_query_edit.setPlainText(body_data["query"])
            if "variables" in body_data:
                self.graphql_vars_edit.setPlainText(json.dumps(body_data["variables"], indent=2))

