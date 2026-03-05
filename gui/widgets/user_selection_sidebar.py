"""User selection sidebar widget."""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QCheckBox,
    QComboBox,
    QLineEdit,
    QPushButton,
    QGroupBox,
    QMessageBox,
)
from PyQt6.QtCore import Qt
from typing import List, Optional, Callable, Set
import json

from models.user import User


class UserSelectionSidebar(QWidget):
    """Sidebar widget for user selection with quick selection options."""
    
    def __init__(self, parent=None):
        """Initialize user selection sidebar."""
        super().__init__(parent)
        self.users: List[User] = []  # All users (full list)
        self.filtered_users: List[User] = []  # Filtered users (displayed list)
        self.main_window = None
        self.refresh_callback: Optional[Callable[[], None]] = None
        self._is_selecting = False  # Flag to prevent re-entrancy during rapid changes
        self.init_ui()
    
    def init_ui(self):
        """Initialize UI."""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Title
        title_label = QLabel("Select Users for Testing")
        title_label.setStyleSheet("font-weight: bold; font-size: 12px; padding: 5px;")
        layout.addWidget(title_label)
        
        # Quick selection
        quick_select_group = QGroupBox("Quick Select")
        quick_select_layout = QVBoxLayout()
        
        # Dropdown with preset options
        quick_select_combo_layout = QHBoxLayout()
        quick_select_combo_layout.addWidget(QLabel("Select:"))
        self.quick_select_combo = QComboBox()
        self.quick_select_combo.addItems(["5", "10", "25", "50", "100", "Custom"])
        self.quick_select_combo.currentTextChanged.connect(self.on_quick_select_changed)
        quick_select_combo_layout.addWidget(self.quick_select_combo)
        quick_select_layout.addLayout(quick_select_combo_layout)
        
        # Custom amount input (hidden by default)
        custom_input_layout = QHBoxLayout()
        custom_input_layout.addWidget(QLabel("Amount:"))
        self.custom_amount_edit = QLineEdit()
        self.custom_amount_edit.setPlaceholderText("Enter number")
        self.custom_amount_edit.setVisible(False)
        self.custom_amount_edit.returnPressed.connect(self.apply_custom_selection)
        custom_input_layout.addWidget(self.custom_amount_edit)
        
        apply_btn = QPushButton("Apply")
        apply_btn.setVisible(False)
        apply_btn.clicked.connect(self.apply_custom_selection)
        self.apply_btn = apply_btn
        custom_input_layout.addWidget(apply_btn)
        quick_select_layout.addLayout(custom_input_layout)
        
        quick_select_group.setLayout(quick_select_layout)
        layout.addWidget(quick_select_group)
        
        # Select all checkbox and refresh button
        select_all_layout = QHBoxLayout()
        self.select_all_checkbox = QCheckBox("Select All")
        self.select_all_checkbox.stateChanged.connect(self.on_select_all_changed)
        select_all_layout.addWidget(self.select_all_checkbox)
        select_all_layout.addStretch()
        
        # Add refresh button
        self.refresh_users_btn = QPushButton("🔄 Refresh")
        self.refresh_users_btn.setToolTip("Refresh users from Login tab")
        self.refresh_users_btn.clicked.connect(self.refresh_users)
        select_all_layout.addWidget(self.refresh_users_btn)
        
        layout.addLayout(select_all_layout)
        
        # Filter section
        filter_group = QGroupBox("Filters")
        filter_layout = QVBoxLayout()
        
        # Search by name/phone
        search_layout = QHBoxLayout()
        search_layout.addWidget(QLabel("🔍 Search:"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search by name or phone...")
        self.search_edit.textChanged.connect(self.apply_filters)
        search_layout.addWidget(self.search_edit)
        filter_layout.addLayout(search_layout)
        
        # Filter by IDs
        id_filter_layout = QHBoxLayout()
        id_filter_layout.addWidget(QLabel("🆔 Filter IDs:"))
        self.id_filter_edit = QLineEdit()
        self.id_filter_edit.setPlaceholderText("Paste IDs: [id1,id2,id3] or id1,id2,id3")
        self.id_filter_edit.textChanged.connect(self.apply_filters)
        id_filter_layout.addWidget(self.id_filter_edit)
        filter_layout.addLayout(id_filter_layout)
        
        # Clear filters button
        clear_filters_btn = QPushButton("Clear Filters")
        clear_filters_btn.clicked.connect(self.clear_filters)
        filter_layout.addWidget(clear_filters_btn)
        
        # Filter status label
        self.filter_status_label = QLabel("")
        self.filter_status_label.setStyleSheet("color: #666; font-size: 10px;")
        filter_layout.addWidget(self.filter_status_label)
        
        filter_group.setLayout(filter_layout)
        layout.addWidget(filter_group)
        
        # User list
        self.user_list = QListWidget()
        layout.addWidget(self.user_list)
    
    def on_quick_select_changed(self, text: str):
        """Handle quick select dropdown change."""
        # Prevent re-entrancy during rapid changes
        if self._is_selecting:
            return
        
        if text == "Custom":
            self.custom_amount_edit.setVisible(True)
            self.apply_btn.setVisible(True)
        else:
            self.custom_amount_edit.setVisible(False)
            self.apply_btn.setVisible(False)
            if text.isdigit():
                self.select_n_users(int(text))
    
    def apply_custom_selection(self):
        """Apply custom selection amount."""
        if self._is_selecting:
            return
        
        try:
            amount = int(self.custom_amount_edit.text())
            if amount > 0:
                self.select_n_users(amount)
        except ValueError:
            pass
    
    def select_n_users(self, n: int):
        """Select first N users from filtered list."""
        if self._is_selecting:
            return
        
        self._is_selecting = True
        
        try:
            total_count = self.user_list.count()
            if total_count == 0:
                return
            
            count = min(n, total_count)
            
            # Temporarily block signals to prevent checkbox state change events
            self.select_all_checkbox.blockSignals(True)
            
            # First, uncheck all items
            for i in range(total_count):
                item = self.user_list.item(i)
                if item:
                    item.setCheckState(Qt.CheckState.Unchecked)
            
            # Then, check the first N items
            for i in range(count):
                item = self.user_list.item(i)
                if item:
                    item.setCheckState(Qt.CheckState.Checked)
            
            # Update select all checkbox state
            if count == total_count:
                self.select_all_checkbox.setCheckState(Qt.CheckState.Checked)
            else:
                self.select_all_checkbox.setCheckState(Qt.CheckState.Unchecked)
            
            # Re-enable signals
            self.select_all_checkbox.blockSignals(False)
        finally:
            self._is_selecting = False
    
    def add_users(self, users: List[User]):
        """Add users to the list."""
        # Filter to only logged-in users
        logged_in = [u for u in users if u.is_logged_in()]
        self.users = logged_in
        self.apply_filters()  # Apply current filters and update list
        
        # Update select all checkbox state
        if len(logged_in) == 0:
            self.select_all_checkbox.setCheckState(Qt.CheckState.Unchecked)
    
    def update_user_list(self):
        """Update user list widget."""
        # Store current selections before clearing
        selected_user_ids: Set[str] = set()
        for i in range(self.user_list.count()):
            item = self.user_list.item(i)
            if item and item.checkState() == Qt.CheckState.Checked:
                user = item.data(Qt.ItemDataRole.UserRole)
                if user and user._id:
                    selected_user_ids.add(str(user._id))
        
        # Clear and repopulate
        self.user_list.clear()
        
        for user in self.filtered_users:
            phone = user.phone or "N/A"
            name = f"{user.first_name or ''} {user.last_name or ''}".strip() or "N/A"
            item_text = f"Phone: {phone} | Name: {name}"
            
            # Create checkable item
            item = QListWidgetItem(item_text)
            item.setData(Qt.ItemDataRole.UserRole, user)  # Store user reference
            
            # Restore selection state if user was previously selected
            if user._id and str(user._id) in selected_user_ids:
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
            
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            self.user_list.addItem(item)
        
        # Update filter status
        total_count = len(self.users)
        filtered_count = len(self.filtered_users)
        if filtered_count < total_count:
            self.filter_status_label.setText(f"Showing {filtered_count} of {total_count} users")
        else:
            self.filter_status_label.setText("")
        
        # Update select all checkbox state
        if filtered_count == 0:
            self.select_all_checkbox.setCheckState(Qt.CheckState.Unchecked)
        elif filtered_count > 0:
            # Check if all filtered items are selected
            all_selected = all(
                self.user_list.item(i).checkState() == Qt.CheckState.Checked
                for i in range(filtered_count)
            )
            self.select_all_checkbox.blockSignals(True)
            self.select_all_checkbox.setCheckState(
                Qt.CheckState.Checked if all_selected else Qt.CheckState.Unchecked
            )
            self.select_all_checkbox.blockSignals(False)
    
    def on_select_all_changed(self, state):
        """Handle select all checkbox."""
        # Prevent re-entrancy if we're in the middle of a quick select operation
        if self._is_selecting:
            return
        
        check_state = Qt.CheckState.Checked if state == Qt.CheckState.Checked.value else Qt.CheckState.Unchecked
        for i in range(self.user_list.count()):
            item = self.user_list.item(i)
            if item:
                item.setCheckState(check_state)
        
        # Update quick select combo to reflect "Select All" state
        if check_state == Qt.CheckState.Checked:
            total = self.user_list.count()
            # Set combo to match the total count if it's one of the preset values
            if str(total) in ["5", "10", "25", "50", "100"]:
                index = self.quick_select_combo.findText(str(total))
                if index >= 0:
                    self.quick_select_combo.blockSignals(True)
                    self.quick_select_combo.setCurrentIndex(index)
                    self.quick_select_combo.blockSignals(False)
    
    def get_selected_users(self) -> List[User]:
        """Get selected users."""
        selected = []
        for i in range(self.user_list.count()):
            item = self.user_list.item(i)
            if item and item.checkState() == Qt.CheckState.Checked:
                user = item.data(Qt.ItemDataRole.UserRole)
                if user:
                    selected.append(user)
        return selected
    
    def has_users(self) -> bool:
        """Check if there are any users (filtered)."""
        return len(self.filtered_users) > 0
    
    def set_main_window(self, main_window):
        """Set main window reference for refresh functionality."""
        self.main_window = main_window
    
    def set_refresh_callback(self, callback: Callable[[], None]):
        """Set refresh callback function."""
        self.refresh_callback = callback
    
    def refresh_users(self):
        """Refresh users from Login tab."""
        # Try using callback first
        if self.refresh_callback:
            self.refresh_callback()
            return
        
        # Fallback to accessing main_window directly
        if not self.main_window:
            QMessageBox.warning(self, "Error", "Cannot access main window.")
            return
        
        # Get logged-in users from login tab
        if hasattr(self.main_window, 'login_tab'):
            login_tab = self.main_window.login_tab
            # Get all users from login tab that are logged in
            logged_in_users = [u for u in login_tab.users if u.is_logged_in()]
            
            if logged_in_users:
                self.add_users(logged_in_users)
                # Show status message if parent has status_text
                parent = self.parent()
                while parent:
                    if hasattr(parent, 'status_text'):
                        parent.status_text.append(f"✅ Refreshed: Found {len(logged_in_users)} logged-in users")
                        break
                    parent = parent.parent()
            else:
                self.users = []
                self.filtered_users = []
                self.clear_filters()
                # Show status message if parent has status_text
                parent = self.parent()
                while parent:
                    if hasattr(parent, 'status_text'):
                        parent.status_text.append("⚠️ No logged-in users found in Login tab")
                        break
                    parent = parent.parent()
        else:
            QMessageBox.warning(self, "Error", "Cannot access Login tab.")
    
    def parse_id_filter(self, text: str) -> Set[str]:
        """Parse ID filter input and return set of IDs."""
        if not text or not text.strip():
            return set()
        
        text = text.strip()
        ids = set()
        
        # Try JSON array format: ["id1", "id2", "id3"] or [id1, id2, id3]
        if text.startswith('[') and text.endswith(']'):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    ids.update(str(id_val).strip() for id_val in parsed if id_val)
                    return ids
            except (json.JSONDecodeError, ValueError):
                pass
        
        # Try comma-separated: id1,id2,id3
        if ',' in text:
            ids.update(id_val.strip() for id_val in text.split(',') if id_val.strip())
            return ids
        
        # Try space-separated: id1 id2 id3
        if ' ' in text:
            ids.update(id_val.strip() for id_val in text.split() if id_val.strip())
            return ids
        
        # Single ID
        if text:
            ids.add(text.strip())
        
        return ids
    
    def apply_filters(self):
        """Apply search and ID filters to user list."""
        search_text = self.search_edit.text().strip().lower()
        id_filter_text = self.id_filter_edit.text().strip()
        
        # Get ID filter set
        filter_ids = self.parse_id_filter(id_filter_text) if id_filter_text else set()
        
        # Filter users
        filtered = []
        for user in self.users:
            # Apply search filter
            matches_search = True
            if search_text:
                phone_str = str(user.phone or "").lower()
                first_name = (user.first_name or "").lower()
                last_name = (user.last_name or "").lower()
                full_name = f"{first_name} {last_name}".strip()
                
                matches_search = (
                    search_text in phone_str or
                    search_text in first_name or
                    search_text in last_name or
                    search_text in full_name
                )
            
            # Apply ID filter
            matches_id = True
            if filter_ids:
                user_id_str = str(user._id or "").strip()
                matches_id = user_id_str in filter_ids
            
            # User must match both filters (AND logic)
            if matches_search and matches_id:
                filtered.append(user)
        
        self.filtered_users = filtered
        self.update_user_list()
    
    def clear_filters(self):
        """Clear all filters and show all users."""
        self.search_edit.clear()
        self.id_filter_edit.clear()
        self.apply_filters()

