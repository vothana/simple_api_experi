"""Main PyQt6 window."""

from PyQt6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QStatusBar,
    QMenuBar,
    QMenu,
    QMessageBox,
    QSplitter,
    QApplication,
    QPushButton,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QShowEvent

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from gui.widgets.user_creation_tab import UserCreationTab
from gui.widgets.login_tab import LoginTab
from gui.widgets.api_test_tab import ApiTestTab
from gui.widgets.runner_tab import RunnerTab
from gui.widgets.results_viewer import ResultsViewer
from gui.widgets.config_panel import ConfigPanel
from gui.widgets.variables_reference_window import VariablesReferenceWindow
from config.settings import AppSettings


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        """Initialize main window."""
        super().__init__()
        self.settings = AppSettings()
        self._centered = False  # Track if window has been centered
        self.init_ui()

    def init_ui(self):
        """Initialize UI components."""
        self.setWindowTitle("API Pentesting Tool")
        
        # Set window size
        window_width = 1200
        window_height = 800
        self.resize(window_width, window_height)

        # Create menu bar
        self.create_menu_bar()

        # Create central widget with tabs
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)  # Remove margins for floating button
        central_widget.setLayout(main_layout)

        # Create horizontal splitter for tabs and config panel
        self.content_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        self.content_splitter.addWidget(self.tab_widget)

        # Create config panel (side panel) with max width
        self.config_panel = ConfigPanel(self.settings, self)
        self.config_panel.setMaximumWidth(600)
        self.config_panel.setMinimumWidth(250)  # Minimum width for usability
        self.content_splitter.addWidget(self.config_panel)
        
        # Set stretch factors (tabs get more space)
        self.content_splitter.setStretchFactor(0, 3)
        self.content_splitter.setStretchFactor(1, 1)
        
        # Set initial sizes (config panel starts at 400px, tabs get the rest)
        main_layout.addWidget(self.content_splitter)

        # Create tabs
        self.user_creation_tab = UserCreationTab(self.settings, self)
        self.login_tab = LoginTab(self.settings, self)
        self.api_test_tab = ApiTestTab(self.settings, self)
        self.api_test_tab.main_window = self
        self.runner_tab = RunnerTab(self.settings, self)
        self.runner_tab.main_window = self
        self.results_viewer = ResultsViewer(self.settings, self)

        self.user_creation_tab_index = self.tab_widget.addTab(self.user_creation_tab, "User Creation")
        self.tab_widget.addTab(self.login_tab, "Login")
        self.tab_widget.addTab(self.api_test_tab, "API Testing")
        self.tab_widget.addTab(self.runner_tab, "Runner")
        self.tab_widget.addTab(self.results_viewer, "Results")
        
        # Hide User Creation tab by default
        self.tab_widget.setTabVisible(self.user_creation_tab_index, False)

        self.setCentralWidget(central_widget)

        # Create status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")

        # Connect signals
        self.config_panel.settings_changed.connect(self.on_settings_changed)
        self.config_panel.stop_requested.connect(self.on_stop_requested)
        self.config_panel.toggle_requested.connect(self.on_config_panel_toggle_requested)
        self.user_creation_tab.users_created.connect(self.on_users_created)
        self.login_tab.users_logged_in.connect(self.on_users_logged_in)
        self.api_test_tab.tests_completed.connect(self.on_tests_completed)
        self.runner_tab.tests_completed.connect(self.on_tests_completed)
        
        # Create floating variables reference button
        self.create_variables_button()
        
        # Variables reference window (created on demand)
        self.variables_window = None
        
        # Center window on screen (after all widgets are created)
        self.center_window()

    def create_menu_bar(self):
        """Create menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("File")

        exit_action = QAction("Exit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # View menu
        view_menu = menubar.addMenu("View")

        toggle_settings_action = QAction("Toggle Settings Panel", self)
        toggle_settings_action.setShortcut("Ctrl+S")
        toggle_settings_action.setCheckable(True)
        toggle_settings_action.setChecked(True)  # Panel is visible by default
        toggle_settings_action.triggered.connect(self.toggle_settings_panel)
        view_menu.addAction(toggle_settings_action)
        
        view_menu.addSeparator()
        
        toggle_user_creation_action = QAction("Show User Creation", self)
        toggle_user_creation_action.setCheckable(True)
        toggle_user_creation_action.setChecked(False)  # Tab is hidden by default
        toggle_user_creation_action.triggered.connect(self.toggle_user_creation_tab)
        view_menu.addAction(toggle_user_creation_action)
        
        # Store reference to toggle action for updating check state
        self.toggle_user_creation_action = toggle_user_creation_action

        # Tools menu
        tools_menu = menubar.addMenu("Tools")

        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.show_settings)
        tools_menu.addAction(settings_action)

        # Help menu
        help_menu = menubar.addMenu("Help")

        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
        # Store reference to toggle action for updating check state
        self.toggle_settings_action = toggle_settings_action

    def on_settings_changed(self, settings: AppSettings):
        """Handle settings change."""
        self.settings = settings
        # Update all tabs with new settings
        self.user_creation_tab.update_settings(settings)
        self.login_tab.update_settings(settings)
        self.api_test_tab.update_settings(settings)
        self.runner_tab.update_settings(settings)
        self.results_viewer.update_settings(settings)

    def on_users_created(self, users):
        """Handle users created event."""
        self.status_bar.showMessage(f"Created {len(users)} users", 3000)
        # Update login tab with new users
        self.login_tab.add_users(users)

    def on_users_logged_in(self, users):
        """Handle users logged in event."""
        logged_in_count = sum(1 for u in users if u.is_logged_in())
        self.status_bar.showMessage(f"Logged in {logged_in_count} users", 3000)
        # Update API test tab and runner tab with logged-in users
        self.api_test_tab.add_users(users)
        self.runner_tab.add_users(users)

    def on_tests_completed(self, results):
        """Handle tests completed event."""
        success_count = sum(1 for r in results if r.success)
        self.status_bar.showMessage(
            f"Completed {len(results)} tests ({success_count} successful)", 3000
        )
        # Update results viewer
        self.results_viewer.add_results(results)

    def toggle_settings_panel(self, checked: bool):
        """Toggle settings panel visibility."""
        if checked:
            # Show panel
            self.config_panel.show()
            # Ensure it's in the splitter
            if self.content_splitter.indexOf(self.config_panel) == -1:
                # Panel not in splitter, add it
                self.content_splitter.addWidget(self.config_panel)
                # Restore stretch factors
                self.content_splitter.setStretchFactor(0, 3)
                self.content_splitter.setStretchFactor(1, 1)
            # Update toggle button icon
            if hasattr(self.config_panel, 'toggle_btn'):
                self.config_panel.toggle_btn.setText("◀")
            self.status_bar.showMessage("Settings panel shown", 1000)
        else:
            # Hide panel
            self.config_panel.hide()
            # Remove from splitter to free up space
            self.config_panel.setParent(None)
            # Update toggle button icon (button won't be visible but update for when shown)
            if hasattr(self.config_panel, 'toggle_btn'):
                self.config_panel.toggle_btn.setText("▶")
            self.status_bar.showMessage("Settings panel hidden (Press Ctrl+S to show)", 2000)
    
    def on_config_panel_toggle_requested(self):
        """Handle toggle request from config panel button."""
        # Toggle the menu action state (which will trigger toggle_settings_panel)
        if hasattr(self, 'toggle_settings_action'):
            current_state = self.toggle_settings_action.isChecked()
            new_state = not current_state
            self.toggle_settings_action.setChecked(new_state)
            self.toggle_settings_panel(new_state)

    def show_settings(self):
        """Show settings dialog."""
        # Toggle settings panel to visible if hidden
        if not self.config_panel.isVisible():
            self.toggle_settings_action.setChecked(True)
            self.toggle_settings_panel(True)
        self.status_bar.showMessage("Settings are available in the Config Panel", 2000)

    def on_stop_requested(self):
        """Handle stop request from config panel."""
        self.status_bar.showMessage("🛑 Stopping all operations...", 3000)
        # Reset stop button after operations complete
        # This will be handled by each tab when they finish

    def center_window(self):
        """Center the window on the screen."""
        app = QApplication.instance()
        if app:
            # Get the screen geometry
            screen = app.primaryScreen()
            if screen:
                screen_geometry = screen.availableGeometry()
                # Calculate center position
                x = (screen_geometry.width() - self.width()) // 2
                y = (screen_geometry.height() - self.height()) // 2
                # Move window to center
                self.move(x, y)
    
    def showEvent(self, event: QShowEvent):
        """Override showEvent to center window on first show."""
        super().showEvent(event)
        # Center window on first show (only if not already positioned)
        if not self._centered:
            self.center_window()
            self._centered = True
    
    def toggle_user_creation_tab(self, checked: bool):
        """Toggle User Creation tab visibility."""
        if hasattr(self, 'user_creation_tab_index'):
            self.tab_widget.setTabVisible(self.user_creation_tab_index, checked)
            if checked:
                self.status_bar.showMessage("User Creation tab shown", 1000)
            else:
                self.status_bar.showMessage("User Creation tab hidden", 1000)
    
    def create_variables_button(self):
        """Create floating button for variables reference in top-right corner."""
        self.vars_button = QPushButton("📚")
        self.vars_button.setToolTip("Show available variables reference")
        self.vars_button.setFixedSize(40, 40)  # Square icon-only button
        self.vars_button.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                border-radius: 20px;
                font-size: 18px;
                font-weight: bold;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
        """)
        self.vars_button.clicked.connect(self.show_variables_reference)
        
        # Position button in top-right corner
        # We'll update position in resizeEvent
        self.vars_button.setParent(self)
        self.vars_button.raise_()  # Bring to front
        self.vars_button.show()
        self.update_variables_button_position()
    
    def update_variables_button_position(self):
        """Update floating button position to top-right corner."""
        if hasattr(self, 'vars_button'):
            # Get window geometry (accounting for frame)
            window_rect = self.frameGeometry()
            # Position in top-right with some margin, accounting for menu bar
            margin = 10
            menu_bar_height = self.menuBar().height() if self.menuBar() else 0
            x = window_rect.width() - self.vars_button.width() - margin
            y = margin + menu_bar_height
            self.vars_button.move(x, y)
    
    def resizeEvent(self, event):
        """Handle window resize to update floating button position."""
        super().resizeEvent(event)
        self.update_variables_button_position()
    
    def show_variables_reference(self):
        """Show variables reference window."""
        # Always recreate the window to get latest collection variables
        if self.variables_window is not None:
            self.variables_window.close()
        self.variables_window = VariablesReferenceWindow(self, self)
        # Position window to the right of main window, not covering content
        main_geometry = self.geometry()
        window_x = main_geometry.x() + main_geometry.width() + 10
        window_y = main_geometry.y()
        self.variables_window.move(window_x, window_y)
        self.variables_window.show()
        self.variables_window.raise_()
        self.variables_window.activateWindow()
    
    def show_about(self):
        """Show about dialog."""
        QMessageBox.about(
            self,
            "About API Pentesting Tool",
            "API Pentesting Tool\n\n"
            "A modern PyQt6 application for concurrent API testing and pentesting.\n\n"
            "Features:\n"
            "- Concurrent user creation\n"
            "- Bulk user login\n"
            "- Concurrent API testing\n"
            "- Configurable result export\n"
            "- System resource monitoring\n"
            "- Emergency stop button\n\n"
            "Developer: Vothana CHY\n"
            "Copyright © 2025",
        )

