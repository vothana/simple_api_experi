"""Advanced testing configuration widget."""

import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QCheckBox,
    QTableWidget,
    QTableWidgetItem,
    QPushButton,
    QHeaderView,
    QLabel,
    QSpinBox,
    QRadioButton,
    QButtonGroup,
    QFileDialog,
    QMessageBox,
    QLineEdit,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QDialog

from gui.dialogs.body_variation_dialog import BodyVariationDialog


class AdvancedTestingConfig(QWidget):
    """Advanced testing configuration widget."""

    config_changed = pyqtSignal()  # Emitted when config changes

    def __init__(self, parent=None):
        """Initialize advanced testing config."""
        super().__init__(parent)
        self.body_variations = []  # List of dicts: {body_data, body_type, name}
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Enable checkbox
        self.enable_checkbox = QCheckBox("Enable Advanced Testing")
        self.enable_checkbox.stateChanged.connect(self.on_enabled_changed)
        layout.addWidget(self.enable_checkbox)

        # Main config group (disabled by default)
        self.config_group = QGroupBox("Advanced Testing Configuration")
        self.config_group.setEnabled(False)
        config_layout = QVBoxLayout()
        self.config_group.setLayout(config_layout)

        # Body Variations Section
        body_group = QGroupBox("Body Variations")
        body_layout = QVBoxLayout()
        body_group.setLayout(body_layout)

        # Body variations table
        self.body_table = QTableWidget()
        self.body_table.setColumnCount(4)
        self.body_table.setHorizontalHeaderLabels(["#", "Name", "Body Type", "Body Data Preview"])
        self.body_table.horizontalHeader().setStretchLastSection(True)
        self.body_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.body_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.body_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.body_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.body_table.setColumnWidth(0, 40)
        self.body_table.setColumnWidth(2, 120)
        self.body_table.setMinimumHeight(150)
        self.body_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        body_layout.addWidget(self.body_table)

        # Body variations buttons
        body_buttons = QHBoxLayout()
        add_body_btn = QPushButton("+ Add Body Variation")
        add_body_btn.clicked.connect(self.add_body_variation)
        edit_body_btn = QPushButton("Edit")
        edit_body_btn.clicked.connect(self.edit_body_variation)
        delete_body_btn = QPushButton("Delete")
        delete_body_btn.clicked.connect(self.delete_body_variation)
        duplicate_body_btn = QPushButton("Duplicate")
        duplicate_body_btn.clicked.connect(self.duplicate_body_variation)
        import_btn = QPushButton("Import JSON")
        import_btn.clicked.connect(self.import_bodies_from_json)
        export_btn = QPushButton("Export JSON")
        export_btn.clicked.connect(self.export_bodies_to_json)
        
        body_buttons.addWidget(add_body_btn)
        body_buttons.addWidget(edit_body_btn)
        body_buttons.addWidget(delete_body_btn)
        body_buttons.addWidget(duplicate_body_btn)
        body_buttons.addStretch()
        body_buttons.addWidget(import_btn)
        body_buttons.addWidget(export_btn)
        body_layout.addLayout(body_buttons)

        config_layout.addWidget(body_group)

        # Multiple Calls Section
        calls_group = QGroupBox("Multiple Calls Configuration")
        calls_layout = QVBoxLayout()
        calls_group.setLayout(calls_layout)

        # Call count
        call_count_layout = QHBoxLayout()
        call_count_layout.addWidget(QLabel("Number of Calls:"))
        self.call_count_spinbox = QSpinBox()
        self.call_count_spinbox.setMinimum(1)
        self.call_count_spinbox.setMaximum(100)
        self.call_count_spinbox.setValue(1)
        self.call_count_spinbox.valueChanged.connect(self.on_config_changed)
        call_count_layout.addWidget(self.call_count_spinbox)
        call_count_layout.addStretch()
        calls_layout.addLayout(call_count_layout)

        # Execution mode
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("Execution Mode:"))
        self.mode_button_group = QButtonGroup()
        self.simultaneous_radio = QRadioButton("Simultaneous")
        self.sequential_radio = QRadioButton("Sequential with delay")
        self.simultaneous_radio.setChecked(True)
        self.mode_button_group.addButton(self.simultaneous_radio, 0)
        self.mode_button_group.addButton(self.sequential_radio, 1)
        self.simultaneous_radio.toggled.connect(self.on_mode_changed)
        self.sequential_radio.toggled.connect(self.on_mode_changed)
        mode_layout.addWidget(self.simultaneous_radio)
        mode_layout.addWidget(self.sequential_radio)
        mode_layout.addStretch()
        calls_layout.addLayout(mode_layout)

        # Delay between calls (only for sequential)
        delay_calls_layout = QHBoxLayout()
        delay_calls_layout.addWidget(QLabel("Delay Between Calls (ms):"))
        self.delay_calls_spinbox = QSpinBox()
        self.delay_calls_spinbox.setMinimum(0)
        self.delay_calls_spinbox.setMaximum(60000)
        self.delay_calls_spinbox.setValue(500)
        self.delay_calls_spinbox.setEnabled(False)  # Disabled for simultaneous
        self.delay_calls_spinbox.valueChanged.connect(self.on_config_changed)
        delay_calls_layout.addWidget(self.delay_calls_spinbox)
        delay_calls_layout.addStretch()
        calls_layout.addLayout(delay_calls_layout)

        config_layout.addWidget(calls_group)

        # Delay Settings Section
        delay_group = QGroupBox("Delay Settings")
        delay_layout = QVBoxLayout()
        delay_group.setLayout(delay_layout)

        # Delay between bodies
        delay_bodies_layout = QHBoxLayout()
        delay_bodies_layout.addWidget(QLabel("Delay Between Bodies (ms):"))
        self.delay_bodies_spinbox = QSpinBox()
        self.delay_bodies_spinbox.setMinimum(0)
        self.delay_bodies_spinbox.setMaximum(60000)
        self.delay_bodies_spinbox.setValue(500)
        self.delay_bodies_spinbox.valueChanged.connect(self.on_config_changed)
        delay_bodies_layout.addWidget(self.delay_bodies_spinbox)
        delay_bodies_layout.addStretch()
        delay_layout.addLayout(delay_bodies_layout)

        config_layout.addWidget(delay_group)

        layout.addWidget(self.config_group)

    def on_enabled_changed(self, state):
        """Handle enable checkbox change."""
        enabled = state == Qt.CheckState.Checked.value
        self.config_group.setEnabled(enabled)
        self.on_config_changed()

    def on_mode_changed(self):
        """Handle execution mode change."""
        is_sequential = self.sequential_radio.isChecked()
        self.delay_calls_spinbox.setEnabled(is_sequential)
        self.on_config_changed()

    def on_config_changed(self):
        """Handle any config change."""
        self.config_changed.emit()

    def is_enabled(self) -> bool:
        """Check if advanced testing is enabled."""
        return self.enable_checkbox.isChecked()

    def add_body_variation(self):
        """Add a new body variation."""
        dialog = BodyVariationDialog(variation_index=len(self.body_variations), parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            body_data, body_type = dialog.get_body()
            name = f"Body Variation {len(self.body_variations) + 1}"
            self.body_variations.append({
                "body_data": body_data,
                "body_type": body_type,
                "name": name
            })
            self.update_body_table()
            self.on_config_changed()

    def edit_body_variation(self):
        """Edit selected body variation."""
        selected_rows = self.body_table.selectedIndexes()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select a body variation to edit.")
            return
        
        row = selected_rows[0].row()
        if 0 <= row < len(self.body_variations):
            variation = self.body_variations[row]
            dialog = BodyVariationDialog(
                body_data=variation["body_data"],
                body_type=variation["body_type"],
                variation_index=row,
                parent=self
            )
            if dialog.exec() == QDialog.DialogCode.Accepted:
                body_data, body_type = dialog.get_body()
                variation["body_data"] = body_data
                variation["body_type"] = body_type
                self.update_body_table()
                self.on_config_changed()

    def delete_body_variation(self):
        """Delete selected body variation."""
        selected_rows = self.body_table.selectedIndexes()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select a body variation to delete.")
            return
        
        row = selected_rows[0].row()
        if 0 <= row < len(self.body_variations):
            reply = QMessageBox.question(
                self,
                "Confirm Delete",
                f"Delete body variation '{self.body_variations[row]['name']}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                del self.body_variations[row]
                self.update_body_table()
                self.on_config_changed()

    def duplicate_body_variation(self):
        """Duplicate selected body variation."""
        selected_rows = self.body_table.selectedIndexes()
        if not selected_rows:
            QMessageBox.warning(self, "No Selection", "Please select a body variation to duplicate.")
            return
        
        row = selected_rows[0].row()
        if 0 <= row < len(self.body_variations):
            variation = self.body_variations[row]
            # Deep copy
            import copy
            new_variation = copy.deepcopy(variation)
            new_variation["name"] = f"{variation['name']} (Copy)"
            self.body_variations.append(new_variation)
            self.update_body_table()
            self.on_config_changed()

    def import_bodies_from_json(self):
        """Import body variations from JSON file.
        
        Supports two formats:
        1. Body variation format: [{"body_type": "...", "body_data": {...}, "name": "..."}]
        2. Plain JSON array: [{...}, {...}] - converts each item to a raw body variation
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Body Variations",
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                if not isinstance(data, list):
                    QMessageBox.warning(self, "Invalid Format", "JSON file must contain an array.")
                    return
                
                imported_count = 0
                for idx, item in enumerate(data):
                    if isinstance(item, dict):
                        # Check if it's already in body variation format
                        if "body_type" in item and "body_data" in item:
                            # Standard body variation format
                            body_variation = {
                                "body_data": item.get("body_data"),
                                "body_type": item.get("body_type"),
                                "name": item.get("name", f"Body Variation {len(self.body_variations) + 1}")
                            }
                        else:
                            # Plain JSON object - convert to raw body variation
                            body_variation = {
                                "body_data": item,  # Use the entire object as body data
                                "body_type": "raw",  # Default to raw JSON
                                "name": item.get("name", f"Body Variation {len(self.body_variations) + 1}")
                            }
                        
                        self.body_variations.append(body_variation)
                        imported_count += 1
                
                if imported_count > 0:
                    self.update_body_table()
                    self.on_config_changed()
                    QMessageBox.information(self, "Import Success", f"Imported {imported_count} body variation(s).")
                else:
                    QMessageBox.warning(self, "Import Failed", "No valid items found in the file.")
            except json.JSONDecodeError as e:
                QMessageBox.critical(self, "JSON Error", f"Invalid JSON file: {str(e)}")
            except Exception as e:
                QMessageBox.critical(self, "Import Error", f"Error importing file: {str(e)}")

    def export_bodies_to_json(self):
        """Export body variations to JSON file."""
        if not self.body_variations:
            QMessageBox.warning(self, "No Data", "No body variations to export.")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Body Variations",
            "",
            "JSON Files (*.json);;All Files (*)"
        )
        if file_path:
            try:
                export_data = []
                for variation in self.body_variations:
                    export_data.append({
                        "body_type": variation["body_type"],
                        "body_data": variation["body_data"],
                        "name": variation.get("name", "Unnamed")
                    })
                
                with open(file_path, "w", encoding="utf-8") as f:
                    json.dump(export_data, f, indent=2, ensure_ascii=False)
                
                QMessageBox.information(self, "Export Success", f"Exported {len(export_data)} body variation(s).")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Error exporting file: {str(e)}")

    def update_body_table(self):
        """Update body variations table."""
        self.body_table.setRowCount(len(self.body_variations))
        for i, variation in enumerate(self.body_variations):
            # Index
            index_item = QTableWidgetItem(str(i + 1))
            index_item.setFlags(index_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.body_table.setItem(i, 0, index_item)
            
            # Name
            name_item = QTableWidgetItem(variation.get("name", f"Body Variation {i + 1}"))
            self.body_table.setItem(i, 1, name_item)
            
            # Body type
            type_item = QTableWidgetItem(variation.get("body_type", "none"))
            type_item.setFlags(type_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.body_table.setItem(i, 2, type_item)
            
            # Preview
            preview = self._get_body_preview(variation)
            preview_item = QTableWidgetItem(preview)
            preview_item.setFlags(preview_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.body_table.setItem(i, 3, preview_item)

    def _get_body_preview(self, variation):
        """Get preview text for body variation."""
        body_data = variation.get("body_data")
        body_type = variation.get("body_type", "none")
        
        if body_type == "none" or body_data is None:
            return "(No body)"
        
        try:
            if body_type == "raw":
                if isinstance(body_data, dict):
                    return json.dumps(body_data, ensure_ascii=False)[:100]
                return str(body_data)[:100]
            elif body_type == "form-data":
                if isinstance(body_data, dict) and "data" in body_data:
                    data = body_data["data"]
                    if isinstance(data, dict):
                        preview = ", ".join([f"{k}={v}" for k, v in list(data.items())[:3]])
                        if len(data) > 3:
                            preview += f" ... (+{len(data) - 3} more)"
                        return preview
                return str(body_data)[:100]
            elif body_type == "x-www-form-urlencoded":
                if isinstance(body_data, dict):
                    preview = ", ".join([f"{k}={v}" for k, v in list(body_data.items())[:3]])
                    if len(body_data) > 3:
                        preview += f" ... (+{len(body_data) - 3} more)"
                    return preview
                return str(body_data)[:100]
            elif body_type == "graphql":
                if isinstance(body_data, dict):
                    query = body_data.get("query", "")
                    return query[:100] if query else "(Empty query)"
                return str(body_data)[:100]
            elif body_type == "binary":
                if isinstance(body_data, dict):
                    file_path = body_data.get("file_path", "")
                    return f"File: {file_path}" if file_path else "(No file)"
                return str(body_data)[:100]
            else:
                return str(body_data)[:100]
        except Exception:
            return "(Preview unavailable)"

    def get_config(self) -> dict:
        """Get advanced testing configuration."""
        return {
            "enabled": self.is_enabled(),
            "body_variations": self.body_variations.copy(),
            "call_count": self.call_count_spinbox.value(),
            "call_mode": "sequential" if self.sequential_radio.isChecked() else "simultaneous",
            "delay_between_bodies_ms": self.delay_bodies_spinbox.value(),
            "delay_between_calls_ms": self.delay_calls_spinbox.value(),
        }

    def set_config(self, config: dict):
        """Set advanced testing configuration."""
        if not config:
            return
        
        # Enable checkbox
        self.enable_checkbox.setChecked(config.get("enabled", False))
        
        # Body variations
        self.body_variations = config.get("body_variations", [])
        self.update_body_table()
        
        # Call count
        self.call_count_spinbox.setValue(config.get("call_count", 1))
        
        # Call mode
        call_mode = config.get("call_mode", "simultaneous")
        if call_mode == "sequential":
            self.sequential_radio.setChecked(True)
        else:
            self.simultaneous_radio.setChecked(True)
        
        # Delays
        self.delay_bodies_spinbox.setValue(config.get("delay_between_bodies_ms", 500))
        self.delay_calls_spinbox.setValue(config.get("delay_between_calls_ms", 500))

    def get_body_variations(self) -> list:
        """Get list of body variations."""
        return self.body_variations.copy()

