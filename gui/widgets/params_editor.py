"""Params editor widget for URL and query parameters."""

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
    QTabWidget,
    QCheckBox,
)
from PyQt6.QtCore import Qt
from typing import Dict, Optional, List, Tuple


class ParamsEditor(QWidget):
    """Params editor with URL params and query params tabs."""

    def __init__(self, parent=None):
        """Initialize params editor."""
        super().__init__(parent)
        self.tab_widget = None
        self.tab_index = None
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Create tab widget for URL params and query params
        self.params_tabs = QTabWidget()
        layout.addWidget(self.params_tabs)

        # Query Params tab
        query_tab = QWidget()
        query_layout = QVBoxLayout()
        query_tab.setLayout(query_layout)

        self.query_table = QTableWidget()
        self.query_table.setColumnCount(4)
        self.query_table.setHorizontalHeaderLabels(["Key", "Value", "Enabled", ""])
        self.query_table.horizontalHeader().setStretchLastSection(False)
        self.query_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.query_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.query_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.query_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.query_table.setColumnWidth(2, 60)
        self.query_table.setColumnWidth(3, 80)
        self.query_table.setMinimumHeight(200)
        query_layout.addWidget(self.query_table)

        query_buttons = QHBoxLayout()
        add_query_btn = QPushButton("+ Add Query Param")
        add_query_btn.clicked.connect(lambda: self.add_param_row(self.query_table))
        query_buttons.addWidget(add_query_btn)
        query_buttons.addStretch()
        query_layout.addLayout(query_buttons)

        self.params_tabs.addTab(query_tab, "Query Params (0)")

        # URL Params tab (path parameters)
        url_tab = QWidget()
        url_layout = QVBoxLayout()
        url_tab.setLayout(url_layout)

        self.url_table = QTableWidget()
        self.url_table.setColumnCount(3)
        self.url_table.setHorizontalHeaderLabels(["Key", "Value", ""])
        self.url_table.horizontalHeader().setStretchLastSection(False)
        self.url_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.url_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.url_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.url_table.setColumnWidth(2, 80)
        self.url_table.setMinimumHeight(200)
        url_layout.addWidget(self.url_table)

        url_buttons = QHBoxLayout()
        add_url_btn = QPushButton("+ Add URL Param")
        add_url_btn.clicked.connect(lambda: self.add_param_row(self.url_table))
        url_buttons.addWidget(add_url_btn)
        url_buttons.addStretch()
        url_layout.addLayout(url_buttons)

        self.params_tabs.addTab(url_tab, "URL Params (0)")

        # Add initial empty rows
        self.add_param_row(self.query_table)
        self.add_param_row(self.url_table)

        # Connect table changes to update count
        self.query_table.itemChanged.connect(self.update_counts)
        self.url_table.itemChanged.connect(self.update_counts)

    def add_param_row(self, table: QTableWidget):
        """Add a new parameter row."""
        row = table.rowCount()
        table.insertRow(row)

        # Key input
        key_item = QTableWidgetItem("")
        table.setItem(row, 0, key_item)

        # Value input
        value_item = QTableWidgetItem("")
        table.setItem(row, 1, value_item)

        # Enabled checkbox (only for query params)
        if table == self.query_table:
            enabled_check = QCheckBox()
            enabled_check.setChecked(True)
            table.setCellWidget(row, 2, enabled_check)

        # Delete button
        delete_btn = QPushButton("×")
        delete_btn.setMaximumWidth(30)
        delete_btn.setStyleSheet("QPushButton { background-color: #dc3545; color: white; border-radius: 3px; }")
        delete_col = 3 if table == self.query_table else 2
        delete_btn.clicked.connect(lambda: self.remove_param_row(table, row))
        table.setCellWidget(row, delete_col, delete_btn)

    def remove_param_row(self, table: QTableWidget, row: int):
        """Remove a parameter row."""
        table.removeRow(row)
        self.update_counts()

    def update_counts(self):
        """Update parameter counts in tab labels."""
        query_count = self.get_enabled_query_params_count()
        url_count = self.get_url_params_count()

        if self.params_tabs.count() > 0:
            self.params_tabs.setTabText(0, f"Query Params ({query_count})")
        if self.params_tabs.count() > 1:
            self.params_tabs.setTabText(1, f"URL Params ({url_count})")

    def get_query_params(self) -> Dict[str, str]:
        """Get query parameters as dictionary."""
        params = {}
        for row in range(self.query_table.rowCount()):
            key_item = self.query_table.item(row, 0)
            value_item = self.query_table.item(row, 1)
            enabled_check = self.query_table.cellWidget(row, 2)
            
            if key_item and value_item and enabled_check and enabled_check.isChecked():
                key = key_item.text().strip()
                value = value_item.text().strip()
                if key:
                    params[key] = value
        return params

    def get_url_params(self) -> Dict[str, str]:
        """Get URL parameters (path parameters) as dictionary."""
        params = {}
        for row in range(self.url_table.rowCount()):
            key_item = self.url_table.item(row, 0)
            value_item = self.url_table.item(row, 1)
            if key_item and value_item:
                key = key_item.text().strip()
                value = value_item.text().strip()
                if key:
                    params[key] = value
        return params

    def get_enabled_query_params_count(self) -> int:
        """Get count of enabled query parameters."""
        count = 0
        for row in range(self.query_table.rowCount()):
            key_item = self.query_table.item(row, 0)
            enabled_check = self.query_table.cellWidget(row, 2)
            if key_item and enabled_check and enabled_check.isChecked():
                key = key_item.text().strip()
                if key:
                    count += 1
        return count

    def get_url_params_count(self) -> int:
        """Get count of URL parameters."""
        count = 0
        for row in range(self.url_table.rowCount()):
            key_item = self.url_table.item(row, 0)
            if key_item:
                key = key_item.text().strip()
                if key:
                    count += 1
        return count

    def set_query_params(self, params: Dict[str, str]):
        """Set query parameters from dictionary."""
        self.query_table.setRowCount(0)
        for key, value in params.items():
            self.add_param_row(self.query_table)
            row = self.query_table.rowCount() - 1
            self.query_table.item(row, 0).setText(key)
            self.query_table.item(row, 1).setText(str(value))
        if len(params) == 0:
            self.add_param_row(self.query_table)
        self.update_counts()

    def set_url_params(self, params: Dict[str, str]):
        """Set URL parameters from dictionary."""
        self.url_table.setRowCount(0)
        for key, value in params.items():
            self.add_param_row(self.url_table)
            row = self.url_table.rowCount() - 1
            self.url_table.item(row, 0).setText(key)
            self.url_table.item(row, 1).setText(str(value))
        if len(params) == 0:
            self.add_param_row(self.url_table)
        self.update_counts()

