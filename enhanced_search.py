"""
Enhanced Search & Navigation
Autocomplete, suggestions, multi-engine search, URL history
"""

from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QUrl
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
                             QListWidget, QListWidgetItem, QLabel, QPushButton,
                             QComboBox, QFrame)
from PyQt6.QtGui import QFont, QColor, QIcon
import re
from datetime import datetime


class SearchEngineManager:
    """Manage multiple search engines"""
    
    ENGINES = {
        'google': {
            'name': 'Google',
            'url': 'https://www.google.com/search?q={}',
            'suggestions': 'https://www.google.com/complete/search?client=firefox&q={}',
            'icon': '🔍'
        },
        'duckduckgo': {
            'name': 'DuckDuckGo',
            'url': 'https://duckduckgo.com/?q={}',
            'suggestions': 'https://duckduckgo.com/ac/?q={}',
            'icon': '🦆'
        },
        'bing': {
            'name': 'Bing',
            'url': 'https://www.bing.com/search?q={}',
            'suggestions': 'https://api.bing.com/osjson.aspx?query={}',
            'icon': '🅱️'
        },
        'wikipedia': {
            'name': 'Wikipedia',
            'url': 'https://en.wikipedia.org/wiki/Special:Search?search={}',
            'suggestions': None,
            'icon': '📚'
        },
        'github': {
            'name': 'GitHub',
            'url': 'https://github.com/search?q={}',
            'suggestions': None,
            'icon': '💻'
        },
        'youtube': {
            'name': 'YouTube',
            'url': 'https://www.youtube.com/results?search_query={}',
            'suggestions': None,
            'icon': '📺'
        },
        'stackoverflow': {
            'name': 'Stack Overflow',
            'url': 'https://stackoverflow.com/search?q={}',
            'suggestions': None,
            'icon': '📱'
        }
    }
    
    # Quick search prefixes
    PREFIXES = {
        '!g': 'google',
        '!ddg': 'duckduckgo',
        '!d': 'duckduckgo',
        '!b': 'bing',
        '!w': 'wikipedia',
        '!gh': 'github',
        '!yt': 'youtube',
        '!so': 'stackoverflow'
    }
    
    def __init__(self, default='google'):
        self.default_engine = default
    
    def get_search_url(self, query, engine=None):
        """Get search URL for query"""
        if not engine:
            engine = self.default_engine
        
        # Check for prefix in query
        for prefix, engine_key in self.PREFIXES.items():
            if query.startswith(prefix + ' '):
                query = query[len(prefix)+1:]
                engine = engine_key
                break
        
        engine_data = self.ENGINES.get(engine, self.ENGINES['google'])
        return engine_data['url'].format(query.replace(' ', '+'))
    
    def get_engine_list(self):
        """Get list of available engines"""
        return [(key, data['name'], data['icon']) 
                for key, data in self.ENGINES.items()]
    
    def set_default(self, engine_key):
        """Set default search engine"""
        if engine_key in self.ENGINES:
            self.default_engine = engine_key


