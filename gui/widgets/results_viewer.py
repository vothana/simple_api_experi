"""Results viewer widget."""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QFileDialog,
    QMessageBox,
    QGroupBox,
    QComboBox,
    QLineEdit,
)
from PyQt6.QtCore import Qt

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from config.settings import AppSettings
from models.result import TestResult
from core.result_handler import ResultHandler, ExportFormat


class ResultsViewer(QWidget):
    """Results viewer widget."""

    def __init__(self, settings: AppSettings, parent=None):
        """Initialize results viewer."""
        super().__init__(parent)
        self.settings = settings
        self.result_handler = ResultHandler(settings.results_directory)
        self.results = []
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Controls
        controls_group = QGroupBox("Controls")
        controls_layout = QVBoxLayout()

        # Filter
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel("Filter:"))
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText("Search...")
        self.filter_edit.textChanged.connect(self.apply_filter)
        filter_layout.addWidget(self.filter_edit)

        # Export format
        filter_layout.addWidget(QLabel("Export Format:"))
        self.export_format_combo = QComboBox()
        self.export_format_combo.addItems(["preview", "separate", "merged"])
        self.export_format_combo.setCurrentText(self.settings.default_export_format)
        filter_layout.addWidget(self.export_format_combo)

        # Export button
        self.export_btn = QPushButton("Export Results")
        self.export_btn.clicked.connect(self.export_results)
        filter_layout.addWidget(self.export_btn)

        controls_layout.addLayout(filter_layout)
        controls_group.setLayout(controls_layout)
        layout.addWidget(controls_group)

        # Results table
        self.results_table = QTableWidget()
        self.results_table.setColumnCount(6)
        self.results_table.setHorizontalHeaderLabels([
            "User ID",
            "Endpoint",
            "Method",
            "Status",
            "Response Time (ms)",
            "Success",
        ])
        self.results_table.horizontalHeader().setStretchLastSection(True)
        self.results_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.results_table.itemDoubleClicked.connect(self.show_result_details)
        layout.addWidget(self.results_table)

        # Status
        self.status_label = QLabel("No results")
        layout.addWidget(self.status_label)

    def add_results(self, results: list[TestResult]):
        """Add results to viewer."""
        self.results.extend(results)
        self.update_table()

    def update_table(self):
        """Update results table."""
        self.results_table.setRowCount(len(self.results))
        for i, result in enumerate(self.results):
            self.results_table.setItem(i, 0, QTableWidgetItem(str(result.user_id)))
            self.results_table.setItem(i, 1, QTableWidgetItem(result.endpoint))
            self.results_table.setItem(i, 2, QTableWidgetItem(result.method))
            status_code = result.response.get("status_code", "N/A")
            self.results_table.setItem(i, 3, QTableWidgetItem(str(status_code)))
            self.results_table.setItem(i, 4, QTableWidgetItem(f"{result.response_time_ms:.2f}"))
            success_text = "✓" if result.success else "✗"
            self.results_table.setItem(i, 5, QTableWidgetItem(success_text))

        self.status_label.setText(f"Total results: {len(self.results)}")

    def apply_filter(self):
        """Apply filter to results."""
        filter_text = self.filter_edit.text().lower()
        if not filter_text:
            self.update_table()
            return

        filtered_results = [
            r for r in self.results
            if filter_text in str(r.user_id).lower()
            or filter_text in r.endpoint.lower()
            or filter_text in r.method.lower()
        ]

        self.results_table.setRowCount(len(filtered_results))
        for i, result in enumerate(filtered_results):
            self.results_table.setItem(i, 0, QTableWidgetItem(str(result.user_id)))
            self.results_table.setItem(i, 1, QTableWidgetItem(result.endpoint))
            self.results_table.setItem(i, 2, QTableWidgetItem(result.method))
            status_code = result.response.get("status_code", "N/A")
            self.results_table.setItem(i, 3, QTableWidgetItem(str(status_code)))
            self.results_table.setItem(i, 4, QTableWidgetItem(f"{result.response_time_ms:.2f}"))
            success_text = "✓" if result.success else "✗"
            self.results_table.setItem(i, 5, QTableWidgetItem(success_text))

        self.status_label.setText(f"Filtered results: {len(filtered_results)} / {len(self.results)}")

    def show_result_details(self, item: QTableWidgetItem):
        """Show detailed result information."""
        row = item.row()
        if row < len(self.results):
            result = self.results[row]
            import json
            details = f"""
User ID: {result.user_id}
Endpoint: {result.endpoint}
Method: {result.method}
Status Code: {result.response.get('status_code', 'N/A')}
Response Time: {result.response_time_ms:.2f} ms
Success: {result.success}
Timestamp: {result.timestamp}

Request:
{json.dumps(result.request, indent=2)}

Response:
{json.dumps(result.response, indent=2)}

Error: {result.error or 'None'}
"""
            QMessageBox.information(self, "Result Details", details)

    def export_results(self):
        """Export results."""
        if not self.results:
            QMessageBox.warning(self, "No Results", "No results to export.")
            return

        export_format = ExportFormat(self.export_format_combo.currentText())

        if export_format == ExportFormat.PREVIEW:
            QMessageBox.information(self, "Preview Mode", "Results are in preview mode. Select 'separate' or 'merged' to export.")
            return

        file_path = None
        if export_format == ExportFormat.MERGED:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Export Results", "results.json", "JSON Files (*.json)"
            )

        try:
            export_info = self.result_handler.export(self.results, export_format, file_path)
            QMessageBox.information(self, "Export Complete", f"Exported {len(self.results)} results.\n{export_info}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export results: {str(e)}")

    def update_settings(self, settings: AppSettings):
        """Update settings."""
        self.settings = settings
        self.result_handler = ResultHandler(settings.results_directory)

