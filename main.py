"""Main entry point for API Pentesting Tool."""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from PyQt6.QtWidgets import QApplication
from gui.main_window import MainWindow


def main():
    """Main function."""
    app = QApplication(sys.argv)
    app.setApplicationName("API Pentesting Tool")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

