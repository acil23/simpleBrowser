"""
Enhanced Tab Management
Tab groups, pinning, suspend/sleep, preview, unlimited quick access
"""

import json
from pathlib import Path
from datetime import datetime, timedelta
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QSize, QPoint, QUrl
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QMenu, QDialog, QLineEdit,
                             QColorDialog, QListWidget, QListWidgetItem,
                             QDialogButtonBox, QMessageBox, QFrame)
from PyQt6.QtGui import QColor, QPixmap, QPainter, QFont, QImage
from PyQt6.QtWebEngineCore import QWebEngineSettings


class TabGroup:
    """Tab group/collection"""
    
    def __init__(self, name, color="#6a9fb5", tabs=None):
        self.name = name
        self.color = color
        self.tabs = tabs or []  # List of tab indices
        self.created = datetime.now().isoformat()
        self.collapsed = False
    
    def to_dict(self):
        """Convert to dictionary for saving"""
        return {
            'name': self.name,
            'color': self.color,
            'tabs': self.tabs,
            'created': self.created,
            'collapsed': self.collapsed
        }
    
    @staticmethod
    def from_dict(data):
        """Create from dictionary"""
        group = TabGroup(data['name'], data.get('color', '#6a9fb5'))
        group.tabs = data.get('tabs', [])
        group.created = data.get('created', datetime.now().isoformat())
        group.collapsed = data.get('collapsed', False)
        return group


