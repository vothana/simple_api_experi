"""Dialog for editing body variations."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from PyQt6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
)
from PyQt6.QtCore import Qt

from gui.widgets.body_editor import BodyEditor


class BodyVariationDialog(QDialog):
    """Dialog for editing individual body variations."""

    def __init__(self, body_data=None, body_type="none", variation_index=None, parent=None):
        """Initialize body variation dialog."""
        super().__init__(parent)
        self.body_data = body_data
        self.body_type = body_type
        self.variation_index = variation_index
        self.body_editor = None
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        title = f"Edit Body Variation #{self.variation_index + 1}" if self.variation_index is not None else "Edit Body Variation"
        self.setWindowTitle(title)
        self.setModal(True)
        self.resize(800, 600)
        
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Title label
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: bold; font-size: 14px; padding: 10px;")
        layout.addWidget(title_label)

        # Body editor
        self.body_editor = BodyEditor(self)
        if self.body_data is not None and self.body_type:
            self.body_editor.set_body(self.body_data, self.body_type)
        layout.addWidget(self.body_editor)

        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.accept)
        save_btn.setDefault(True)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)

    def get_body(self):
        """Get body data and type from editor."""
        if self.body_editor:
            return self.body_editor.get_body()
        return None, "none"

