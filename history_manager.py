"""
History Manager
SQLite-based browsing history with search and management
"""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from PyQt6.QtCore import Qt, QObject, pyqtSignal, QTimer
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QLineEdit, QScrollArea, QComboBox,
                             QCalendarWidget, QDialog, QMessageBox)
from PyQt6.QtGui import QFont, QColor, QPainter, QBrush, QRadialGradient


class HistoryDatabase:
    """SQLite database handler for browsing history"""
    
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT NOT NULL,
                title TEXT,
                visit_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                visit_count INTEGER DEFAULT 1,
                favicon_url TEXT
            )
        ''')
        
        # Create index for faster searches
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_url ON history(url)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_visit_time ON history(visit_time DESC)
        ''')
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_title ON history(title)
        ''')
        
        conn.commit()
        conn.close()
    
    def add_visit(self, url, title=""):
        """Add or update a history entry"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check if URL exists
        cursor.execute('SELECT id, visit_count FROM history WHERE url = ?', (url,))
        result = cursor.fetchone()
        
        if result:
            # Update existing entry
            new_count = result[1] + 1
            cursor.execute('''
                UPDATE history 
                SET visit_count = ?, visit_time = CURRENT_TIMESTAMP, title = ?
                WHERE id = ?
            ''', (new_count, title, result[0]))
        else:
            # Insert new entry
            cursor.execute('''
                INSERT INTO history (url, title, visit_count)
                VALUES (?, ?, 1)
            ''', (url, title))
        
        conn.commit()
        conn.close()
    
    def search_history(self, query="", date_filter=None, limit=100):
        """
        Search history with filters
        date_filter: 'today', 'week', 'month', 'all', or (start_date, end_date)
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        sql = 'SELECT id, url, title, visit_time, visit_count FROM history WHERE 1=1'
        params = []
        
        # Text search
        if query:
            sql += ' AND (url LIKE ? OR title LIKE ?)'
            search_term = f'%{query}%'
            params.extend([search_term, search_term])
        
        # Date filter
        if date_filter:
            if date_filter == 'today':
                sql += ' AND DATE(visit_time) = DATE("now")'
            elif date_filter == 'week':
                sql += ' AND visit_time >= DATE("now", "-7 days")'
            elif date_filter == 'month':
                sql += ' AND visit_time >= DATE("now", "-30 days")'
            elif isinstance(date_filter, tuple) and len(date_filter) == 2:
                sql += ' AND visit_time BETWEEN ? AND ?'
                params.extend(date_filter)
        
        sql += ' ORDER BY visit_time DESC LIMIT ?'
        params.append(limit)
        
        cursor.execute(sql, params)
        results = cursor.fetchall()
        conn.close()
        
        return results
    
    def delete_entry(self, entry_id):
        """Delete a specific history entry"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM history WHERE id = ?', (entry_id,))
        conn.commit()
        conn.close()
    
    def delete_by_date(self, date_filter):
        """Delete history by date range"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        if date_filter == 'today':
            cursor.execute('DELETE FROM history WHERE DATE(visit_time) = DATE("now")')
        elif date_filter == 'week':
            cursor.execute('DELETE FROM history WHERE visit_time >= DATE("now", "-7 days")')
        elif date_filter == 'month':
            cursor.execute('DELETE FROM history WHERE visit_time >= DATE("now", "-30 days")')
        elif date_filter == 'all':
            cursor.execute('DELETE FROM history')
        
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        return deleted
    
    def get_statistics(self):
        """Get history statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        
        # Total entries
        cursor.execute('SELECT COUNT(*) FROM history')
        stats['total'] = cursor.fetchone()[0]
        
        # Today's visits
        cursor.execute('SELECT COUNT(*) FROM history WHERE DATE(visit_time) = DATE("now")')
        stats['today'] = cursor.fetchone()[0]
        
        # Most visited
        cursor.execute('SELECT url, title, visit_count FROM history ORDER BY visit_count DESC LIMIT 5')
        stats['most_visited'] = cursor.fetchall()
        
        conn.close()
        return stats


class HistoryItem(QWidget):
    """Single history entry widget"""
    
    delete_requested = pyqtSignal(int)  # entry_id
    open_requested = pyqtSignal(str)  # url
    
    def __init__(self, entry_id, url, title, visit_time, visit_count, parent=None):
        super().__init__(parent)
        self.entry_id = entry_id
        self.url = url
        self.title = title or url
        self.visit_time = visit_time
        self.visit_count = visit_count
        
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize history item UI"""
        self.setFixedHeight(70)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 10, 15, 10)
        
        # Top row: title and time
        top_layout = QHBoxLayout()
        
        title_label = QLabel(self.title[:80] + "..." if len(self.title) > 80 else self.title)
        title_label.setStyleSheet("""
            QLabel {
                color: #c8f0e0;
                font-size: 13px;
                font-weight: bold;
            }
        """)
        
        time_str = self.format_time(self.visit_time)
        time_label = QLabel(time_str)
        time_label.setStyleSheet("""
            QLabel {
                color: #8ab8a8;
                font-size: 10px;
            }
        """)
        
        top_layout.addWidget(title_label)
        top_layout.addStretch()
        top_layout.addWidget(time_label)
        
        # Bottom row: URL and controls
        bottom_layout = QHBoxLayout()
        
        url_label = QLabel(self.url[:100] + "..." if len(self.url) > 100 else self.url)
        url_label.setStyleSheet("""
            QLabel {
                color: #6a9fb5;
                font-size: 11px;
            }
        """)
        
        visit_label = QLabel(f"🔄 {self.visit_count} visits")
        visit_label.setStyleSheet("""
            QLabel {
                color: #8ab8a8;
                font-size: 10px;
            }
        """)
        
        delete_btn = QPushButton("🗑")
        delete_btn.setFixedSize(25, 25)
        delete_btn.clicked.connect(lambda: self.delete_requested.emit(self.entry_id))
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #4a2a2a;
                border: 1px solid #8a4a4a;
                border-radius: 12px;
                color: #ff8a8a;
            }
            QPushButton:hover {
                background-color: #6a3a3a;
                border: 2px solid #ff6a6a;
            }
        """)
        
        bottom_layout.addWidget(url_label)
        bottom_layout.addStretch()
        bottom_layout.addWidget(visit_label)
        bottom_layout.addWidget(delete_btn)
        
        layout.addLayout(top_layout)
        layout.addLayout(bottom_layout)
        
        self.setLayout(layout)
        
        # Style
        self.setStyleSheet("""
            QWidget {
                background-color: #1a2a2a;
                border: 1px solid #3a5a5a;
                border-radius: 10px;
            }
            QWidget:hover {
                background-color: #2a3a3a;
                border: 2px solid #6a9fb5;
            }
        """)
    
    def mousePressEvent(self, event):
        """Handle click to open URL"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_requested.emit(self.url)
        super().mousePressEvent(event)
    
    @staticmethod
    def format_time(timestamp_str):
        """Format timestamp to readable string"""
        try:
            dt = datetime.fromisoformat(timestamp_str)
            now = datetime.now()
            diff = now - dt
            
            if diff.days == 0:
                if diff.seconds < 60:
                    return "Just now"
                elif diff.seconds < 3600:
                    return f"{diff.seconds // 60} minutes ago"
                else:
                    return f"{diff.seconds // 3600} hours ago"
            elif diff.days == 1:
                return "Yesterday"
            elif diff.days < 7:
                return f"{diff.days} days ago"
            else:
                return dt.strftime("%b %d, %Y")
        except:
            return timestamp_str


class HistoryManagerWidget(QWidget):
    """History manager main widget"""
    
    open_url = pyqtSignal(str)
    
    def __init__(self, db_path, parent=None):
        super().__init__(parent)
        self.db = HistoryDatabase(db_path)
        self.current_filter = 'all'
        self.setup_ui()
        self.load_history()
    
    def setup_ui(self):
        """Initialize history manager UI"""
        self.setWindowFlags(Qt.WindowType.Window)
        self.setWindowTitle("History Manager")
        self.setGeometry(100, 100, 800, 600)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Header
        header = self.create_header()
        
        # Search and filter bar
        filter_bar = self.create_filter_bar()
        
        # History list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: #0a1a1a;
            }
        """)
        
        self.history_container = QWidget()
        self.history_layout = QVBoxLayout()
        self.history_layout.setContentsMargins(10, 10, 10, 10)
        self.history_layout.setSpacing(8)
        self.history_layout.addStretch()
        self.history_container.setLayout(self.history_layout)
        
        scroll.setWidget(self.history_container)
        
        # Empty state
        self.empty_label = QLabel("No history found\nStart browsing to see history here")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("""
            QLabel {
                color: #6a8a8a;
                font-size: 14px;
                padding: 50px;
            }
        """)
        self.empty_label.hide()
        
        layout.addWidget(header)
        layout.addWidget(filter_bar)
        layout.addWidget(self.empty_label)
        layout.addWidget(scroll)
        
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
        
        # Title with stats
        title_layout = QVBoxLayout()
        
        title = QLabel("📚 Browsing History")
        title.setStyleSheet("""
            QLabel {
                color: #6adfb5;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        
        self.stats_label = QLabel("Loading statistics...")
        self.stats_label.setStyleSheet("""
            QLabel {
                color: #8ab8a8;
                font-size: 11px;
            }
        """)
        
        title_layout.addWidget(title)
        title_layout.addWidget(self.stats_label)
        
        # Buttons
        self.export_btn = QPushButton("📤 Export")
        self.export_btn.clicked.connect(self.export_history)
        
        self.clear_btn = QPushButton("🗑 Clear History")
        self.clear_btn.clicked.connect(self.show_clear_dialog)
        
        for btn in [self.export_btn, self.clear_btn]:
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
        
        layout.addLayout(title_layout)
        layout.addStretch()
        layout.addWidget(self.export_btn)
        layout.addWidget(self.clear_btn)
        
        header.setLayout(layout)
        return header
    
    def create_filter_bar(self):
        """Create search and filter bar"""
        bar = QWidget()
        bar.setFixedHeight(60)
        layout = QHBoxLayout()
        layout.setContentsMargins(20, 10, 20, 10)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Search history...")
        self.search_input.textChanged.connect(self.on_search)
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
        
        # Date filter
        self.date_filter = QComboBox()
        self.date_filter.addItems(['All Time', 'Today', 'Last 7 Days', 'Last 30 Days'])
        self.date_filter.currentTextChanged.connect(self.on_filter_changed)
        self.date_filter.setStyleSheet("""
            QComboBox {
                background-color: #1a2a2a;
                border: 2px solid #3a5a5a;
                border-radius: 8px;
                color: #c8f0e0;
                padding: 10px 15px;
                font-size: 13px;
                min-width: 150px;
            }
            QComboBox:hover {
                border: 2px solid #6a9fb5;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #1a2a2a;
                color: #c8f0e0;
                selection-background-color: #3a5a5a;
            }
        """)
        
        layout.addWidget(self.search_input, stretch=3)
        layout.addWidget(self.date_filter, stretch=1)
        
        bar.setLayout(layout)
        return bar
    
    def load_history(self, query=""):
        """Load and display history"""
        # Clear existing items
        while self.history_layout.count() > 1:  # Keep stretch
            item = self.history_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # Get filter
        filter_map = {
            'All Time': 'all',
            'Today': 'today',
            'Last 7 Days': 'week',
            'Last 30 Days': 'month'
        }
        date_filter = filter_map.get(self.date_filter.currentText(), 'all')
        
        # Search
        results = self.db.search_history(query, date_filter if date_filter != 'all' else None)
        
        if not results:
            self.empty_label.show()
            return
        
        self.empty_label.hide()
        
        # Add items
        for entry in results:
            entry_id, url, title, visit_time, visit_count = entry
            item = HistoryItem(entry_id, url, title, visit_time, visit_count)
            item.delete_requested.connect(self.delete_entry)
            item.open_requested.connect(self.open_url.emit)
            self.history_layout.insertWidget(self.history_layout.count() - 1, item)
        
        # Update stats
        self.update_statistics()
    
    def update_statistics(self):
        """Update statistics display"""
        stats = self.db.get_statistics()
        self.stats_label.setText(
            f"Total: {stats['total']} entries | Today: {stats['today']} visits"
        )
    
    def on_search(self, text):
        """Handle search input"""
        # Debounce search
        if hasattr(self, 'search_timer'):
            self.search_timer.stop()
        
        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(lambda: self.load_history(text))
        self.search_timer.start(300)  # 300ms debounce
    
    def on_filter_changed(self):
        """Handle filter change"""
        self.load_history(self.search_input.text())
    
    def delete_entry(self, entry_id):
        """Delete a history entry"""
        self.db.delete_entry(entry_id)
        self.load_history(self.search_input.text())
    
    def show_clear_dialog(self):
        """Show dialog to clear history"""
        dialog = QMessageBox(self)
        dialog.setWindowTitle("Clear History")
        dialog.setText("Select time range to clear:")
        dialog.setStyleSheet("""
            QMessageBox {
                background-color: #1a2a2a;
            }
            QMessageBox QLabel {
                color: #c8f0e0;
            }
        """)
        
        today_btn = dialog.addButton("Today", QMessageBox.ButtonRole.ActionRole)
        week_btn = dialog.addButton("Last 7 Days", QMessageBox.ButtonRole.ActionRole)
        month_btn = dialog.addButton("Last 30 Days", QMessageBox.ButtonRole.ActionRole)
        all_btn = dialog.addButton("All History", QMessageBox.ButtonRole.DestructiveRole)
        cancel_btn = dialog.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        
        dialog.exec()
        
        clicked = dialog.clickedButton()
        
        if clicked == today_btn:
            self.clear_history('today')
        elif clicked == week_btn:
            self.clear_history('week')
        elif clicked == month_btn:
            self.clear_history('month')
        elif clicked == all_btn:
            self.clear_history('all')
    
    def clear_history(self, date_filter):
        """Clear history by date filter"""
        deleted = self.db.delete_by_date(date_filter)
        print(f"Cleared {deleted} history entries ({date_filter})")
        self.load_history(self.search_input.text())
    
    def export_history(self):
        """Export history to HTML file"""
        from PyQt6.QtWidgets import QFileDialog
        
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export History",
            str(Path.home() / "browsing_history.html"),
            "HTML Files (*.html)"
        )
        
        if filename:
            results = self.db.search_history(limit=10000)
            
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Browsing History</title>
                <style>
                    body { font-family: Arial; background: #1a1a1a; color: #c8f0e0; padding: 20px; }
                    h1 { color: #6adfb5; }
                    .entry { background: #2a2a2a; padding: 15px; margin: 10px 0; border-radius: 8px; }
                    .title { font-weight: bold; color: #c8f0e0; }
                    .url { color: #6a9fb5; font-size: 12px; }
                    .time { color: #8ab8a8; font-size: 11px; }
                </style>
            </head>
            <body>
                <h1>📚 Browsing History Export</h1>
                <p>Exported on: """ + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + """</p>
            """
            
            for entry in results:
                _, url, title, visit_time, visit_count = entry
                html += f"""
                <div class="entry">
                    <div class="title">{title or url}</div>
                    <div class="url">{url}</div>
                    <div class="time">{visit_time} | Visits: {visit_count}</div>
                </div>
                """
            
            html += "</body></html>"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(html)
            
            print(f"History exported to {filename}")
    
    def keyPressEvent(self, event):
        """Handle keyboard shortcuts"""
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        elif event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_F:
                self.search_input.setFocus()
            elif event.key() == Qt.Key.Key_W:
                self.hide()
        super().keyPressEvent(event)


class HistoryManager(QObject):
    """
    History Manager Controller
    Tracks and manages browsing history
    """
    
    def __init__(self, config_dir):
        super().__init__()
        
        # Setup database
        db_path = Path(config_dir) / "history.db"
        self.db = HistoryDatabase(str(db_path))
        
        # Create widget
        self.widget = HistoryManagerWidget(str(db_path))
    
    def add_visit(self, url, title=""):
        """Record a page visit"""
        # Filter out internal pages
        if url.startswith(('about:', 'chrome:', 'devtools:')):
            return
        
        self.db.add_visit(url, title)
    
    def show_history(self):
        """Show history manager window"""
        self.widget.load_history()  # Refresh
        self.widget.show()
        self.widget.raise_()
        self.widget.activateWindow()
    
    def search_history(self, query):
        """Search history (for autocomplete)"""
        return self.db.search_history(query, limit=10)


# Integration instructions for main.py:
"""
1. Import in main.py:
   from history_manager import HistoryManager

2. In MinimalBrowser.__init__():
   config_dir = Path.home() / ".config" / "minimal-browser"
   self.history_manager = HistoryManager(config_dir)
   self.history_manager.widget.open_url.connect(self.add_new_tab)

3. In add_new_tab(), connect signals:
   browser_tab.urlChanged.connect(
       lambda url: self.history_manager.add_visit(url.toString(), browser_tab.title())
   )

4. Add keyboard shortcut in setup_shortcuts():
   QShortcut(QKeySequence("Ctrl+H"), self, self.history_manager.show_history)
"""