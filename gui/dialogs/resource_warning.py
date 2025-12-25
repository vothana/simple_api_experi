"""Resource warning dialog."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QLabel, QPushButton, QTextEdit
from PyQt6.QtCore import Qt

from utils.resource_monitor import ResourceWarning


class ResourceWarningDialog(QDialog):
    """Dialog for displaying resource warnings."""

    def __init__(self, warnings: list[ResourceWarning], parent=None):
        """Initialize warning dialog."""
        super().__init__(parent)
        self.warnings = warnings
        self.init_ui()

    def init_ui(self):
        """Initialize UI."""
        self.setWindowTitle("Resource Warning")
        self.setModal(True)
        layout = QVBoxLayout()
        self.setLayout(layout)

        # Warning message
        message_label = QLabel("⚠️ System Resource Warnings Detected:")
        message_label.setStyleSheet("font-weight: bold; color: orange;")
        layout.addWidget(message_label)

        # Warning details
        warning_text = QTextEdit()
        warning_text.setReadOnly(True)
        warning_text.setMaximumHeight(200)

        warning_html = "<ul>"
        for warning in self.warnings:
            color = "red" if warning.level == "critical" else "orange"
            warning_html += f'<li style="color: {color};">'
            warning_html += f"<b>{warning.message}</b>"
            if warning.suggestion:
                warning_html += f"<br/>{warning.suggestion}"
            warning_html += "</li>"
        warning_html += "</ul>"

        warning_text.setHtml(warning_html)
        layout.addWidget(warning_text)

        # Buttons
        button_layout = QVBoxLayout()
        continue_btn = QPushButton("Continue Anyway")
        continue_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)

        button_layout.addWidget(continue_btn)
        button_layout.addWidget(cancel_btn)
        layout.addLayout(button_layout)