class TabGroupDialog(QDialog):
    """Dialog for creating/editing tab groups"""
    
    def __init__(self, group=None, parent=None):
        super().__init__(parent)
        self.group = group
        self.selected_color = group.color if group else "#6a9fb5"
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize dialog UI"""
        self.setWindowTitle("Tab Group" if not self.group else "Edit Group")
        self.setModal(True)
        self.setFixedWidth(400)
        
        layout = QVBoxLayout()
        
        # Name
        name_label = QLabel("Group Name:")
        name_label.setStyleSheet("color: #c8f0e0; font-size: 12px;")
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g., Work, Research, Shopping")
        if self.group:
            self.name_input.setText(self.group.name)
        
        # Color picker
        color_label = QLabel("Group Color:")
        color_label.setStyleSheet("color: #c8f0e0; font-size: 12px;")
        
        color_layout = QHBoxLayout()
        
        self.color_preview = QWidget()
        self.color_preview.setFixedSize(40, 40)
        self.color_preview.setStyleSheet(f"""
            QWidget {{
                background-color: {self.selected_color};
                border: 2px solid #6a9fb5;
                border-radius: 8px;
            }}
        """)
        
        color_btn = QPushButton("Choose Color")
        color_btn.clicked.connect(self.choose_color)
        
        # Preset colors
        preset_layout = QHBoxLayout()
        presets = [
            "#6a9fb5",  # Blue (default)
            "#8adfb5",  # Green
            "#f1fa8c",  # Yellow
            "#ff79c6",  # Pink
            "#bd93f9",  # Purple
            "#ff5555",  # Red
            "#ffb86c",  # Orange
        ]
        
        for color in presets:
            btn = QPushButton()
            btn.setFixedSize(30, 30)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color};
                    border: 2px solid #3a5a5a;
                    border-radius: 6px;
                }}
                QPushButton:hover {{
                    border: 2px solid #6a9fb5;
                }}
            """)
            btn.clicked.connect(lambda checked, c=color: self.set_color(c))
            preset_layout.addWidget(btn)
        
        color_layout.addWidget(self.color_preview)
        color_layout.addWidget(color_btn)
        color_layout.addStretch()
        
        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        # Styles
        input_style = """
            QLineEdit {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 6px;
                color: #c8f0e0;
                padding: 8px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 2px solid #6a9fb5;
            }
        """
        self.name_input.setStyleSheet(input_style)
        
        color_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a4a4a;
                border: 2px solid #6a9fb5;
                border-radius: 6px;
                color: #c8f0e0;
                padding: 8px 15px;
            }
            QPushButton:hover {
                background-color: #3a5a5a;
            }
        """)
        
        # Add to layout
        layout.addWidget(name_label)
        layout.addWidget(self.name_input)
        layout.addSpacing(10)
        layout.addWidget(color_label)
        layout.addLayout(color_layout)
        layout.addSpacing(5)
        layout.addLayout(preset_layout)
        layout.addSpacing(10)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
        
        self.setStyleSheet("""
            QDialog {
                background-color: #0a1a1a;
            }
            QDialogButtonBox QPushButton {
                background-color: #2a4a4a;
                border: 2px solid #6a9fb5;
                border-radius: 6px;
                color: #c8f0e0;
                padding: 8px 20px;
            }
            QDialogButtonBox QPushButton:hover {
                background-color: #3a5a5a;
            }
        """)
    
    def choose_color(self):
        """Open color picker dialog"""
        color = QColorDialog.getColor(QColor(self.selected_color), self)
        if color.isValid():
            self.set_color(color.name())
    
    def set_color(self, color):
        """Set selected color"""
        self.selected_color = color
        self.color_preview.setStyleSheet(f"""
            QWidget {{
                background-color: {color};
                border: 2px solid #6a9fb5;
                border-radius: 8px;
            }}
        """)
    
    def get_group_data(self):
        """Get group data from inputs"""
        return {
            'name': self.name_input.text().strip(),
            'color': self.selected_color
        }


class TabPreviewWidget(QWidget):
    """Tab preview on hover"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize preview UI"""
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Container
        container = QWidget()
        container_layout = QVBoxLayout()
        container_layout.setContentsMargins(0, 0, 0, 0)
        
        # Screenshot placeholder
        self.screenshot = QLabel()
        self.screenshot.setFixedSize(300, 200)
        self.screenshot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.screenshot.setStyleSheet("""
            QLabel {
                background-color: #1a1a1a;
                border: 2px solid #3a5a5a;
                border-radius: 5px;
                color: #6a9fb5;
            }
        """)
        
        # Title
        self.title_label = QLabel()
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label.setWordWrap(True)
        self.title_label.setStyleSheet("""
            QLabel {
                color: #c8f0e0;
                font-size: 12px;
                font-weight: bold;
                padding: 5px;
            }
        """)
        
        # URL
        self.url_label = QLabel()
        self.url_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.url_label.setStyleSheet("""
            QLabel {
                color: #6a9fb5;
                font-size: 10px;
                padding: 2px;
            }
        """)
        
        container_layout.addWidget(self.screenshot)
        container_layout.addWidget(self.title_label)
        container_layout.addWidget(self.url_label)
        
        container.setLayout(container_layout)
        container.setStyleSheet("""
            QWidget {
                background-color: #0a1a1a;
                border: 2px solid #6a9fb5;
                border-radius: 10px;
            }
        """)
        
        layout.addWidget(container)
        self.setLayout(layout)
    
    def show_preview(self, title, url, screenshot=None, position=None):
        """Show tab preview"""
        self.title_label.setText(title[:50] + "..." if len(title) > 50 else title)
        self.url_label.setText(url[:60] + "..." if len(url) > 60 else url)
        
        if screenshot and isinstance(screenshot, QPixmap):
            scaled = screenshot.scaled(
                self.screenshot.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.screenshot.setPixmap(scaled)
        else:
            self.screenshot.setText("Preview not available")
        
        if position:
            self.move(position)
        
        self.show()
        self.raise_()


class EnhancedTabData:
    """Extended tab data with new features"""
    
    def __init__(self, tab_widget):
        self.tab = tab_widget
        self.is_pinned = False
        self.is_suspended = False
        self.group_id = None
        self.last_active = datetime.now()
        self.suspended_url = None
        self.suspended_title = None
        self.memory_usage = 0  # Placeholder
    
    def pin(self):
        """Pin this tab"""
        self.is_pinned = True
    
    def unpin(self):
        """Unpin this tab"""
        self.is_pinned = False
    
    def suspend(self):
        """Suspend tab to save memory"""
        if not self.is_suspended and not self.is_pinned:
            self.suspended_url = self.tab.get_url()
            self.suspended_title = self.tab.get_title()
            self.is_suspended = True
            
            # Blank the page
            self.tab.setUrl(QUrl("about:blank"))
            
            return True
        return False
    
    def resume(self):
        """Resume suspended tab"""
        if self.is_suspended and self.suspended_url:
            self.tab.setUrl(QUrl(self.suspended_url))
            self.is_suspended = False
            self.suspended_url = None
            self.last_active = datetime.now()
            return True
        return False


class TabGroupManager:
    """Manage tab groups"""
    
    def __init__(self, config_dir):
        self.config_dir = Path(config_dir)
        self.groups_file = self.config_dir / "tab_groups.json"
        self.groups = {}  # id -> TabGroup
        self.next_id = 1
        self.load_groups()
    
    def create_group(self, name, color, tab_indices=None):
        """Create new tab group"""
        group = TabGroup(name, color, tab_indices or [])
        group_id = f"group_{self.next_id}"
        self.next_id += 1
        
        self.groups[group_id] = group
        self.save_groups()
        
        return group_id
    
    def add_tab_to_group(self, group_id, tab_index):
        """Add tab to group"""
        if group_id in self.groups:
            if tab_index not in self.groups[group_id].tabs:
                self.groups[group_id].tabs.append(tab_index)
                self.save_groups()
                return True
        return False
    
    def remove_tab_from_group(self, group_id, tab_index):
        """Remove tab from group"""
        if group_id in self.groups:
            if tab_index in self.groups[group_id].tabs:
                self.groups[group_id].tabs.remove(tab_index)
                self.save_groups()
                return True
        return False
    
    def delete_group(self, group_id):
        """Delete tab group"""
        if group_id in self.groups:
            del self.groups[group_id]
            self.save_groups()
            return True
        return False
    
    def get_group(self, group_id):
        """Get tab group by ID"""
        return self.groups.get(group_id)
    
    def get_all_groups(self):
        """Get all groups"""
        return list(self.groups.items())
    
    def save_groups(self):
        """Save groups to file"""
        data = {
            'next_id': self.next_id,
            'groups': {gid: group.to_dict() for gid, group in self.groups.items()}
        }
        
        try:
            with open(self.groups_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Failed to save tab groups: {e}")
    
    def load_groups(self):
        """Load groups from file"""
        if not self.groups_file.exists():
            return
        
        try:
            with open(self.groups_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.next_id = data.get('next_id', 1)
            groups_data = data.get('groups', {})
            
            self.groups = {
                gid: TabGroup.from_dict(gdata)
                for gid, gdata in groups_data.items()
            }
        except Exception as e:
            print(f"Failed to load tab groups: {e}")


class TabSuspendManager:
    """Manage automatic tab suspension"""
    
    def __init__(self, tab_manager):
        self.tab_manager = tab_manager
        self.enabled = True
        self.suspend_timeout = 30  # minutes
        
        # Timer for checking tabs
        self.check_timer = QTimer()
        self.check_timer.timeout.connect(self.check_tabs)
        self.check_timer.start(60000)  # Check every minute
    
    def check_tabs(self):
        """Check tabs for suspension"""
        if not self.enabled:
            return
        
        now = datetime.now()
        threshold = timedelta(minutes=self.suspend_timeout)
        
        for tab_data in self.tab_manager.enhanced_tabs.values():
            if tab_data.is_pinned or tab_data.is_suspended:
                continue
            
            # Check if inactive for threshold time
            if (now - tab_data.last_active) > threshold:
                # Don't suspend current tab
                current_tab = self.tab_manager.get_current_tab()
                if tab_data.tab != current_tab:
                    tab_data.suspend()
                    print(f"🔷 Suspended tab: {tab_data.suspended_title}")
    
    def set_enabled(self, enabled):
        """Enable/disable auto-suspend"""
        self.enabled = enabled
    
    def set_timeout(self, minutes):
        """Set suspend timeout in minutes"""
        self.suspend_timeout = minutes


class EnhancedTabManager:
    """
    Enhanced Tab Manager with all new features
    Extends existing TabManager
    """
    
    def __init__(self, original_tab_manager, config_dir):
        self.tab_manager = original_tab_manager
        self.config_dir = Path(config_dir)
        
        # Enhanced tab data
        self.enhanced_tabs = {}  # tab -> EnhancedTabData
        
        # Features
        self.group_manager = TabGroupManager(config_dir)
        self.suspend_manager = TabSuspendManager(self.tab_manager)
        self.preview_widget = TabPreviewWidget()
        
        # Quick access (unlimited)
        self.quick_access_map = {}  # key -> tab_index
    
    def add_tab(self, tab):
        """Add tab with enhanced data"""
        # Call original
        self.tab_manager.add_tab(tab)
        
        # Create enhanced data
        enhanced = EnhancedTabData(tab)
        self.enhanced_tabs[tab] = enhanced
        
        # Update last active on focus
        tab.loadFinished.connect(lambda: self.update_last_active(tab))
    
    def remove_tab(self, index):
        """Remove tab and cleanup"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            
            # Remove from groups
            for group_id, group in self.group_manager.get_all_groups():
                if index in group.tabs:
                    self.group_manager.remove_tab_from_group(group_id, index)
            
            # Remove enhanced data
            if tab in self.enhanced_tabs:
                del self.enhanced_tabs[tab]
            
            # Call original
            return self.tab_manager.remove_tab(index)
        
        return False
    
    def update_last_active(self, tab):
        """Update last active time for tab"""
        if tab in self.enhanced_tabs:
            self.enhanced_tabs[tab].last_active = datetime.now()
    
    # ========== Pin Feature ==========
    
    def pin_tab(self, index):
        """Pin tab at index"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            if tab in self.enhanced_tabs:
                self.enhanced_tabs[tab].pin()
                print(f"📌 Pinned tab: {tab.get_title()}")
                return True
        return False
    
    def unpin_tab(self, index):
        """Unpin tab at index"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            if tab in self.enhanced_tabs:
                self.enhanced_tabs[tab].unpin()
                print(f"📍 Unpinned tab: {tab.get_title()}")
                return True
        return False
    
    def is_pinned(self, index):
        """Check if tab is pinned"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            if tab in self.enhanced_tabs:
                return self.enhanced_tabs[tab].is_pinned
        return False
    
    # ========== Suspend Feature ==========
    
    # def suspend_tab(self, index):
    #     """Manually suspend tab"""
    #     if 0 <= index < len(self.tab_manager.tabs):
    #         tab = self.tab_manager.tabs[index]
    #         if tab in self.enhanced_tabs:
    #             if self.enhanced_tabs[tab].suspend():
    #                 print(f"💤 Suspended tab: {tab.get_title()}")
    #                 return True
    #     return False
    
    def suspend_tab(self, index):
        """Manually suspend tab"""
        print(f"DEBUG: Trying to suspend tab index {index}") # Tambah ini
        
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            
            # Cek apakah tab dikenali
            if tab in self.enhanced_tabs:
                print("DEBUG: Tab found in enhanced_tabs, executing suspend...") # Tambah ini
                if self.enhanced_tabs[tab].suspend():
                    print(f"💤 Suspended tab: {tab.get_title()}")
                    return True
            else:
                print("DEBUG: GAGAL! Tab tidak ditemukan di self.enhanced_tabs") # Tambah ini
                
        return False
    
    def resume_tab(self, index):
        """Resume suspended tab"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            if tab in self.enhanced_tabs:
                if self.enhanced_tabs[tab].resume():
                    print(f"▶️ Resumed tab")
                    return True
        return False
    
    def is_suspended(self, index):
        """Check if tab is suspended"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            if tab in self.enhanced_tabs:
                return self.enhanced_tabs[tab].is_suspended
        return False
    
    # ========== Group Feature ==========
    
    def create_group(self, name, color, tab_indices=None):
        """Create new tab group"""
        return self.group_manager.create_group(name, color, tab_indices)
    
    def add_to_group(self, group_id, tab_index):
        """Add tab to group"""
        if self.group_manager.add_tab_to_group(group_id, tab_index):
            # Update tab data
            if 0 <= tab_index < len(self.tab_manager.tabs):
                tab = self.tab_manager.tabs[tab_index]
                if tab in self.enhanced_tabs:
                    self.enhanced_tabs[tab].group_id = group_id
            return True
        return False
    
    def remove_from_group(self, group_id, tab_index):
        """Remove tab from group"""
        return self.group_manager.remove_tab_from_group(group_id, tab_index)
    
    def get_group_tabs(self, group_id):
        """Get all tabs in a group"""
        group = self.group_manager.get_group(group_id)
        if group:
            return [(idx, self.tab_manager.tabs[idx]) 
                    for idx in group.tabs 
                    if idx < len(self.tab_manager.tabs)]
        return []
    
    # ========== Preview Feature ==========
    
    def show_tab_preview(self, index, position):
        """Show preview for tab"""
        if 0 <= index < len(self.tab_manager.tabs):
            tab = self.tab_manager.tabs[index]
            title = tab.get_title()
            url = tab.get_url()
            
            # Get screenshot (simplified - would need actual implementation)
            screenshot = None
            
            self.preview_widget.show_preview(title, url, screenshot, position)
    
    def hide_tab_preview(self):
        """Hide tab preview"""
        self.preview_widget.hide()
    
    # ========== Quick Access ==========
    
    def set_quick_access(self, key, tab_index):
        """Set quick access key for tab (unlimited)"""
        self.quick_access_map[key] = tab_index
        print(f"⚡ Quick access set: {key} → Tab {tab_index + 1}")
    
    def get_quick_access(self, key):
        """Get tab index from quick access key"""
        return self.quick_access_map.get(key)
    
    def clear_quick_access(self, key):
        """Clear quick access key"""
        if key in self.quick_access_map:
            del self.quick_access_map[key]


# Integration instructions:
"""
1. In main.py, replace TabManager initialization:
   
   from enhanced_tabs import EnhancedTabManager
   
   # Create original tab manager
   self.tab_manager = TabManager(self.tab_stack, self.sidebar)
   
   # Wrap with enhanced manager
   config_dir = Path.home() / ".config" / "minimal-browser"
   self.enhanced_tab_manager = EnhancedTabManager(self.tab_manager, config_dir)

2. Add new shortcuts in setup_shortcuts():
   
   # Pin/Unpin tab
   QShortcut(QKeySequence("Ctrl+Shift+P"), self, self.toggle_pin_tab)
   
   # Suspend/Resume tab
   QShortcut(QKeySequence("Ctrl+Shift+S"), self, self.toggle_suspend_tab)
   
   # Create tab group
   QShortcut(QKeySequence("Ctrl+Shift+G"), self, self.create_tab_group_dialog)
   
   # Quick access (any key combination)
   # Example: Ctrl+Alt+[A-Z] for 26 quick access slots
   for char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
       QShortcut(QKeySequence(f"Ctrl+Alt+{char}"), self,
                lambda c=char: self.quick_access_tab(c))

3. Add methods to MinimalBrowser:
   
   def toggle_pin_tab(self):
       index = self.tab_manager.current_index
       if self.enhanced_tab_manager.is_pinned(index):
           self.enhanced_tab_manager.unpin_tab(index)
       else:
           self.enhanced_tab_manager.pin_tab(index)
   
   def toggle_suspend_tab(self):
       index = self.tab_manager.current_index
       if self.enhanced_tab_manager.is_suspended(index):
           self.enhanced_tab_manager.resume_tab(index)
       else:
           self.enhanced_tab_manager.suspend_tab(index)
   
   def create_tab_group_dialog(self):
       # Show dialog to create group with selected tabs
       pass
   
   def quick_access_tab(self, key):
       # Toggle quick access for current tab or switch to tab
       current = self.tab_manager.current_index
       stored = self.enhanced_tab_manager.get_quick_access(key)
       
       if stored is not None:
           # Switch to stored tab
           self.tab_manager.switch_to_tab(stored)
       else:
           # Set current tab as quick access
           self.enhanced_tab_manager.set_quick_access(key, current)
"""