class SuggestionItem(QWidget):
    """Single suggestion item"""
    
    clicked = pyqtSignal(str, str)  # text, type
    
    def __init__(self, text, item_type='search', extra='', parent=None):
        super().__init__(parent)
        self.text = text
        self.item_type = item_type  # 'search', 'history', 'bookmark', 'url'
        self.is_hovered = False
        self.setup_ui(extra)
    
    def setup_ui(self, extra):
        """Initialize suggestion item UI"""
        self.setFixedHeight(45)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        
        layout = QHBoxLayout()
        layout.setContentsMargins(15, 5, 15, 5)
        
        # Icon based on type
        icons = {
            'search': '🔍',
            'history': '🕒',
            'bookmark': '⭐',
            'url': '🌐',
            'tab': '📑'
        }
        
        icon_label = QLabel(icons.get(self.item_type, '🔍'))
        icon_label.setStyleSheet("font-size: 16px;")
        icon_label.setFixedWidth(30)
        
        # Text
        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)
        
        main_label = QLabel(self.text)
        main_label.setStyleSheet("""
            QLabel {
                color: #c8f0e0;
                font-size: 13px;
                font-weight: bold;
            }
        """)
        
        text_layout.addWidget(main_label)
        
        if extra:
            extra_label = QLabel(extra)
            extra_label.setStyleSheet("""
                QLabel {
                    color: #6a9fb5;
                    font-size: 11px;
                }
            """)
            text_layout.addWidget(extra_label)
        
        layout.addWidget(icon_label)
        layout.addLayout(text_layout)
        layout.addStretch()
        
        # Type badge
        if self.item_type != 'search':
            badge = QLabel(self.item_type.upper())
            badge.setStyleSheet("""
                QLabel {
                    background-color: #2a4a4a;
                    color: #8ab8a8;
                    border-radius: 3px;
                    padding: 2px 6px;
                    font-size: 9px;
                    font-weight: bold;
                }
            """)
            layout.addWidget(badge)
        
        self.setLayout(layout)
        self.update_style()
    
    def update_style(self):
        """Update style based on hover state"""
        if self.is_hovered:
            self.setStyleSheet("""
                QWidget {
                    background-color: #2a4a4a;
                    border-left: 3px solid #6adfb5;
                }
            """)
        else:
            self.setStyleSheet("""
                QWidget {
                    background-color: #1a2a2a;
                    border-left: 3px solid transparent;
                }
            """)
    
    def enterEvent(self, event):
        """Mouse enter"""
        self.is_hovered = True
        self.update_style()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """Mouse leave"""
        self.is_hovered = False
        self.update_style()
        super().leaveEvent(event)
    
    def mousePressEvent(self, event):
        """Handle click"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.text, self.item_type)
        super().mousePressEvent(event)


class AutocompleteWidget(QWidget):
    """Autocomplete suggestions dropdown"""
    
    suggestion_selected = pyqtSignal(str, str)  # text, type
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.suggestions = []
        self.current_index = -1
        self.setup_ui()
    
    def setup_ui(self):
        """Initialize autocomplete UI"""
        self.setWindowFlags(
            Qt.WindowType.ToolTip | 
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)

        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Container with shadow
        self.container = QWidget()
        self.container.setStyleSheet("""
            QWidget {
                background-color: #0a1a1a;
                border: 2px solid #6a9fb5;
                border-radius: 10px;
            }
        """)
        
        self.suggestion_layout = QVBoxLayout()
        self.suggestion_layout.setContentsMargins(0, 5, 0, 5)
        self.suggestion_layout.setSpacing(0)
        
        self.container.setLayout(self.suggestion_layout)
        layout.addWidget(self.container)
        
        self.setLayout(layout)
        self.hide()
    
    def show_suggestions(self, suggestions, position):
        """Show suggestions at position"""
        # Clear existing
        while self.suggestion_layout.count():
            item = self.suggestion_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        self.suggestions = suggestions
        
        if not suggestions:
            self.hide()
            return
        
        # Add new suggestions (max 8)
        for i, suggestion in enumerate(suggestions[:8]):
            text, item_type, extra = suggestion
            item = SuggestionItem(text, item_type, extra)
            item.clicked.connect(self.on_suggestion_clicked)
            self.suggestion_layout.addWidget(item)
        
        # Position and show
        self.move(position)
        self.adjustSize()
        self.show()
        self.raise_()
        
        self.current_index = -1
    
    def on_suggestion_clicked(self, text, item_type):
        """Handle suggestion click"""
        self.suggestion_selected.emit(text, item_type)
        self.hide()
    
    def select_next(self):
        """Select next suggestion (down arrow)"""
        if not self.suggestions:
            return None
        
        self.current_index = (self.current_index + 1) % len(self.suggestions)
        self.highlight_current()
        return self.suggestions[self.current_index][0]
    
    def select_previous(self):
        """Select previous suggestion (up arrow)"""
        if not self.suggestions:
            return None
        
        if self.current_index <= 0:
            self.current_index = len(self.suggestions) - 1
        else:
            self.current_index -= 1
        
        self.highlight_current()
        return self.suggestions[self.current_index][0]
    
    def highlight_current(self):
        """Highlight currently selected suggestion"""
        for i in range(self.suggestion_layout.count()):
            widget = self.suggestion_layout.itemAt(i).widget()
            if isinstance(widget, SuggestionItem):
                widget.is_hovered = (i == self.current_index)
                widget.update_style()
    
    def get_selected(self):
        """Get currently selected suggestion"""
        if 0 <= self.current_index < len(self.suggestions):
            return self.suggestions[self.current_index]
        return None


class EnhancedSearchBar(QWidget):
    """Enhanced search bar with autocomplete and multi-engine support"""
    
    search_submitted = pyqtSignal(str)  # URL or search query
    url_changed = pyqtSignal(str)  # For same-tab navigation
    
    def __init__(self, history_manager=None, bookmark_manager=None, parent=None):
        super().__init__(parent)
        self.history_manager = history_manager
        self.bookmark_manager = bookmark_manager
        self.search_engine_manager = SearchEngineManager()
        
        self.setup_ui()
        
        # Autocomplete widget
        self.autocomplete = AutocompleteWidget(None)
        self.autocomplete.suggestion_selected.connect(self.on_suggestion_selected)
        
        # Debounce timer for suggestions
        self.suggestion_timer = QTimer()
        self.suggestion_timer.setSingleShot(True)
        self.suggestion_timer.timeout.connect(self.update_suggestions)
    
    def setup_ui(self):
        """Initialize search bar UI"""
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        
        # Search engine selector
        self.engine_combo = QComboBox()
        engines = self.search_engine_manager.get_engine_list()
        for key, name, icon in engines:
            self.engine_combo.addItem(f"{icon} {name}", key)
        self.engine_combo.setCurrentIndex(0)
        self.engine_combo.currentIndexChanged.connect(self.on_engine_changed)
        self.engine_combo.setFixedWidth(150)
        self.engine_combo.setStyleSheet("""
            QComboBox {
                background-color: #1a2a2a;
                color: #c8f0e0;
                border: 2px solid #3a5a5a;
                border-radius: 8px;
                padding: 8px 12px;
                font-size: 12px;
            }
            QComboBox:hover {
                border: 2px solid #6a9fb5;
            }
            QComboBox::drop-down {
                border: none;
                padding-right: 10px;
            }
            QComboBox QAbstractItemView {
                background-color: #1a2a2a;
                color: #c8f0e0;
                selection-background-color: #3a5a5a;
                border: 2px solid #6a9fb5;
            }
        """)
        
        # Search input
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search or enter URL... (Try !g, !ddg, !w)")
        self.search_input.returnPressed.connect(self.on_submit)
        self.search_input.textChanged.connect(self.on_text_changed)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background-color: #1a2a2a;
                color: #c8f0e0;
                border: 2px solid #3a5a5a;
                border-radius: 8px;
                padding: 10px 15px;
                font-size: 13px;
            }
            QLineEdit:focus {
                border: 2px solid #6a9fb5;
            }
        """)
        
        # Go button
        self.go_btn = QPushButton("→")
        self.go_btn.setFixedSize(40, 40)
        self.go_btn.clicked.connect(self.on_submit)
        self.go_btn.setStyleSheet("""
            QPushButton {
                background-color: #2a4a4a;
                color: #6adfb5;
                border: 2px solid #6a9fb5;
                border-radius: 8px;
                font-size: 18px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #3a5a5a;
                border: 2px solid #8adfb5;
            }
        """)
        
        layout.addWidget(self.engine_combo)
        layout.addWidget(self.search_input)
        layout.addWidget(self.go_btn)
        
        self.setLayout(layout)
    
    def on_engine_changed(self, index):
        """Handle search engine change"""
        engine_key = self.engine_combo.itemData(index)
        self.search_engine_manager.set_default(engine_key)
    
    def on_text_changed(self, text):
        """Handle text change - trigger suggestions"""
        if len(text) >= 2:
            # Debounce - wait 300ms before showing suggestions
            self.suggestion_timer.start(300)
        else:
            self.autocomplete.hide()
    
    def update_suggestions(self):
        """Update autocomplete suggestions"""
        query = self.search_input.text().strip()
        
        if len(query) < 2:
            self.autocomplete.hide()
            return
        
        suggestions = []
        
        # 1. Search history
        if self.history_manager:
            try:
                # FIX: Hapus parameter limit, ambil semua hasil dulu
                history_results = self.history_manager.search_history(query)
                
                # FIX: Batasi hasil menjadi 3 di sini menggunakan [:3]
                # Format return history biasanya: (id, url, title, visit_count, last_visit)
                for row in history_results[:3]:
                    if len(row) >= 3:
                        url = row[1]
                        title = row[2]
                        suggestions.append((title or url, 'history', url))
            except Exception as e:
                print(f"History suggestion error: {e}")
        
        # 2. Bookmarks
        if self.bookmark_manager:
            try:
                bookmark_results = self.search_bookmarks(query)
                for title, url in bookmark_results[:3]:
                    suggestions.append((title, 'bookmark', url))
            except Exception as e:
                print(f"Bookmark suggestion error: {e}")
        
        # 3. URL suggestions (if looks like URL)
        if self.looks_like_url(query):
            suggestions.insert(0, (query, 'url', 'Navigate to URL'))
        
        # 4. Search suggestion
        engine = self.search_engine_manager.default_engine
        engine_name = self.search_engine_manager.ENGINES[engine]['name']
        suggestions.append((query, 'search', f'Search with {engine_name}'))
        
        # Show autocomplete
        if suggestions:
            # Position below search bar
            pos = self.search_input.mapToGlobal(self.search_input.rect().bottomLeft())
            pos.setY(pos.y() + 5)
            
            self.autocomplete.show_suggestions(suggestions, pos)
            # self.search_input.setFocus()
            # self.activateWindow()
        else:
            self.autocomplete.hide()
    
    def search_bookmarks(self, query):
        """Search bookmarks (simple implementation)"""
        # This would integrate with BookmarkManager
        # For now, return empty list
        return []
    
    def looks_like_url(self, text):
        """Check if text looks like a URL"""
        # Has domain extension
        if re.match(r'^[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', text):
            return True
        # Starts with protocol
        if text.startswith(('http://', 'https://', 'ftp://')):
            return True
        # localhost
        if text.startswith('localhost'):
            return True
        return False
    
    def on_suggestion_selected(self, text, item_type):
        """Handle suggestion selection"""
        if item_type == 'url':
            url = text if text.startswith('http') else 'https://' + text
            self.search_submitted.emit(url)
        elif item_type in ['history', 'bookmark']:
            # text is title, need to get URL from extra
            # For now, emit as is
            self.search_submitted.emit(text)
        else:  # search
            url = self.search_engine_manager.get_search_url(text)
            self.search_submitted.emit(url)
        
        self.search_input.clear()
    
    def on_submit(self):
        """Handle search submission"""
        text = self.search_input.text().strip()
        
        if not text:
            return
        
        # Check if URL
        if self.looks_like_url(text):
            url = text if text.startswith('http') else 'https://' + text
            self.search_submitted.emit(url)
        else:
            # Search with current engine
            url = self.search_engine_manager.get_search_url(text)
            self.search_submitted.emit(url)
        
        self.search_input.clear()
        self.autocomplete.hide()
    
    def set_url(self, url):
        """Set URL in search bar"""
        self.search_input.setText(url)
    
    def keyPressEvent(self, event):
        """Handle keyboard navigation in suggestions"""
        if self.autocomplete.isVisible():
            if event.key() == Qt.Key.Key_Down:
                text = self.autocomplete.select_next()
                if text:
                    self.search_input.setText(text)
                return
            elif event.key() == Qt.Key.Key_Up:
                text = self.autocomplete.select_previous()
                if text:
                    self.search_input.setText(text)
                return
            elif event.key() == Qt.Key.Key_Escape:
                self.autocomplete.hide()
                return
        
        super().keyPressEvent(event)


# Integration for search_overlay.py:
"""
Replace the simple search_input in SearchOverlay with EnhancedSearchBar:

1. In SearchOverlay.__init__():
   from enhanced_search import EnhancedSearchBar
   
   self.search_bar = EnhancedSearchBar(history_manager, bookmark_manager, self)
   self.search_bar.search_submitted.connect(self.on_search_submitted)

2. Update show_search() to show the enhanced bar

3. The enhanced bar will handle:
   - Autocomplete from history
   - Autocomplete from bookmarks
   - Multi-engine search
   - URL detection
   - Quick search prefixes (!g, !ddg, etc)
"""