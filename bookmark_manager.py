"""
Enhanced Bookmark Manager
Folder organization, tags, search, and import/export
"""

import json
import os
from pathlib import Path
from datetime import datetime
from PyQt6.QtCore import Qt, QObject, pyqtSignal, QMimeData
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QScrollArea, QTreeWidget,
                             QTreeWidgetItem, QDialog, QDialogButtonBox, QComboBox,
                             QFileDialog, QMessageBox, QMenu, QInputDialog)
from PyQt6.QtGui import QFont, QColor, QDrag, QCursor


class BookmarkDialog(QDialog):
    """Dialog for adding/editing bookmarks"""
    
    def __init__(self, folders, bookmark=None, parent=None):
        super().__init__(parent)
        self.folders = folders
        self.bookmark = bookmark
        self.setup_ui()
        
        if bookmark:
            self.title_input.setText(bookmark.get('title', ''))
            self.url_input.setText(bookmark.get('url', ''))
            self.tags_input.setText(', '.join(bookmark.get('tags', [])))
            folder = bookmark.get('folder', 'Unsorted')
            index = self.folder_combo.findText(folder)
            if index >= 0:
                self.folder_combo.setCurrentIndex(index)
    
    def setup_ui(self):
        """Initialize dialog UI"""
        self.setWindowTitle("Add Bookmark" if not self.bookmark else "Edit Bookmark")
        self.setModal(True)
        self.setFixedWidth(500)
        
        layout = QVBoxLayout()
        
        # Title
        title_label = QLabel("Title:")
        title_label.setStyleSheet("color: #c8f0e0; font-size: 12px;")
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Bookmark title")
        
        # URL
        url_label = QLabel("URL:")
        url_label.setStyleSheet("color: #c8f0e0; font-size: 12px;")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://example.com")
        
        # Folder
        folder_label = QLabel("Folder:")
        folder_label.setStyleSheet("color: #c8f0e0; font-size: 12px;")
        self.folder_combo = QComboBox()
        self.folder_combo.addItems(self.folders)
        
        # Tags
        tags_label = QLabel("Tags (comma separated):")
        tags_label.setStyleSheet("color: #c8f0e0; font-size: 12px;")
        self.tags_input = QLineEdit()
        self.tags_input.setPlaceholderText("work, important, read-later")
        
        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        
        # Style inputs
        input_style = """
            QLineEdit, QComboBox {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 6px;
                color: #c8f0e0;
                padding: 8px;
                font-size: 12px;
            }
            QLineEdit:focus, QComboBox:focus {
                border: 2px solid #6a9fb5;
            }
        """
        self.title_input.setStyleSheet(input_style)
        self.url_input.setStyleSheet(input_style)
        self.folder_combo.setStyleSheet(input_style)
        self.tags_input.setStyleSheet(input_style)
        
        # Add to layout
        layout.addWidget(title_label)
        layout.addWidget(self.title_input)
        layout.addWidget(url_label)
        layout.addWidget(self.url_input)
        layout.addWidget(folder_label)
        layout.addWidget(self.folder_combo)
        layout.addWidget(tags_label)
        layout.addWidget(self.tags_input)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
        
        # Style dialog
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
                font-size: 12px;
            }
            QDialogButtonBox QPushButton:hover {
                background-color: #3a5a5a;
                border: 2px solid #8adfb5;
            }
        """)
    
    def get_bookmark_data(self):
        """Get bookmark data from inputs"""
        tags = [t.strip() for t in self.tags_input.text().split(',') if t.strip()]
        
        return {
            'title': self.title_input.text().strip(),
            'url': self.url_input.text().strip(),
            'folder': self.folder_combo.currentText(),
            'tags': tags,
            'created': self.bookmark.get('created', datetime.now().isoformat()) if self.bookmark else datetime.now().isoformat(),
            'modified': datetime.now().isoformat()
        }


class BookmarkTreeItem(QTreeWidgetItem):
    """Custom tree item for bookmarks"""
    
    def __init__(self, bookmark_data, parent=None):
        super().__init__(parent)
        self.bookmark_data = bookmark_data
        self.is_folder = bookmark_data.get('is_folder', False)
        
        if self.is_folder:
            self.setText(0, f"📁 {bookmark_data['name']}")
            self.setForeground(0, QColor("#8adfb5"))
        else:
            title = bookmark_data.get('title', 'Untitled')
            tags = bookmark_data.get('tags', [])
            tag_str = f" [{', '.join(tags)}]" if tags else ""
            self.setText(0, f"🔖 {title}{tag_str}")
            self.setForeground(0, QColor("#c8f0e0"))
            
            # Show URL as tooltip
            self.setToolTip(0, bookmark_data.get('url', ''))


class BookmarkManagerWidget(QWidget):
    """Enhanced bookmark manager with folders and tags"""
    
    open_url = pyqtSignal(str)
    
    def __init__(self, bookmarks_file, parent=None):
        super().__init__(parent)
        self.bookmarks_file = bookmarks_file
        self.bookmarks = self.load_bookmarks()
        self.setup_ui()
        self.populate_tree()
    
    def setup_ui(self):
        """Initialize bookmark manager UI"""
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle("Bookmark Manager")
        self.setGeometry(100, 100, 900, 600)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header = self.create_header()
        
        # Search bar
        search_bar = self.create_search_bar()
        
        # Main content: Tree + Details
        content = QHBoxLayout()
        
        # Left: Tree view
        tree_container = QWidget()
        tree_layout = QVBoxLayout()
        tree_layout.setContentsMargins(10, 10, 10, 10)
        
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.tree.setDragDropMode(QTreeWidget.DragDropMode.InternalMove)
        self.tree.setStyleSheet("""
            QTreeWidget {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 10px;
                color: #c8f0e0;
                font-size: 13px;
                padding: 5px;
            }
            QTreeWidget::item {
                padding: 8px;
                border-radius: 5px;
            }
            QTreeWidget::item:selected {
                background-color: #3a5a5a;
                border: 1px solid #6a9fb5;
            }
            QTreeWidget::item:hover {
                background-color: #2a4a4a;
            }
        """)
        
        tree_layout.addWidget(self.tree)
        tree_container.setLayout(tree_layout)
        
        # Right: Details panel
        self.details_panel = self.create_details_panel()
        
        content.addWidget(tree_container, stretch=2)
        content.addWidget(self.details_panel, stretch=1)
        
        layout.addWidget(header)
        layout.addWidget(search_bar)
        layout.addLayout(content)
        
        self.setLayout(layout)
        
        # Style
        self.setStyleSheet("""
            QWidget {
                background-color: #0a1a1a;
            }
        """)
    
    def create_header(self):
        """Create header widget"""
        header = QWidget()
        header.setFixedHeight(70)
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 10, 20, 10)
        
        # Title
        title = QLabel("⭐ Bookmark Manager")
        title.setStyleSheet("""
            QLabel {
                color: #6adfb5;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        
        # Buttons
        self.add_bookmark_btn = QPushButton("➕ Add Bookmark")
        self.add_bookmark_btn.clicked.connect(self.add_bookmark)
        
        self.add_folder_btn = QPushButton("📁 New Folder")
        self.add_folder_btn.clicked.connect(self.add_folder)
        
        self.import_btn = QPushButton("📥 Import")
        self.import_btn.clicked.connect(self.import_bookmarks)
        
        self.export_btn = QPushButton("📤 Export")
        self.export_btn.clicked.connect(self.export_bookmarks)
        
        for btn in [self.add_bookmark_btn, self.add_folder_btn, self.import_btn, self.export_btn]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #2a4a4a;
                    border: 2px solid #6a9fb5;
                    border-radius: 8px;
                    color: #c8f0e0;
                    padding: 8px 15px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #3a5a5a;
                    border: 2px solid #8adfb5;
                }
            """)
        
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self.add_bookmark_btn)
        layout.addWidget(self.add_folder_btn)
        layout.addWidget(self.import_btn)
        layout.addWidget(self.export_btn)
        
        header.setLayout(layout)
        return header
    
    def create_search_bar(self):
        """Create search bar"""
        bar = QWidget()
        bar.setFixedHeight(60)
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 10, 20, 10)
        
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search bookmarks by title, URL, or tags...")
        self.search_input.textChanged.connect(self.search_bookmarks)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 8px;
                color: #c8f0e0;
                padding: 10px 15px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 2px solid #6a9fb5;
            }
        """)
        
        self.filter_combo = QComboBox()
        self.filter_combo.addItems(['All Bookmarks', 'Recent', 'Most Visited'])
        self.filter_combo.currentTextChanged.connect(self.apply_filter)
        self.filter_combo.setStyleSheet("""
            QComboBox {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 8px;
                color: #c8f0e0;
                padding: 10px 15px;
                font-size: 13px;
                min-width: 150px;
            }
        """)
        
        layout.addWidget(self.search_input, stretch=3)
        layout.addWidget(self.filter_combo, stretch=1)
        
        bar.setLayout(layout)
        return bar
    
    def create_details_panel(self):
        """Create details panel for selected bookmark"""
        panel = QWidget()
        panel.setFixedWidth(250)
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        # Title
        title = QLabel("Details")
        title.setStyleSheet("""
            QLabel {
                color: #6adfb5;
                font-size: 14px;
                font-weight: bold;
                padding: 10px;
            }
        """)
        
        # Details container
        self.details_container = QWidget()
        self.details_layout = QVBoxLayout()
        self.details_layout.setContentsMargins(10, 10, 10, 10)
        
        self.detail_title = QLabel("Select a bookmark")
        self.detail_title.setWordWrap(True)
        self.detail_title.setStyleSheet("color: #8ab8a8; font-size: 12px;")
        
        self.detail_url = QLabel("")
        self.detail_url.setWordWrap(True)
        self.detail_url.setStyleSheet("color: #6a9fb5; font-size: 11px;")
        
        self.detail_folder = QLabel("")
        self.detail_folder.setStyleSheet("color: #8ab8a8; font-size: 11px;")
        
        self.detail_tags = QLabel("")
        self.detail_tags.setWordWrap(True)
        self.detail_tags.setStyleSheet("color: #8ab8a8; font-size: 11px;")
        
        self.detail_created = QLabel("")
        self.detail_created.setStyleSheet("color: #6a8a8a; font-size: 10px;")
        
        # Action buttons
        self.open_detail_btn = QPushButton("🌐 Open")
        self.open_detail_btn.clicked.connect(self.open_selected_bookmark)
        
        self.edit_detail_btn = QPushButton("✏️ Edit")
        self.edit_detail_btn.clicked.connect(self.edit_selected_bookmark)
        
        self.delete_detail_btn = QPushButton("🗑 Delete")
        self.delete_detail_btn.clicked.connect(self.delete_selected_bookmark)
        
        for btn in [self.open_detail_btn, self.edit_detail_btn, self.delete_detail_btn]:
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #2a4a4a;
                    border: 1px solid #6a9fb5;
                    border-radius: 6px;
                    color: #c8f0e0;
                    padding: 8px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: #3a5a5a;
                }
            """)
            btn.setVisible(False)
        
        self.details_layout.addWidget(self.detail_title)
        self.details_layout.addWidget(self.detail_url)
        self.details_layout.addSpacing(10)
        self.details_layout.addWidget(self.detail_folder)
        self.details_layout.addWidget(self.detail_tags)
        self.details_layout.addWidget(self.detail_created)
        self.details_layout.addSpacing(20)
        self.details_layout.addWidget(self.open_detail_btn)
        self.details_layout.addWidget(self.edit_detail_btn)
        self.details_layout.addWidget(self.delete_detail_btn)
        self.details_layout.addStretch()
        
        self.details_container.setLayout(self.details_layout)
        
        layout.addWidget(title)
        layout.addWidget(self.details_container)
        
        panel.setLayout(layout)
        
        panel.setStyleSheet("""
            QWidget {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 10px;
            }
        """)
        
        return panel
    
    def load_bookmarks(self):
        """Load bookmarks from file"""
        if not os.path.exists(self.bookmarks_file):
            return {
                'folders': {
                    'Unsorted': [],
                    'Work': [],
                    'Personal': [],
                    'Reading List': []
                },
                'tags': {}
            }
        
        try:
            with open(self.bookmarks_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Failed to load bookmarks: {e}")
            return {'folders': {'Unsorted': []}, 'tags': {}}
    
    def save_bookmarks(self):
        """Save bookmarks to file"""
        try:
            with open(self.bookmarks_file, 'w', encoding='utf-8') as f:
                json.dump(self.bookmarks, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Failed to save bookmarks: {e}")
    
    def populate_tree(self):
        """Populate tree with bookmarks"""
        self.tree.clear()
        
        folders = self.bookmarks.get('folders', {})
        
        for folder_name, bookmarks in folders.items():
            # Create folder item
            folder_item = QTreeWidgetItem(self.tree)
            folder_item.setText(0, f"📁 {folder_name} ({len(bookmarks)})")
            folder_item.setForeground(0, QColor("#8adfb5"))
            folder_item.setExpanded(True)
            
            # Add bookmarks
            for bookmark in bookmarks:
                bookmark_copy = bookmark.copy()
                bookmark_copy['folder'] = folder_name
                item = BookmarkTreeItem(bookmark_copy, folder_item)
    
    def get_all_folders(self):
        """Get list of all folder names"""
        return list(self.bookmarks.get('folders', {}).keys())
    
    def add_bookmark(self, url=None, title=None):
        """Add new bookmark"""
        folders = self.get_all_folders()
        
        # Pre-fill if provided
        bookmark_data = None
        if url:
            bookmark_data = {'url': url, 'title': title or url}
        
        dialog = BookmarkDialog(folders, bookmark_data, self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            bookmark = dialog.get_bookmark_data()
            
            if not bookmark['url']:
                return
            
            folder = bookmark.pop('folder', 'Unsorted')
            
            # Add to folder
            if folder not in self.bookmarks['folders']:
                self.bookmarks['folders'][folder] = []
            
            self.bookmarks['folders'][folder].append(bookmark)
            
            # Update tags index
            for tag in bookmark.get('tags', []):
                if tag not in self.bookmarks['tags']:
                    self.bookmarks['tags'][tag] = []
                self.bookmarks['tags'][tag].append(bookmark['url'])
            
            self.save_bookmarks()
            self.populate_tree()
            print(f"✓ Bookmark added: {bookmark['title']}")
    
    def add_folder(self):
        """Add new folder"""
        name, ok = QInputDialog.getText(
            self,
            "New Folder",
            "Folder name:",
            QLineEdit.EchoMode.Normal
        )
        
        if ok and name:
            if name not in self.bookmarks['folders']:
                self.bookmarks['folders'][name] = []
                self.save_bookmarks()
                self.populate_tree()
                print(f"✓ Folder created: {name}")
    
    def on_item_clicked(self, item):
        """Handle item selection"""
        if isinstance(item, BookmarkTreeItem) and not item.is_folder:
            bookmark = item.bookmark_data
            
            # Update details panel
            self.detail_title.setText(f"📑 {bookmark.get('title', 'Untitled')}")
            self.detail_url.setText(bookmark.get('url', ''))
            self.detail_folder.setText(f"📁 Folder: {bookmark.get('folder', 'Unsorted')}")
            
            tags = bookmark.get('tags', [])
            if tags:
                self.detail_tags.setText(f"🏷 Tags: {', '.join(tags)}")
            else:
                self.detail_tags.setText("")
            
            created = bookmark.get('created', '')
            if created:
                try:
                    dt = datetime.fromisoformat(created)
                    self.detail_created.setText(f"Created: {dt.strftime('%Y-%m-%d %H:%M')}")
                except:
                    self.detail_created.setText("")
            
            # Show action buttons
            self.open_detail_btn.setVisible(True)
            self.edit_detail_btn.setVisible(True)
            self.delete_detail_btn.setVisible(True)
    
    def on_item_double_clicked(self, item):
        """Handle double click - open bookmark"""
        if isinstance(item, BookmarkTreeItem) and not item.is_folder:
            url = item.bookmark_data.get('url')
            if url:
                self.open_url.emit(url)
    
    def open_selected_bookmark(self):
        """Open selected bookmark"""
        item = self.tree.currentItem()
        if isinstance(item, BookmarkTreeItem) and not item.is_folder:
            url = item.bookmark_data.get('url')
            if url:
                self.open_url.emit(url)
    
    def edit_selected_bookmark(self):
        """Edit selected bookmark"""
        item = self.tree.currentItem()
        if isinstance(item, BookmarkTreeItem) and not item.is_folder:
            bookmark = item.bookmark_data
            folders = self.get_all_folders()
            
            dialog = BookmarkDialog(folders, bookmark, self)
            
            if dialog.exec() == QDialog.DialogCode.Accepted:
                new_data = dialog.get_bookmark_data()
                old_folder = bookmark.get('folder', 'Unsorted')
                new_folder = new_data.pop('folder', 'Unsorted')
                
                # Remove from old folder
                if old_folder in self.bookmarks['folders']:
                    self.bookmarks['folders'][old_folder] = [
                        b for b in self.bookmarks['folders'][old_folder]
                        if b.get('url') != bookmark['url']
                    ]
                
                # Add to new folder
                if new_folder not in self.bookmarks['folders']:
                    self.bookmarks['folders'][new_folder] = []
                self.bookmarks['folders'][new_folder].append(new_data)
                
                self.save_bookmarks()
                self.populate_tree()
                print(f"✓ Bookmark updated: {new_data['title']}")
    
    def delete_selected_bookmark(self):
        """Delete selected bookmark"""
        item = self.tree.currentItem()
        if isinstance(item, BookmarkTreeItem) and not item.is_folder:
            bookmark = item.bookmark_data
            folder = bookmark.get('folder', 'Unsorted')
            
            reply = QMessageBox.question(
                self,
                "Delete Bookmark",
                f"Delete '{bookmark.get('title', 'Untitled')}'?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                if folder in self.bookmarks['folders']:
                    self.bookmarks['folders'][folder] = [
                        b for b in self.bookmarks['folders'][folder]
                        if b.get('url') != bookmark['url']
                    ]
                
                self.save_bookmarks()
                self.populate_tree()
                
                # Clear details
                self.detail_title.setText("Select a bookmark")
                self.detail_url.setText("")
                self.detail_folder.setText("")
                self.detail_tags.setText("")
                self.detail_created.setText("")
                self.open_detail_btn.setVisible(False)
                self.edit_detail_btn.setVisible(False)
                self.delete_detail_btn.setVisible(False)
                
                print(f"✓ Bookmark deleted")
    
    def search_bookmarks(self, query):
        """Search bookmarks"""
        if not query:
            self.populate_tree()
            return
        
        self.tree.clear()
        query = query.lower()
        
        # Search results folder
        results_item = QTreeWidgetItem(self.tree)
        results_item.setText(0, f"🔍 Search Results")
        results_item.setForeground(0, QColor("#8adfb5"))
        results_item.setExpanded(True)
        
        count = 0
        folders = self.bookmarks.get('folders', {})
        
        for folder_name, bookmarks in folders.items():
            for bookmark in bookmarks:
                title = bookmark.get('title', '').lower()
                url = bookmark.get('url', '').lower()
                tags = ' '.join(bookmark.get('tags', [])).lower()
                
                if query in title or query in url or query in tags:
                    bookmark_copy = bookmark.copy()
                    bookmark_copy['folder'] = folder_name
                    item = BookmarkTreeItem(bookmark_copy, results_item)
                    count += 1
        
        results_item.setText(0, f"🔍 Search Results ({count})")
    
    def apply_filter(self, filter_name):
        """Apply filter to bookmarks"""
        # Placeholder for future implementation
        pass
    
    def show_context_menu(self, position):
        """Show context menu on right click"""
        item = self.tree.itemAt(position)
        
        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: #1a2a2a;
                color: #c8f0e0;
                border: 2px solid #6a9fb5;
                padding: 5px;
            }
            QMenu::item:selected {
                background-color: #3a5a5a;
            }
        """)
        
        if isinstance(item, BookmarkTreeItem) and not item.is_folder:
            open_action = menu.addAction("🌐 Open")
            open_new_tab = menu.addAction("📑 Open in New Tab")
            menu.addSeparator()
            edit_action = menu.addAction("✏️ Edit")
            delete_action = menu.addAction("🗑 Delete")
            
            action = menu.exec(self.tree.viewport().mapToGlobal(position))
            
            if action == open_action:
                self.open_selected_bookmark()
            elif action == open_new_tab:
                self.open_selected_bookmark()
            elif action == edit_action:
                self.edit_selected_bookmark()
            elif action == delete_action:
                self.delete_selected_bookmark()
    
    def import_bookmarks(self):
        """Import bookmarks from HTML file"""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Import Bookmarks",
            str(Path.home()),
            "HTML Files (*.html);;JSON Files (*.json)"
        )
        
        if filename:
            try:
                if filename.endswith('.json'):
                    with open(filename, 'r', encoding='utf-8') as f:
                        imported = json.load(f)
                        # Merge with existing
                        for folder, bookmarks in imported.get('folders', {}).items():
                            if folder not in self.bookmarks['folders']:
                                self.bookmarks['folders'][folder] = []
                            self.bookmarks['folders'][folder].extend(bookmarks)
                else:
                    # Simple HTML parsing (basic implementation)
                    with open(filename, 'r', encoding='utf-8') as f:
                        content = f.read()
                        # Parse <a href="...">title</a> tags
                        import re
                        pattern = r'<a href="([^"]+)"[^>]*>([^<]+)</a>'
                        matches = re.findall(pattern, content)
                        
                        if 'Imported' not in self.bookmarks['folders']:
                            self.bookmarks['folders']['Imported'] = []
                        
                        for url, title in matches:
                            self.bookmarks['folders']['Imported'].append({
                                'url': url,
                                'title': title,
                                'tags': [],
                                'created': datetime.now().isoformat()
                            })
                
                self.save_bookmarks()
                self.populate_tree()
                QMessageBox.information(
                    self, 
                    "Import Complete", 
                    f"Successfully imported bookmarks from {os.path.basename(filename)}."
                )
                print(f"✓ Bookmarks imported from {filename}")
            except Exception as e:
                QMessageBox.critical(
                    self, 
                    "Import Failed", 
                    f"Failed to import bookmarks: {e}"
                )
                print(f"✗ Import failed: {e}")
    
    def export_bookmarks(self):
        """Export bookmarks to HTML or JSON"""
        filename, filter_type = QFileDialog.getSaveFileName(
            self,
            "Export Bookmarks",
            str(Path.home() / "bookmarks_"),
            "JSON File (*.json);;HTML File (*.html)"
        )
        
        if filename:
            try:
                if filter_type == "JSON File (*.json)":
                    with open(filename, 'w', encoding='utf-8') as f:
                        json.dump(self.bookmarks, f, indent=2, ensure_ascii=False)
                    print(f"✓ Bookmarks exported to JSON: {filename}")
                
                elif filter_type == "HTML File (*.html)":
                    # Simple HTML format for import compatibility
                    html_content = (
                        '<!DOCTYPE NETSCAPE-Bookmark-file-1>\n'
                        '\n'
                        '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">\n'
                        '<TITLE>Bookmarks</TITLE>\n'
                        '<H1>Bookmarks</H1>\n'
                        '<DL><p>\n'
                    )
                    
                    folders = self.bookmarks.get('folders', {})
                    
                    for folder_name, bookmarks in folders.items():
                        html_content += f'<DT><H3>{folder_name}</H3>\n<DL><p>\n'
                        for bookmark in bookmarks:
                            title = bookmark.get('title', 'Untitled')
                            url = bookmark.get('url', '#')
                            created = int(datetime.fromisoformat(bookmark.get('created', datetime.now().isoformat())).timestamp())
                            
                            html_content += (
                                f'<DT><A HREF="{url}" ADD_DATE="{created}">'
                                f'{title}</A>\n'
                            )
                        html_content += '</DL><p>\n'
                    
                    html_content += '</DL><p>\n'
                    
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(html_content)
                    print(f"✓ Bookmarks exported to HTML: {filename}")
                
                QMessageBox.information(
                    self, 
                    "Export Complete", 
                    f"Successfully exported bookmarks to {os.path.basename(filename)}."
                )
                
            except Exception as e:
                QMessageBox.critical(
                    self, 
                    "Export Failed", 
                    f"Failed to export bookmarks: {e}"
                )
                print(f"✗ Export failed: {e}")

# --- End of BookmarkManagerWidget class ---